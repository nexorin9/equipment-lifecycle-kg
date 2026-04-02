"""维保到期告警模块

提供维保到期预警逻辑，生成结构化告警列表。
支持两种数据源模式：
1. Neo4j 图谱查询（当数据库可用时）
2. CSV 数据直接加载（当数据库不可用时的降级方案）
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from src.loaders import EquipmentLoader, MaintenanceLoader

if TYPE_CHECKING:
    from src.kg.queries import KnowledgeGraphQueries


class AlertPriority(Enum):
    """告警优先级枚举"""

    CRITICAL = "高"  # 已过期或7天内到期
    WARNING = "中"  # 7-30天内到期
    NOTICE = "低"  # 30-90天内到期


@dataclass
class AlertRecord:
    """告警记录数据类

    包含设备维保到期告警的完整信息。
    """

    equipment_id: str  # 设备编号
    equipment_name: str  # 设备名称
    model: str  # 设备型号
    warranty_expiry: str  # 维保到期日期 (YYYY-MM-DD)
    days_remaining: int  # 距离到期的天数（负数表示已过期）
    is_overdue: bool  # 是否已过期
    responsible_person: str  # 责任人
    department: str  # 科室
    last_maintenance_date: Optional[str] = None  # 最近维保日期
    last_maintenance_type: Optional[str] = None  # 最近维保类型
    last_maintenance_vendor: Optional[str] = None  # 最近维保商
    priority: Optional[AlertPriority] = None  # 优先级

    def __post_init__(self):
        """自动计算优先级"""
        if self.priority is None:
            self.priority = self._calculate_priority()

    def _calculate_priority(self) -> AlertPriority:
        """根据剩余天数计算优先级"""
        if self.is_overdue or self.days_remaining <= 7:
            return AlertPriority.CRITICAL
        elif self.days_remaining <= 30:
            return AlertPriority.WARNING
        else:
            return AlertPriority.NOTICE


class MaintenanceAlert:
    """维保告警管理类

    提供维保到期告警的查询和生成功能。
    支持 Neo4j 图谱数据源和 CSV 文件数据源两种模式。
    """

    def __init__(
        self,
        use_neo4j: bool = True,
        data_dir: Optional[str] = None,
        neo4j_connection=None,
    ):
        """初始化维保告警管理器

        Args:
            use_neo4j: 是否使用 Neo4j 数据源（True 时优先尝试 Neo4j）
            data_dir: CSV 数据目录路径（当 use_neo4j=False 或 Neo4j 不可用时使用）
            neo4j_connection: Neo4j 连接实例（可选）
        """
        self.use_neo4j = use_neo4j
        self.data_dir = data_dir
        self._neo4j_connection = neo4j_connection
        self._queries: Optional["KnowledgeGraphQueries"] = None
        self._equipment_loader: Optional[EquipmentLoader] = None
        self._maintenance_loader: Optional[MaintenanceLoader] = None

    @property
    def queries(self) -> Optional["KnowledgeGraphQueries"]:
        """获取图谱查询实例（延迟初始化）"""
        if self._queries is None and self.use_neo4j:
            try:
                from src.kg.queries import KnowledgeGraphQueries

                self._queries = KnowledgeGraphQueries(self._neo4j_connection)
            except Exception:
                self._queries = None
        return self._queries

    def _get_equipment_loader(self) -> EquipmentLoader:
        """获取设备加载器（延迟初始化）"""
        if self._equipment_loader is None:
            self._equipment_loader = EquipmentLoader(self.data_dir)
        return self._equipment_loader

    def _get_maintenance_loader(self) -> MaintenanceLoader:
        """获取维保记录加载器（延迟初始化）"""
        if self._maintenance_loader is None:
            self._maintenance_loader = MaintenanceLoader(self.data_dir)
        return self._maintenance_loader

    def _is_neo4j_available(self) -> bool:
        """检查 Neo4j 是否可用"""
        return self.queries is not None

    def _enrich_alert_with_maintenance(
        self, alert: AlertRecord, equipment_id: str
    ) -> AlertRecord:
        """为告警记录补充最近维保信息

        Args:
            alert: 告警记录
            equipment_id: 设备编号

        Returns:
            补充了维保信息的告警记录
        """
        if self._is_neo4j_available():
            # 从 Neo4j 查询维保历史
            try:
                history = self.queries.query_equipment_maintenance_history(equipment_id)
                if history:
                    latest = history[0]
                    alert.last_maintenance_date = latest.get("maintenance_date")
                    alert.last_maintenance_type = latest.get("maintenance_type")
                    alert.last_maintenance_vendor = latest.get("vendor")
            except Exception:
                pass
        else:
            # 从 CSV 加载维保历史
            try:
                maintenance_loader = self._get_maintenance_loader()
                all_maintenance = maintenance_loader.load()
                equipment_maintenance = [
                    m
                    for m in all_maintenance
                    if m.equipment_id == equipment_id
                ]
                if equipment_maintenance:
                    # 按日期倒序，取最新一条
                    latest = sorted(
                        equipment_maintenance,
                        key=lambda x: x.maintenance_date,
                        reverse=True,
                    )[0]
                    alert.last_maintenance_date = latest.maintenance_date
                    alert.last_maintenance_type = latest.maintenance_type
                    alert.last_maintenance_vendor = latest.vendor
            except Exception:
                pass
        return alert

    def get_due_alerts(
        self, days_threshold: int = 90
    ) -> List[AlertRecord]:
        """获取指定天数内维保到期的设备告警

        Args:
            days_threshold: 天数阈值（如 90 表示查询 90 天内维保到期的设备）

        Returns:
            List[AlertRecord]: 维保到期告警列表
        """
        today = datetime.now()
        target_date = today + timedelta(days=days_threshold)

        if self._is_neo4j_available():
            # 使用 Neo4j 查询
            return self._get_due_alerts_from_kg(days_threshold)
        else:
            # 使用 CSV 数据
            return self._get_due_alerts_from_csv(days_threshold, today, target_date)

    def _get_due_alerts_from_kg(
        self, days_threshold: int
    ) -> List[AlertRecord]:
        """从 Neo4j 获取维保到期告警

        Args:
            days_threshold: 天数阈值

        Returns:
            List[AlertRecord]: 维保到期告警列表
        """
        alerts: List[AlertRecord] = []
        try:
            # 查询维保到期设备（含详情）
            results = self.queries.query_maintenance_due_with_details(days_threshold)
            for r in results:
                alert = AlertRecord(
                    equipment_id=r["equipment_id"],
                    equipment_name=r["equipment_name"],
                    model=r["model"],
                    warranty_expiry=r["warranty_expiry"],
                    days_remaining=r["days_remaining"],
                    is_overdue=r["is_overdue"],
                    responsible_person=r["responsible_person"],
                    department=r["department"],
                    last_maintenance_date=r.get("last_maintenance_date"),
                    last_maintenance_type=r.get("last_maintenance_type"),
                    last_maintenance_vendor=r.get("last_vendor"),
                )
                alerts.append(alert)
        except Exception:
            pass
        return alerts

    def _get_due_alerts_from_csv(
        self,
        days_threshold: int,
        today: datetime,
        target_date: datetime,
    ) -> List[AlertRecord]:
        """从 CSV 数据获取维保到期告警

        Args:
            days_threshold: 天数阈值
            today: 今天的日期
            target_date: 目标日期

        Returns:
            List[AlertRecord]: 维保到期告警列表
        """
        alerts: List[AlertRecord] = []
        equipment_loader = self._get_equipment_loader()

        try:
            equipment_list = equipment_loader.load()
            for eq in equipment_list:
                try:
                    expiry_date = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
                    days_remaining = (expiry_date - today).days
                    is_overdue = days_remaining < 0

                    # 只返回在阈值内的设备
                    if expiry_date <= target_date:
                        alert = AlertRecord(
                            equipment_id=eq.equipment_id,
                            equipment_name=eq.name,
                            model=eq.model,
                            warranty_expiry=eq.warranty_expiry,
                            days_remaining=days_remaining,
                            is_overdue=is_overdue,
                            responsible_person=eq.responsible_person,
                            department=eq.department,
                        )
                        # 补充维保信息
                        alert = self._enrich_alert_with_maintenance(
                            alert, eq.equipment_id
                        )
                        alerts.append(alert)
                except Exception:
                    continue
        except Exception:
            pass

        # 按到期日期排序（先到期的排前面）
        alerts.sort(key=lambda x: x.warranty_expiry)
        return alerts

    def get_overdue_alerts(self) -> List[AlertRecord]:
        """获取已过期维保的设备告警

        Returns:
            List[AlertRecord]: 已过期维保告警列表
        """
        if self._is_neo4j_available():
            return self._get_overdue_alerts_from_kg()
        else:
            return self._get_overdue_alerts_from_csv()

    def _get_overdue_alerts_from_kg(self) -> List[AlertRecord]:
        """从 Neo4j 获取已过期维保告警

        Returns:
            List[AlertRecord]: 已过期维保告警列表
        """
        alerts: List[AlertRecord] = []
        try:
            results = self.queries.query_overdue_maintenance()
            for r in results:
                alert = AlertRecord(
                    equipment_id=r["equipment_id"],
                    equipment_name=r["equipment_name"],
                    model=r["model"],
                    warranty_expiry=r["warranty_expiry"],
                    days_remaining=-r["days_overdue"],  # 转为负数表示已过期
                    is_overdue=True,
                    responsible_person=r["responsible_person"],
                    department=r["department"],
                )
                alert = self._enrich_alert_with_maintenance(
                    alert, r["equipment_id"]
                )
                alerts.append(alert)
        except Exception:
            pass
        return alerts

    def _get_overdue_alerts_from_csv(self) -> List[AlertRecord]:
        """从 CSV 数据获取已过期维保告警

        Returns:
            List[AlertRecord]: 已过期维保告警列表
        """
        # 获取90天内的告警，然后过滤出过期的
        due_alerts = self._get_due_alerts_from_csv(
            90, datetime.now(), datetime.now() + timedelta(days=90)
        )
        return [a for a in due_alerts if a.is_overdue]

    def get_all_alerts(
        self, overdue_only: bool = False, days_threshold: int = 90
    ) -> List[AlertRecord]:
        """获取所有维保告警

        Args:
            overdue_only: 是否只返回已过期的告警
            days_threshold: 天数阈值（当 overdue_only=False 时生效）

        Returns:
            List[AlertRecord]: 维保告警列表
        """
        if overdue_only:
            return self.get_overdue_alerts()
        else:
            return self.get_due_alerts(days_threshold)

    def get_alerts_by_department(
        self, department: str, days_threshold: int = 90
    ) -> List[AlertRecord]:
        """获取指定科室的维保告警

        Args:
            department: 科室名称
            days_threshold: 天数阈值

        Returns:
            List[AlertRecord]: 科室维保告警列表
        """
        all_alerts = self.get_due_alerts(days_threshold)
        return [
            a
            for a in all_alerts
            if department.lower() in a.department.lower()
        ]

    def get_alerts_by_priority(
        self, priority: AlertPriority, days_threshold: int = 90
    ) -> List[AlertRecord]:
        """按优先级筛选维保告警

        Args:
            priority: 告警优先级
            days_threshold: 天数阈值

        Returns:
            List[AlertRecord]: 符合指定优先级的告警列表
        """
        all_alerts = self.get_due_alerts(days_threshold)
        return [a for a in all_alerts if a.priority == priority]


def format_alert_message(alert: AlertRecord) -> str:
    """生成单条告警的催办话术

    生成符合医院设备科工作习惯的催办话术，语气中性客观，
    聚焦于提醒责任人和说明事项，不使用"控方/辩方"等律政隐喻。

    Args:
        alert: 告警记录

    Returns:
        str: 催办话术字符串
    """
    equipment_name = alert.equipment_name
    equipment_id = alert.equipment_id
    model = alert.model
    department = alert.department
    responsible = alert.responsible_person
    expiry_date = alert.warranty_expiry

    if alert.is_overdue:
        # 已过期催办话术
        days_overdue = abs(alert.days_remaining)
        message = (
            f"【维保过期提醒】\n"
            f"设备：{equipment_name}（{equipment_id}）\n"
            f"型号：{model}\n"
            f"科室：{department}\n"
            f"责任人：{responsible}\n"
            f"维保到期日：{expiry_date}（已过期 {days_overdue} 天）\n"
        )
    else:
        # 即将到期催办话术
        days_left = alert.days_remaining
        message = (
            f"【维保到期预警】\n"
            f"设备：{equipment_name}（{equipment_id}）\n"
            f"型号：{model}\n"
            f"科室：{department}\n"
            f"责任人：{responsible}\n"
            f"维保到期日：{expiry_date}（还剩 {days_left} 天）\n"
        )

    # 补充维保历史信息
    if alert.last_maintenance_date:
        msg_type = alert.last_maintenance_type or "未知"
        msg_vendor = alert.last_maintenance_vendor or "未知"
        message += (
            f"最近维保：{alert.last_maintenance_date}（{msg_type}）\n"
            f"维保商：{msg_vendor}\n"
        )

    return message


def format_brief_alert(alert: AlertRecord) -> str:
    """生成简短告警摘要

    用于表格或列表的简短展示。

    Args:
        alert: 告警记录

    Returns:
        str: 简短告警摘要
    """
    status = "已过期" if alert.is_overdue else f"{alert.days_remaining}天"
    return f"{alert.equipment_name}({alert.department}) - {status}"


# ==================== 便捷函数 ====================

def get_alerts(
    days_threshold: int = 90,
    use_neo4j: bool = True,
    data_dir: Optional[str] = None,
) -> List[AlertRecord]:
    """获取维保到期告警（便捷函数）

    Args:
        days_threshold: 天数阈值
        use_neo4j: 是否使用 Neo4j
        data_dir: 数据目录

    Returns:
        List[AlertRecord]: 维保告警列表
    """
    alert_manager = MaintenanceAlert(use_neo4j=use_neo4j, data_dir=data_dir)
    return alert_manager.get_due_alerts(days_threshold)


def get_overdue_alerts(
    use_neo4j: bool = True, data_dir: Optional[str] = None
) -> List[AlertRecord]:
    """获取已过期维保告警（便捷函数）

    Args:
        use_neo4j: 是否使用 Neo4j
        data_dir: 数据目录

    Returns:
        List[AlertRecord]: 已过期维保告警列表
    """
    alert_manager = MaintenanceAlert(use_neo4j=use_neo4j, data_dir=data_dir)
    return alert_manager.get_overdue_alerts()
