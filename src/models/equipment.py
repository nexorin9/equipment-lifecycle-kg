"""设备数据模型"""

from datetime import datetime
from dataclasses import dataclass
from src.models.base import BaseModel


@dataclass
class Equipment(BaseModel):
    """设备台账模型"""

    equipment_id: str  # 设备编号
    name: str  # 名称
    model: str  # 型号
    purchase_date: str  # 购置日期
    warranty_expiry: str  # 维保到期日
    responsible_person: str  # 责任人
    department: str  # 科室
    purchase_amount: float  # 购置金额

    def __post_init__(self):
        """字段验证"""
        if not self.equipment_id:
            raise ValueError("设备编号不能为空")
        if self.purchase_amount < 0:
            raise ValueError("购置金额不能为负数")

    @property
    def is_under_warranty(self) -> bool:
        """判断设备是否在维保期内"""
        expiry_date = datetime.strptime(self.warranty_expiry, "%Y-%m-%d")
        return expiry_date > datetime.now()

    @property
    def days_until_warranty_expiry(self) -> int:
        """距离维保到期的天数"""
        expiry_date = datetime.strptime(self.warranty_expiry, "%Y-%m-%d")
        delta = expiry_date - datetime.now()
        return delta.days

    def to_neo4j_properties(self) -> dict:
        """转换为 Neo4j 节点属性"""
        return {
            "equipment_id": self.equipment_id,
            "name": self.name,
            "model": self.model,
            "purchase_date": self.purchase_date,
            "warranty_expiry": self.warranty_expiry,
            "responsible_person": self.responsible_person,
            "department": self.department,
            "purchase_amount": self.purchase_amount,
        }