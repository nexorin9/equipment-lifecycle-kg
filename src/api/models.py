"""API 请求和响应 Pydantic 模型"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ==================== 枚举类型 ====================


class AlertPriorityEnum(str, Enum):
    """告警优先级枚举"""

    HIGH = "高"
    MEDIUM = "中"
    LOW = "低"


# ==================== Equipment 相关模型 ====================


class EquipmentResponse(BaseModel):
    """设备响应模型"""

    equipment_id: str = Field(..., description="设备编号")
    name: str = Field(..., description="设备名称")
    model: str = Field(..., description="设备型号")
    purchase_date: str = Field(..., description="购置日期")
    warranty_expiry: str = Field(..., description="维保到期日")
    responsible_person: str = Field(..., description="责任人")
    department: str = Field(..., description="所属科室")
    purchase_amount: float = Field(..., description="购置金额")
    is_under_warranty: Optional[bool] = Field(None, description="是否在维保期内")
    days_until_warranty_expiry: Optional[int] = Field(None, description="距离维保到期天数")

    class Config:
        from_attributes = True


class EquipmentDetailResponse(EquipmentResponse):
    """设备详情响应模型（含关联信息）"""

    maintenance_history: List["MaintenanceRecordResponse"] = Field(
        default_factory=list, description="维保历史记录"
    )
    consumables: List["ConsumableResponse"] = Field(
        default_factory=list, description="关联耗材列表"
    )


# ==================== Maintenance 相关模型 ====================


class MaintenanceRecordResponse(BaseModel):
    """维保记录响应模型"""

    record_id: str = Field(..., description="记录编号")
    equipment_id: str = Field(..., description="设备编号")
    maintenance_type: str = Field(..., description="维修类型")
    maintenance_date: str = Field(..., description="维修日期")
    vendor: str = Field(..., description="维修商")
    cost: float = Field(..., description="维修费用")
    notes: Optional[str] = Field(None, description="备注")

    class Config:
        from_attributes = True


# ==================== Alert 相关模型 ====================


class AlertRecordResponse(BaseModel):
    """告警记录响应模型"""

    equipment_id: str = Field(..., description="设备编号")
    equipment_name: str = Field(..., description="设备名称")
    model: str = Field(..., description="设备型号")
    warranty_expiry: str = Field(..., description="维保到期日期")
    days_remaining: int = Field(..., description="距离到期天数（负数表示已过期）")
    is_overdue: bool = Field(..., description="是否已过期")
    responsible_person: str = Field(..., description="责任人")
    department: str = Field(..., description="科室")
    last_maintenance_date: Optional[str] = Field(None, description="最近维保日期")
    last_maintenance_type: Optional[str] = Field(None, description="最近维保类型")
    last_maintenance_vendor: Optional[str] = Field(None, description="最近维保商")
    priority: AlertPriorityEnum = Field(..., description="告警优先级")

    class Config:
        from_attributes = True


class AlertStatisticsResponse(BaseModel):
    """告警统计响应模型"""

    total: int = Field(..., description="告警总数")
    overdue: int = Field(..., description="已过期数量")
    critical: int = Field(..., description="高优先级数量")
    warning: int = Field(..., description="中优先级数量")
    notice: int = Field(..., description="低优先级数量")
    department_distribution: Dict[str, int] = Field(
        default_factory=dict, description="按科室分布"
    )


# ==================== Consumable 相关模型 ====================


class ConsumableResponse(BaseModel):
    """耗材响应模型"""

    consumable_id: str = Field(..., description="耗材编号")
    name: str = Field(..., description="耗材名称")
    equipment_model: str = Field(..., description="适用设备型号")
    unit: str = Field(..., description="单位")
    unit_price: float = Field(..., description="采购价")
    supplier_id: str = Field(..., description="供应商编号")
    safety_stock: int = Field(..., description="安全库存")

    class Config:
        from_attributes = True


# ==================== Supplier 相关模型 ====================


class SupplierResponse(BaseModel):
    """供应商响应模型"""

    supplier_id: str = Field(..., description="供应商编号")
    name: str = Field(..., description="供应商名称")

    class Config:
        from_attributes = True


# ==================== Natural Language Query 相关模型 ====================


class NLQueryRequest(BaseModel):
    """自然语言查询请求"""

    query: str = Field(..., description="自然语言查询字符串", min_length=1)


class NLQueryResponse(BaseModel):
    """自然语言查询响应"""

    natural_language_answer: str = Field(..., description="自然语言回答")
    intent: str = Field(..., description="检测到的意图类型")
    confidence: float = Field(..., description="意图分类置信度")
    suggestions: List[str] = Field(default_factory=list, description="后续查询建议")
    raw_results: Optional[Any] = Field(None, description="原始查询结果")


# ==================== Statistics 相关模型 ====================


class GraphStatsResponse(BaseModel):
    """图谱统计响应模型"""

    total_equipment: int = Field(..., description="设备总数")
    overdue_count: int = Field(..., description="已过期数量")
    due_within_30_days: int = Field(..., description="30天内到期数量")
    due_within_90_days: int = Field(..., description="90天内到期数量")
    department_stats: List["DepartmentStatsResponse"] = Field(
        default_factory=list, description="科室统计列表"
    )


class DepartmentStatsResponse(BaseModel):
    """科室统计响应模型"""

    department_id: str = Field(..., description="科室编号")
    department_name: str = Field(..., description="科室名称")
    equipment_count: int = Field(..., description="设备数量")
    total_value: Optional[float] = Field(None, description="设备总价值")
    overdue_count: Optional[int] = Field(0, description="已过期设备数量")

    class Config:
        from_attributes = True


# ==================== Health 相关模型 ====================


class HealthResponse(BaseModel):
    """健康检查响应"""

    status: str = Field(..., description="服务状态")
    neo4j_connected: bool = Field(..., description="Neo4j 连接状态")
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")


# ==================== Common Response ====================


class MessageResponse(BaseModel):
    """通用消息响应"""

    message: str = Field(..., description="消息内容")
    success: bool = Field(default=True, description="是否成功")


# 更新 forward reference
EquipmentDetailResponse.model_rebuild()
