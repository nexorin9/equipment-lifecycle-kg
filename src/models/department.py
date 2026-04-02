"""科室数据模型"""

from dataclasses import dataclass
from src.models.base import BaseModel


@dataclass
class Department(BaseModel):
    """科室模型"""

    department_id: str  # 科室编号
    name: str  # 科室名称
    staff_count: int = 0  # 人数
    bed_count: int = 0  # 床位数

    def __post_init__(self):
        """字段验证"""
        if not self.department_id:
            raise ValueError("科室编号不能为空")
        if self.staff_count < 0:
            raise ValueError("人数不能为负数")
        if self.bed_count < 0:
            raise ValueError("床位数不能为负数")

    @property
    def has_beds(self) -> bool:
        """是否有住院床位"""
        return self.bed_count > 0

    def to_neo4j_properties(self) -> dict:
        """转换为 Neo4j 节点属性"""
        return {
            "department_id": self.department_id,
            "name": self.name,
            "staff_count": self.staff_count,
            "bed_count": self.bed_count,
        }