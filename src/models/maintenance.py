"""维保记录数据模型"""

from dataclasses import dataclass
from src.models.base import BaseModel


@dataclass
class MaintenanceRecord(BaseModel):
    """维保记录模型"""

    record_id: str  # 记录编号
    equipment_id: str  # 设备编号
    maintenance_type: str  # 维修类型（定期保养/故障维修）
    maintenance_date: str  # 维修日期
    vendor: str  # 维修商
    cost: float  # 费用
    notes: str = ""  # 备注

    def __post_init__(self):
        """字段验证"""
        if not self.record_id:
            raise ValueError("记录编号不能为空")
        if not self.equipment_id:
            raise ValueError("设备编号不能为空")
        if self.cost < 0:
            raise ValueError("维修费用不能为负数")

    @property
    def is_preventive(self) -> bool:
        """是否为预防性保养"""
        return self.maintenance_type == "定期保养"

    @property
    def is_breakdown(self) -> bool:
        """是否为故障维修"""
        return self.maintenance_type == "故障维修"

    def to_neo4j_properties(self) -> dict:
        """转换为 Neo4j 节点属性"""
        return {
            "record_id": self.record_id,
            "equipment_id": self.equipment_id,
            "maintenance_type": self.maintenance_type,
            "maintenance_date": self.maintenance_date,
            "vendor": self.vendor,
            "cost": self.cost,
            "notes": self.notes,
        }