"""知识图谱关系类型定义 - Neo4j 关系模板"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class RelationType(Enum):
    """关系类型枚举"""

    # 设备相关关系
    BELONGS_TO = "BELONGS_TO"  # 设备归属科室
    LOCATED_AT = "LOCATED_AT"  # 设备位于科室
    USES = "USES"  # 设备使用耗材
    HAS_MAINTENANCE = "HAS_MAINTENANCE"  # 设备有维保记录
    MAINTAINS = "MAINTAINS"  # 供应商维护设备

    # 耗材相关关系
    SUPPLIES = "SUPPLIES"  # 供应商供应耗材
    PROVIDED_BY = "PROVIDED_BY"  # 耗材由供应商提供

    # 合同相关关系
    HAS_CONTRACT = "HAS_CONTRACT"  # 供应商有合同
    COVERS = "COVERS"  # 合同覆盖设备

    @property
    def cypher_type(self) -> str:
        """获取 Cypher 关系类型字符串"""
        return f":{self.value}"


# 关系方向说明：
# BELONGS_TO: Equipment -> Department (设备属于科室)
# LOCATED_AT: Equipment -> Department (设备位于科室)
# USES: Equipment -> Consumable (设备使用耗材)
# HAS_MAINTENANCE: Equipment -> Maintenance (设备有维保记录)
# MAINTAINS: Supplier -> Equipment (供应商维护设备)
# SUPPLIES: Supplier -> Consumable (供应商供应耗材)
# PROVIDED_BY: Consumable -> Supplier (耗材由供应商提供)
# HAS_CONTRACT: Supplier -> Contract (供应商有合同)
# COVERS: Contract -> Equipment (合同覆盖设备)


@dataclass
class RelationTemplate:
    """关系模板类"""

    relation_type: RelationType
    source_label: str  # 源节点标签
    target_label: str  # 目标节点标签
    properties: List[str]  # 关系属性列表（可选）

    def get_merge_cypher(
        self,
        source_key: str,
        source_value: Any,
        target_key: str,
        target_value: Any,
        relation_properties: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        """生成关系 MERGE Cypher 语句

        Args:
            source_key: 源节点主键字段名
            source_value: 源节点主键值
            target_key: 目标节点主键字段名
            target_value: 目标节点主键值
            relation_properties: 关系属性（可选）

        Returns:
            (cypher_query, parameters) 元组
        """
        params: Dict[str, Any] = {
            "source_key": source_key,
            "source_value": source_value,
            "target_key": target_key,
            "target_value": target_value,
        }

        rel_type = self.relation_type.value
        cypher = f"""
        MATCH (source:{self.source_label} {{{source_key}: $source_value}})
        MATCH (target:{self.target_label} {{{target_key}: $target_value}})
        MERGE (source)-[r:{rel_type}]->(target)
        """

        if relation_properties and self.properties:
            set_clauses = [f"r.{k} = $rel_props.{k}" for k in self.properties if k in relation_properties]
            if set_clauses:
                params["rel_props"] = relation_properties
                cypher += " SET " + ", ".join(set_clauses)

        return cypher, params

    def get_create_cypher(
        self,
        source_key: str,
        source_value: Any,
        target_key: str,
        target_value: Any,
        relation_properties: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        """生成关系 CREATE Cypher 语句（不检查重复）

        Args:
            source_key: 源节点主键字段名
            source_value: 源节点主键值
            target_key: 目标节点主键字段名
            target_value: 目标节点主键值
            relation_properties: 关系属性（可选）

        Returns:
            (cypher_query, parameters) 元组
        """
        params: Dict[str, Any] = {
            "source_key": source_key,
            "source_value": source_value,
            "target_key": target_key,
            "target_value": target_value,
        }

        rel_type = self.relation_type.value
        cypher = f"""
        MATCH (source:{self.source_label} {{{source_key}: $source_value}})
        MATCH (target:{self.target_label} {{{target_key}: $target_value}})
        CREATE (source)-[r:{rel_type}]->(target)
        """

        if relation_properties and self.properties:
            set_clauses = [f"r.{k} = $rel_props.{k}" for k in self.properties if k in relation_properties]
            if set_clauses:
                params["rel_props"] = relation_properties
                cypher += " SET " + ", ".join(set_clauses)

        return cypher, params


# 预定义关系模板
BELONGS_TO_TEMPLATE = RelationTemplate(
    relation_type=RelationType.BELONGS_TO,
    source_label="Equipment",
    target_label="Department",
    properties=["since"],  # 入驻时间
)

LOCATED_AT_TEMPLATE = RelationTemplate(
    relation_type=RelationType.LOCATED_AT,
    source_label="Equipment",
    target_label="Department",
    properties=["location_detail"],  # 位置详情
)

USES_TEMPLATE = RelationTemplate(
    relation_type=RelationType.USES,
    source_label="Equipment",
    target_label="Consumable",
    properties=["usage_frequency"],  # 使用频率
)

HAS_MAINTENANCE_TEMPLATE = RelationTemplate(
    relation_type=RelationType.HAS_MAINTENANCE,
    source_label="Equipment",
    target_label="Maintenance",
    properties=["sequence"],  # 第几次维保
)

MAINTAINS_TEMPLATE = RelationTemplate(
    relation_type=RelationType.MAINTAINS,
    source_label="Supplier",
    target_label="Equipment",
    properties=["contract_id", "start_date", "end_date"],  # 维保合同信息
)

SUPPLIES_TEMPLATE = RelationTemplate(
    relation_type=RelationType.SUPPLIES,
    source_label="Supplier",
    target_label="Consumable",
    properties=["supply_price", "min_order"],  # 供应价格、最小订单量
)

PROVIDED_BY_TEMPLATE = RelationTemplate(
    relation_type=RelationType.PROVIDED_BY,
    source_label="Consumable",
    target_label="Supplier",
    properties=[],
)

HAS_CONTRACT_TEMPLATE = RelationTemplate(
    relation_type=RelationType.HAS_CONTRACT,
    source_label="Supplier",
    target_label="Contract",
    properties=["is_primary"],  # 是否主合同
)

COVERS_TEMPLATE = RelationTemplate(
    relation_type=RelationType.COVERS,
    source_label="Contract",
    target_label="Equipment",
    properties=["coverage_scope"],  # 覆盖范围
)


# 全局关系模板注册表
RELATION_TEMPLATES: Dict[str, RelationTemplate] = {
    "BELONGS_TO": BELONGS_TO_TEMPLATE,
    "LOCATED_AT": LOCATED_AT_TEMPLATE,
    "USES": USES_TEMPLATE,
    "HAS_MAINTENANCE": HAS_MAINTENANCE_TEMPLATE,
    "MAINTAINS": MAINTAINS_TEMPLATE,
    "SUPPLIES": SUPPLIES_TEMPLATE,
    "PROVIDED_BY": PROVIDED_BY_TEMPLATE,
    "HAS_CONTRACT": HAS_CONTRACT_TEMPLATE,
    "COVERS": COVERS_TEMPLATE,
}


def get_relation_template(relation_name: str) -> Optional[RelationTemplate]:
    """根据关系名称获取关系模板"""
    return RELATION_TEMPLATES.get(relation_name)


def get_all_relation_types() -> List[str]:
    """获取所有关系类型名称"""
    return list(RELATION_TEMPLATES.keys())
