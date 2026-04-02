"""耗材数据模型"""

from dataclasses import dataclass
from src.models.base import BaseModel


@dataclass
class Consumable(BaseModel):
    """耗材模型"""

    consumable_id: str  # 耗材编号
    name: str  # 耗材名称
    equipment_model: str  # 对应设备型号
    unit: str  # 单位
    unit_price: float  # 采购价
    supplier_id: str  # 供应商编号
    safety_stock: int  # 安全库存

    def __post_init__(self):
        """字段验证"""
        if not self.consumable_id:
            raise ValueError("耗材编号不能为空")
        if self.unit_price < 0:
            raise ValueError("采购价不能为负数")
        if self.safety_stock < 0:
            raise ValueError("安全库存不能为负数")

    @property
    def is_low_stock(self, current_stock: int = 0) -> bool:
        """判断是否低于安全库存"""
        return current_stock < self.safety_stock

    def to_neo4j_properties(self) -> dict:
        """转换为 Neo4j 节点属性"""
        return {
            "consumable_id": self.consumable_id,
            "name": self.name,
            "equipment_model": self.equipment_model,
            "unit": self.unit,
            "unit_price": self.unit_price,
            "supplier_id": self.supplier_id,
            "safety_stock": self.safety_stock,
        }