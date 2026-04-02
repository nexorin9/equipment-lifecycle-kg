"""维保告警报告生成模块

生成结构化的维保告警汇总报告，支持 Markdown 格式。
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

from src.alerts.maintenance_alert import (
    AlertPriority,
    AlertRecord,
    MaintenanceAlert,
)


@dataclass
class AlertStatistics:
    """告警统计数据类"""

    total_count: int  # 告警总数
    overdue_count: int  # 已过期数量
    critical_count: int  # 高优先级数量
    warning_count: int  # 中优先级数量
    notice_count: int  # 低优先级数量
    department_distribution: Dict[str, int]  # 科室分布


class AlertReport:
    """维保告警报告生成器

    生成维保告警的汇总报告，支持 Markdown 格式输出。
    """

    def __init__(self, alert_manager: Optional[MaintenanceAlert] = None):
        """初始化告警报告生成器

        Args:
            alert_manager: 维保告警管理器（可选）
        """
        self.alert_manager = alert_manager or MaintenanceAlert()

    def generate_statistics(
        self, days_threshold: int = 90
    ) -> AlertStatistics:
        """生成告警统计信息

        Args:
            days_threshold: 天数阈值

        Returns:
            AlertStatistics: 告警统计数据
        """
        alerts = self.alert_manager.get_due_alerts(days_threshold)

        overdue_count = sum(1 for a in alerts if a.is_overdue)
        critical_count = sum(
            1 for a in alerts if a.priority == AlertPriority.CRITICAL
        )
        warning_count = sum(
            1 for a in alerts if a.priority == AlertPriority.WARNING
        )
        notice_count = sum(
            1 for a in alerts if a.priority == AlertPriority.NOTICE
        )

        # 科室分布
        department_dist: Dict[str, int] = {}
        for alert in alerts:
            dept = alert.department
            department_dist[dept] = department_dist.get(dept, 0) + 1

        return AlertStatistics(
            total_count=len(alerts),
            overdue_count=overdue_count,
            critical_count=critical_count,
            warning_count=warning_count,
            notice_count=notice_count,
            department_distribution=department_dist,
        )

    def generate_markdown_report(
        self,
        days_threshold: int = 90,
        title: Optional[str] = None,
        include_details: bool = True,
    ) -> str:
        """生成 Markdown 格式的告警报告

        Args:
            days_threshold: 天数阈值
            title: 报告标题（可选）
            include_details: 是否包含详细告警列表

        Returns:
            str: Markdown 格式的报告字符串
        """
        today = datetime.now().strftime("%Y-%m-%d")
        report_title = title or "医疗设备维保到期告警报告"

        # 生成统计信息
        stats = self.generate_statistics(days_threshold)

        # 生成报告头
        report_lines = [
            f"# {report_title}",
            "",
            f"**生成日期**：{today}",
            "",
            "## 告警概览",
            "",
            "| 指标 | 数值 |",
            "|------|------|",
            f"| 告警总数 | {stats.total_count} |",
            f"| 已过期 | {stats.overdue_count} |",
            f"| 高优先级（≤7天） | {stats.critical_count} |",
            f"| 中优先级（8-30天） | {stats.warning_count} |",
            f"| 低优先级（31-90天） | {stats.notice_count} |",
            "",
        ]

        # 科室分布
        if stats.department_distribution:
            report_lines.append("## 科室分布")
            report_lines.append("")
            report_lines.append("| 科室 | 告警数量 |")
            report_lines.append("|------|----------|")
            for dept, count in sorted(
                stats.department_distribution.items(),
                key=lambda x: x[1],
                reverse=True,
            ):
                report_lines.append(f"| {dept} | {count} |")
            report_lines.append("")

        # 按优先级分组显示详情
        if include_details:
            alerts = self.alert_manager.get_due_alerts(days_threshold)

            # 已过期设备（高优先级）
            overdue_alerts = [a for a in alerts if a.is_overdue]
            if overdue_alerts:
                report_lines.append("## 已过期设备（紧急）")
                report_lines.append("")
                report_lines.append(
                    "| 设备名称 | 型号 | 科室 | 责任人 | 过期天数 |"
                )
                report_lines.append(
                    "|----------|------|------|--------|----------|"
                )
                for alert in overdue_alerts:
                    days_overdue = abs(alert.days_remaining)
                    report_lines.append(
                        f"| {alert.equipment_name} | {alert.model} | "
                        f"{alert.department} | {alert.responsible_person} | "
                        f"{days_overdue}天 |"
                    )
                report_lines.append("")

            # 高优先级（7天内到期）
            critical_alerts = [
                a
                for a in alerts
                if not a.is_overdue and a.priority == AlertPriority.CRITICAL
            ]
            if critical_alerts:
                report_lines.append("## 高优先级（7天内到期）")
                report_lines.append("")
                report_lines.append(
                    "| 设备名称 | 型号 | 科室 | 责任人 | 剩余天数 |"
                )
                report_lines.append(
                    "|----------|------|------|--------|----------|"
                )
                for alert in critical_alerts:
                    report_lines.append(
                        f"| {alert.equipment_name} | {alert.model} | "
                        f"{alert.department} | {alert.responsible_person} | "
                        f"{alert.days_remaining}天 |"
                    )
                report_lines.append("")

            # 中优先级（8-30天到期）
            warning_alerts = [
                a
                for a in alerts
                if not a.is_overdue and a.priority == AlertPriority.WARNING
            ]
            if warning_alerts:
                report_lines.append("## 中优先级（8-30天内到期）")
                report_lines.append("")
                report_lines.append(
                    "| 设备名称 | 型号 | 科室 | 责任人 | 剩余天数 |"
                )
                report_lines.append(
                    "|----------|------|------|--------|----------|"
                )
                for alert in warning_alerts:
                    report_lines.append(
                        f"| {alert.equipment_name} | {alert.model} | "
                        f"{alert.department} | {alert.responsible_person} | "
                        f"{alert.days_remaining}天 |"
                    )
                report_lines.append("")

            # 低优先级（31-90天到期）
            notice_alerts = [
                a
                for a in alerts
                if not a.is_overdue and a.priority == AlertPriority.NOTICE
            ]
            if notice_alerts:
                report_lines.append("## 低优先级（31-90天内到期）")
                report_lines.append("")
                report_lines.append(
                    "| 设备名称 | 型号 | 科室 | 责任人 | 剩余天数 |"
                )
                report_lines.append(
                    "|----------|------|------|--------|----------|"
                )
                for alert in notice_alerts:
                    report_lines.append(
                        f"| {alert.equipment_name} | {alert.model} | "
                        f"{alert.department} | {alert.responsible_person} | "
                        f"{alert.days_remaining}天 |"
                    )
                report_lines.append("")

        # 页脚
        report_lines.append("---")
        report_lines.append("")
        report_lines.append(
            "*本报告由 Medical Equipment Lifecycle KG 自动生成*"
        )

        return "\n".join(report_lines)

    def generate_summary_text(
        self, days_threshold: int = 90
    ) -> str:
        """生成纯文本格式的告警摘要

        用于 CLI 快速查看。

        Args:
            days_threshold: 天数阈值

        Returns:
            str: 纯文本告警摘要
        """
        alerts = self.alert_manager.get_due_alerts(days_threshold)
        if not alerts:
            return "当前没有维保到期告警。"

        lines = [
            f"=== 维保到期告警（共 {len(alerts)} 条）===",
            "",
        ]

        # 按科室分组
        by_dept: Dict[str, List[AlertRecord]] = {}
        for alert in alerts:
            dept = alert.department
            if dept not in by_dept:
                by_dept[dept] = []
            by_dept[dept].append(alert)

        for dept, dept_alerts in sorted(by_dept.items()):
            lines.append(f"【{dept}】")
            for alert in dept_alerts:
                status = f"已过期 {abs(alert.days_remaining)} 天" if alert.is_overdue else f"剩余 {alert.days_remaining} 天"
                lines.append(
                    f"  - {alert.equipment_name}({alert.model}): {status}"
                )
            lines.append("")

        return "\n".join(lines)


def generate_markdown_report(
    days_threshold: int = 90,
    use_neo4j: bool = True,
    data_dir: Optional[str] = None,
    title: Optional[str] = None,
) -> str:
    """生成 Markdown 告警报告（便捷函数）

    Args:
        days_threshold: 天数阈值
        use_neo4j: 是否使用 Neo4j
        data_dir: 数据目录
        title: 报告标题

    Returns:
        str: Markdown 格式的报告
    """
    alert_manager = MaintenanceAlert(use_neo4j=use_neo4j, data_dir=data_dir)
    report_generator = AlertReport(alert_manager)
    return report_generator.generate_markdown_report(
        days_threshold=days_threshold,
        title=title,
    )


def save_report_to_file(
    report_content: str,
    output_path: str,
) -> bool:
    """将告警报告保存到文件

    Args:
        report_content: 报告内容
        output_path: 输出文件路径

    Returns:
        bool: 是否保存成功
    """
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report_content)
        return True
    except Exception:
        return False
