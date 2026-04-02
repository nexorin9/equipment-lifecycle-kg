"""知识图谱 Schema 定义 - Neo4j 索引和约束"""

from typing import Dict, List

# 节点唯一性约束
CONSTRAINT_QUERIES = [
    # Equipment 节点唯一性约束
    """
    CREATE CONSTRAINT equipment_id_unique IF NOT EXISTS
    FOR (e:Equipment) REQUIRE e.equipment_id IS UNIQUE
    """,
    # Maintenance 节点唯一性约束
    """
    CREATE CONSTRAINT maintenance_record_id_unique IF NOT EXISTS
    FOR (m:Maintenance) REQUIRE m.record_id IS UNIQUE
    """,
    # Consumable 节点唯一性约束
    """
    CREATE CONSTRAINT consumable_id_unique IF NOT EXISTS
    FOR (c:Consumable) REQUIRE c.consumable_id IS UNIQUE
    """,
    # Supplier 节点唯一性约束
    """
    CREATE CONSTRAINT supplier_id_unique IF NOT EXISTS
    FOR (s:Supplier) REQUIRE s.supplier_id IS UNIQUE
    """,
    # Contract 节点唯一性约束
    """
    CREATE CONSTRAINT contract_id_unique IF NOT EXISTS
    FOR (ct:Contract) REQUIRE ct.contract_id IS UNIQUE
    """,
    # Department 节点唯一性约束
    """
    CREATE CONSTRAINT department_id_unique IF NOT EXISTS
    FOR (d:Department) REQUIRE d.department_id IS UNIQUE
    """,
]

# 节点索引（用于加速查询）
INDEX_QUERIES = [
    # Equipment 索引
    """
    CREATE INDEX equipment_model_index IF NOT EXISTS
    FOR (e:Equipment) ON (e.model)
    """,
    """
    CREATE INDEX equipment_department_index IF NOT EXISTS
    FOR (e:Equipment) ON (e.department)
    """,
    """
    CREATE INDEX equipment_warranty_expiry_index IF NOT EXISTS
    FOR (e:Equipment) ON (e.warranty_expiry)
    """,
    """
    CREATE INDEX equipment_responsible_person_index IF NOT EXISTS
    FOR (e:Equipment) ON (e.responsible_person)
    """,
    # Maintenance 索引
    """
    CREATE INDEX maintenance_equipment_id_index IF NOT EXISTS
    FOR (m:Maintenance) ON (m.equipment_id)
    """,
    """
    CREATE INDEX maintenance_date_index IF NOT EXISTS
    FOR (m:Maintenance) ON (m.maintenance_date)
    """,
    """
    CREATE INDEX maintenance_type_index IF NOT EXISTS
    FOR (m:Maintenance) ON (m.maintenance_type)
    """,
    # Consumable 索引
    """
    CREATE INDEX consumable_equipment_model_index IF NOT EXISTS
    FOR (c:Consumable) ON (c.equipment_model)
    """,
    """
    CREATE INDEX consumable_supplier_id_index IF NOT EXISTS
    FOR (c:Consumable) ON (c.supplier_id)
    """,
    # Supplier 索引
    """
    CREATE INDEX supplier_name_index IF NOT EXISTS
    FOR (s:Supplier) ON (s.name)
    """,
    # Contract 索引
    """
    CREATE INDEX contract_expiry_date_index IF NOT EXISTS
    FOR (ct:Contract) ON (ct.expiry_date)
    """,
    # Department 索引
    """
    CREATE INDEX department_name_index IF NOT EXISTS
    FOR (d:Department) ON (d.name)
    """,
]

# 关系索引（用于加速关系查询）
RELATION_INDEX_QUERIES = [
    # 设备-科室关系索引
    """
    CREATE INDEX relationship_belongs_to_index IF NOT EXISTS
    FOR ()-[r:BELONGS_TO]-() ON (r.since)
    """,
    # 设备-耗材关系索引
    """
    CREATE INDEX relationship_uses_index IF NOT EXISTS
    FOR ()-[r:USES]-() ON (r.usage_frequency)
    """,
    # 供应商-耗材关系索引
    """
    CREATE INDEX relationship_supplies_index IF NOT EXISTS
    FOR ()-[r:SUPPLIES]-() ON (r.supply_price)
    """,
]

# 全量 Schema 创建语句（一次性执行）
FULL_SCHEMA_CYPHER = "\n".join(
    [
        # 约束
        *CONSTRAINT_QUERIES,
        "",  # 空行分隔
        # 节点索引
        *INDEX_QUERIES,
        "",  # 空行分隔
        # 关系索引
        *RELATION_INDEX_QUERIES,
    ]
)

# Schema 验证查询
SCHEMA_VALIDATION_QUERIES = {
    "Equipment": "MATCH (e:Equipment) RETURN count(e) as count",
    "Maintenance": "MATCH (m:Maintenance) RETURN count(m) as count",
    "Consumable": "MATCH (c:Consumable) RETURN count(c) as count",
    "Supplier": "MATCH (s:Supplier) RETURN count(s) as count",
    "Contract": "MATCH (ct:Contract) RETURN count(ct) as count",
    "Department": "MATCH (d:Department) RETURN count(d) as count",
    "BELONGS_TO": "MATCH ()-[r:BELONGS_TO]->() RETURN count(r) as count",
    "LOCATED_AT": "MATCH ()-[r:LOCATED_AT]->() RETURN count(r) as count",
    "USES": "MATCH ()-[r:USES]->() RETURN count(r) as count",
    "HAS_MAINTENANCE": "MATCH ()-[r:HAS_MAINTENANCE]->() RETURN count(r) as count",
    "MAINTAINS": "MATCH ()-[r:MAINTAINS]->() RETURN count(r) as count",
    "SUPPLIES": "MATCH ()-[r:SUPPLIES]->() RETURN count(r) as count",
    "PROVIDED_BY": "MATCH ()-[r:PROVIDED_BY]->() RETURN count(r) as count",
    "HAS_CONTRACT": "MATCH ()-[r:HAS_CONTRACT]->() RETURN count(r) as count",
    "COVERS": "MATCH ()-[r:COVERS]->() RETURN count(r) as count",
}


