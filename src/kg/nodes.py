"""知识图谱节点模板定义 - Neo4j 节点结构与属性映射"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class NodeTemplate:
    """节点模板基类"""

    label: str  # Neo4j 节点标签
    primary_key: str  # 主键字段名

    def get_creation_cypher(self, properties: Dict[str, Any]) -> tuple[str, Dict[str, Any]]:
        """生成节点创建 Cypher 语句

        Returns:
            (cypher_query, parameters) 元组
        """
        param_name = f"{self.label.lower()}_props"
        cypher = f"CREATE (n:{self.label} ${param_name})"
        return cypher, {param_name: properties}

    def get_merge_cypher(self, properties: Dict[str, Any]) -> tuple[str, Dict[str, Any]]:
        """生成节点合并（Upsert）Cypher 语句

        使用主键进行 MERGE，避免重复创建
        """
        param_name = f"{self.label.lower()}_props"
        set_clauses = [f"n.{k} = ${param_name}.{k}" for k in properties.keys()]
        set_clause = ", ".join(set_clauses)
        cypher = f"""
        MERGE (n:{self.label} {{{self.primary_key}: ${param_name}.{self.primary_key}}})
        SET {set_clause}
        """
        return cypher, {param_name: properties}


class EquipmentNode(NodeTemplate):
    """设备节点模板"""

    LABEL = "Equipment"

    def __init__(self):
        super().__init__(label=self.LABEL, primary_key="equipment_id")

    @staticmethod
    def get_property_names() -> List[str]:
        """获取设备节点的所有属性名"""
        return [
            "equipment_id",
            "name",
            "model",
            "purchase_date",
            "warranty_expiry",
            "responsible_person",
            "department",
            "purchase_amount",
        ]

    def extract_key_property(self, properties: Dict[str, Any]) -> Any:
        """提取主键属性"""
        return properties.get(self.primary_key)


class MaintenanceNode(NodeTemplate):
    """维保记录节点模板"""

    LABEL = "Maintenance"

    def __init__(self):
        super().__init__(label=self.LABEL, primary_key="record_id")

    @staticmethod
    def get_property_names() -> List[str]:
        """获取维保记录节点的所有属性名"""
        return [
            "record_id",
            "equipment_id",
            "maintenance_type",
            "maintenance_date",
            "vendor",
            "cost",
            "notes",
        ]

    def extract_key_property(self, properties: Dict[str, Any]) -> Any:
        """提取主键属性"""
        return properties.get(self.primary_key)


class ConsumableNode(NodeTemplate):
    """耗材节点模板"""

    LABEL = "Consumable"

    def __init__(self):
        super().__init__(label=self.LABEL, primary_key="consumable_id")

    @staticmethod
    def get_property_names() -> List[str]:
        """获取耗材节点的所有属性名"""
        return [
            "consumable_id",
            "name",
            "equipment_model",
            "unit",
            "unit_price",
            "supplier_id",
            "safety_stock",
        ]

    def extract_key_property(self, properties: Dict[str, Any]) -> Any:
        """提取主键属性"""
        return properties.get(self.primary_key)


class SupplierNode(NodeTemplate):
    """供应商节点模板"""

    LABEL = "Supplier"

    def __init__(self):
        super().__init__(label=self.LABEL, primary_key="supplier_id")

    @staticmethod
    def get_property_names() -> List[str]:
        """获取供应商节点的所有属性名"""
        return ["supplier_id", "name"]

    def extract_key_property(self, properties: Dict[str, Any]) -> Any:
        """提取主键属性"""
        return properties.get(self.primary_key)


class ContractNode(NodeTemplate):
    """合同节点模板"""

    LABEL = "Contract"

    def __init__(self):
        super().__init__(label=self.LABEL, primary_key="contract_id")

    @staticmethod
    def get_property_names() -> List[str]:
        """获取合同节点的所有属性名"""
        return [
            "contract_id",
            "supplier_name",
            "summary",
            "signed_date",
            "expiry_date",
            "warranty_type",
        ]

    def extract_key_property(self, properties: Dict[str, Any]) -> Any:
        """提取主键属性"""
        return properties.get(self.primary_key)


class DepartmentNode(NodeTemplate):
    """科室节点模板"""

    LABEL = "Department"

    def __init__(self):
        super().__init__(label=self.LABEL, primary_key="department_id")

    @staticmethod
    def get_property_names() -> List[str]:
        """获取科室节点的所有属性名"""
        return ["department_id", "name", "staff_count", "bed_count"]

    def extract_key_property(self, properties: Dict[str, Any]) -> Any:
        """提取主键属性"""
        return properties.get(self.primary_key)


# 全局节点模板实例
EQUIPMENT_NODE = EquipmentNode()
MAINTENANCE_NODE = MaintenanceNode()
CONSUMABLE_NODE = ConsumableNode()
SUPPLIER_NODE = SupplierNode()
CONTRACT_NODE = ContractNode()
DEPARTMENT_NODE = DepartmentNode()

# 节点模板注册表
NODE_TEMPLATES: Dict[str, NodeTemplate] = {
    "Equipment": EQUIPMENT_NODE,
    "Maintenance": MAINTENANCE_NODE,
    "Consumable": CONSUMABLE_NODE,
    "Supplier": SUPPLIER_NODE,
    "Contract": CONTRACT_NODE,
    "Department": DEPARTMENT_NODE,
}


def get_node_template(label: str) -> Optional[NodeTemplate]:
    """根据标签获取节点模板"""
    return NODE_TEMPLATES.get(label)


def get_all_labels() -> List[str]:
    """获取所有节点标签"""
    return list(NODE_TEMPLATES.keys())
