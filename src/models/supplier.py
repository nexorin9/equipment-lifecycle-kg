"""供应商和合同数据模型"""

from dataclasses import dataclass
from datetime import datetime
from src.models.base import BaseModel


@dataclass
class Supplier(BaseModel):
    """供应商模型（从耗材数据推导）"""

    supplier_id: str  # 供应商编号
    name: str  # 供应商名称

    def __post_init__(self):
        """字段验证"""
        if not self.supplier_id:
            raise ValueError("供应商编号不能为空")

    def to_neo4j_properties(self) -> dict:
        """转换为 Neo4j 节点属性"""
        return {
            "supplier_id": self.supplier_id,
            "name": self.name,
        }


@dataclass
class Contract(BaseModel):
    """供应商合同模型"""

    contract_id: str  # 合同编号
    supplier_name: str  # 供应商名称
    summary: str  # 合同内容摘要
    signed_date: str  # 签订日期
    expiry_date: str  # 到期日期
    warranty_type: str = "全保"  # 维保类型

    def __post_init__(self):
        """字段验证"""
        if not self.contract_id:
            raise ValueError("合同编号不能为空")
        if not self.supplier_name:
            raise ValueError("供应商名称不能为空")

    @property
    def is_active(self) -> bool:
        """判断合同是否有效"""
        expiry = datetime.strptime(self.expiry_date, "%Y-%m-%d")
        return expiry > datetime.now()

    @property
    def days_until_expiry(self) -> int:
        """距离到期的天数"""
        expiry = datetime.strptime(self.expiry_date, "%Y-%m-%d")
        delta = expiry - datetime.now()
        return delta.days

    @property
    def is_expiring_soon(self, days_threshold: int = 90) -> bool:
        """是否即将到期"""
        return 0 <= self.days_until_expiry <= days_threshold

    def to_neo4j_properties(self) -> dict:
        """转换为 Neo4j 节点属性"""
        return {
            "contract_id": self.contract_id,
            "supplier_name": self.supplier_name,
            "summary": self.summary,
            "signed_date": self.signed_date,
            "expiry_date": self.expiry_date,
            "warranty_type": self.warranty_type,
        }