def get_schema_setup_cypher() -> str:
    """获取完整的 Schema 设置 Cypher 语句"""
    return FULL_SCHEMA_CYPHER


def get_constraint_queries() -> List[str]:
    """获取所有约束创建语句"""
    return CONSTRAINT_QUERIES.copy()


def get_index_queries() -> List[str]:
    """获取所有索引创建语句"""
    return INDEX_QUERIES.copy()


def get_relation_index_queries() -> List[str]:
    """获取所有关系索引创建语句"""
    return RELATION_INDEX_QUERIES.copy()


def get_validation_query(entity_type: str) -> str:
    """获取指定实体类型的验证查询"""
    return SCHEMA_VALIDATION_QUERIES.get(entity_type, "")


def get_all_validation_queries() -> Dict[str, str]:
    """获取所有验证查询"""
    return SCHEMA_VALIDATION_QUERIES.copy()


# Schema 描述信息（用于文档和调试）
SCHEMA_DESCRIPTION = {
    "nodes": {
        "Equipment": {
            "label": "Equipment",
            "primary_key": "equipment_id",
            "properties": [
                "equipment_id (设备编号)",
                "name (设备名称)",
                "model (型号)",
                "purchase_date (购置日期)",
                "warranty_expiry (维保到期日)",
                "responsible_person (责任人)",
                "department (科室)",
                "purchase_amount (购置金额)",
            ],
            "description": "医院医疗设备节点",
        },
        "Maintenance": {
            "label": "Maintenance",
            "primary_key": "record_id",
            "properties": [
                "record_id (记录编号)",
                "equipment_id (设备编号)",
                "maintenance_type (维修类型)",
                "maintenance_date (维修日期)",
                "vendor (维修商)",
                "cost (费用)",
                "notes (备注)",
            ],
            "description": "设备维保记录节点",
        },
        "Consumable": {
            "label": "Consumable",
            "primary_key": "consumable_id",
            "properties": [
                "consumable_id (耗材编号)",
                "name (耗材名称)",
                "equipment_model (对应设备型号)",
                "unit (单位)",
                "unit_price (采购价)",
                "supplier_id (供应商编号)",
                "safety_stock (安全库存)",
            ],
            "description": "医疗耗材节点",
        },
        "Supplier": {
            "label": "Supplier",
            "primary_key": "supplier_id",
            "properties": [
                "supplier_id (供应商编号)",
                "name (供应商名称)",
            ],
            "description": "供应商节点",
        },
        "Contract": {
            "label": "Contract",
            "primary_key": "contract_id",
            "properties": [
                "contract_id (合同编号)",
                "supplier_name (供应商名称)",
                "summary (合同内容摘要)",
                "signed_date (签订日期)",
                "expiry_date (到期日期)",
                "warranty_type (维保类型)",
            ],
            "description": "供应商合同节点",
        },
        "Department": {
            "label": "Department",
            "primary_key": "department_id",
            "properties": [
                "department_id (科室编号)",
                "name (科室名称)",
                "staff_count (人数)",
                "bed_count (床位数)",
            ],
            "description": "医院科室节点",
        },
    },
    "relationships": {
        "BELONGS_TO": {
            "type": "BELONGS_TO",
            "source": "Equipment",
            "target": "Department",
            "properties": ["since"],
            "description": "设备归属科室关系",
        },
        "LOCATED_AT": {
            "type": "LOCATED_AT",
            "source": "Equipment",
            "target": "Department",
            "properties": ["location_detail"],
            "description": "设备位于科室关系",
        },
        "USES": {
            "type": "USES",
            "source": "Equipment",
            "target": "Consumable",
            "properties": ["usage_frequency"],
            "description": "设备使用耗材关系",
        },
        "HAS_MAINTENANCE": {
            "type": "HAS_MAINTENANCE",
            "source": "Equipment",
            "target": "Maintenance",
            "properties": ["sequence"],
            "description": "设备有维保记录关系",
        },
        "MAINTAINS": {
            "type": "MAINTAINS",
            "source": "Supplier",
            "target": "Equipment",
            "properties": ["contract_id", "start_date", "end_date"],
            "description": "供应商维护设备关系",
        },
        "SUPPLIES": {
            "type": "SUPPLIES",
            "source": "Supplier",
            "target": "Consumable",
            "properties": ["supply_price", "min_order"],
            "description": "供应商供应耗材关系",
        },
        "PROVIDED_BY": {
            "type": "PROVIDED_BY",
            "source": "Consumable",
            "target": "Supplier",
            "properties": [],
            "description": "耗材由供应商提供关系",
        },
        "HAS_CONTRACT": {
            "type": "HAS_CONTRACT",
            "source": "Supplier",
            "target": "Contract",
            "properties": ["is_primary"],
            "description": "供应商有合同关系",
        },
        "COVERS": {
            "type": "COVERS",
            "source": "Contract",
            "target": "Equipment",
            "properties": ["coverage_scope"],
            "description": "合同覆盖设备关系",
        },
    },
}
