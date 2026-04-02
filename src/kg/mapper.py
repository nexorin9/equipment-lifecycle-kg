"""数据模型到 Neo4j 的映射器 - 将 Python 对象转换为 Cypher 参数"""

from typing import Any, Dict, List, Optional

from src.models.equipment import Equipment
from src.models.maintenance import MaintenanceRecord
from src.models.consumable import Consumable
from src.models.supplier import Supplier, Contract
from src.models.department import Department


def equipment_to_cypher_params(equipment: Equipment) -> Dict[str, Any]:
    """将 Equipment 对象转换为 Neo4j 属性字典

    Args:
        equipment: Equipment 实例

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典
    """
    return equipment.to_neo4j_properties()


def maintenance_to_cypher_params(record: MaintenanceRecord) -> Dict[str, Any]:
    """将 MaintenanceRecord 对象转换为 Neo4j 属性字典

    Args:
        record: MaintenanceRecord 实例

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典
    """
    return record.to_neo4j_properties()


def consumable_to_cypher_params(consumable: Consumable) -> Dict[str, Any]:
    """将 Consumable 对象转换为 Neo4j 属性字典

    Args:
        consumable: Consumable 实例

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典
    """
    return consumable.to_neo4j_properties()


def supplier_to_cypher_params(supplier: Supplier) -> Dict[str, Any]:
    """将 Supplier 对象转换为 Neo4j 属性字典

    Args:
        supplier: Supplier 实例

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典
    """
    return supplier.to_neo4j_properties()


def contract_to_cypher_params(contract: Contract) -> Dict[str, Any]:
    """将 Contract 对象转换为 Neo4j 属性字典

    Args:
        contract: Contract 实例

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典
    """
    return contract.to_neo4j_properties()


def department_to_cypher_params(department: Department) -> Dict[str, Any]:
    """将 Department 对象转换为 Neo4j 属性字典

    Args:
        department: Department 实例

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典
    """
    return department.to_neo4j_properties()


# 类型到映射函数的映射表
MODEL_MAPPER: Dict[str, callable] = {
    "Equipment": equipment_to_cypher_params,
    "Maintenance": maintenance_to_cypher_params,
    "Consumable": consumable_to_cypher_params,
    "Supplier": supplier_to_cypher_params,
    "Contract": contract_to_cypher_params,
    "Department": department_to_cypher_params,
}


def model_to_cypher_params(model_obj: Any) -> Dict[str, Any]:
    """将任意数据模型对象转换为 Neo4j 属性字典

    Args:
        model_obj: 数据模型实例（Equipment, MaintenanceRecord, Consumable, Supplier, Contract, Department）

    Returns:
        Neo4j CREATE/MERGE 语句使用的参数字典

    Raises:
        ValueError: 当对象类型不支持时
    """
    model_name = model_obj.__class__.__name__
    mapper = MODEL_MAPPER.get(model_name)
    if mapper is None:
        raise ValueError(f"Unsupported model type: {model_name}")
    return mapper(model_obj)


# 关系参数映射函数
def create_relation_params(
    source_id: str,
    target_id: str,
    relation_type: str,
    properties: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """创建关系所需的参数字典

    Args:
        source_id: 源节点 ID
        target_id: 目标节点 ID
        relation_type: 关系类型
        properties: 关系属性（可选）

    Returns:
        关系参数字典
    """
    params = {
        "source_id": source_id,
        "target_id": target_id,
        "relation_type": relation_type,
    }
    if properties:
        params["relation_properties"] = properties
    return params


# 设备-科室关系参数
def equipment_department_relation_params(
    equipment_id: str,
    department_id: str,
    relation_type: str = "BELONGS_TO",
    extra_props: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """创建设备-科室关系的参数字典

    Args:
        equipment_id: 设备编号
        department_id: 科室编号
        relation_type: 关系类型（BELONGS_TO 或 LOCATED_AT）
        extra_props: 额外关系属性

    Returns:
        关系参数字典
    """
    return create_relation_params(
        source_id=equipment_id,
        target_id=department_id,
        relation_type=relation_type,
        properties=extra_props,
    )


# 设备-维保记录关系参数
def equipment_maintenance_relation_params(
    equipment_id: str,
    record_id: str,
    sequence: Optional[int] = None,
) -> Dict[str, Any]:
    """创建设备-维保记录关系的参数字典

    Args:
        equipment_id: 设备编号
        record_id: 维保记录编号
        sequence: 维保顺序号

    Returns:
        关系参数字典
    """
    props = {}
    if sequence is not None:
        props["sequence"] = sequence
    return create_relation_params(
        source_id=equipment_id,
        target_id=record_id,
        relation_type="HAS_MAINTENANCE",
        properties=props if props else None,
    )


# 设备-耗材关系参数
def equipment_consumable_relation_params(
    equipment_id: str,
    consumable_id: str,
    usage_frequency: Optional[str] = None,
) -> Dict[str, Any]:
    """创建设备-耗材关系的参数字典

    Args:
        equipment_id: 设备编号
        consumable_id: 耗材编号
        usage_frequency: 使用频率

    Returns:
        关系参数字典
    """
    props = {}
    if usage_frequency:
        props["usage_frequency"] = usage_frequency
    return create_relation_params(
        source_id=equipment_id,
        target_id=consumable_id,
        relation_type="USES",
        properties=props if props else None,
    )


# 供应商-耗材关系参数
def supplier_consumable_relation_params(
    supplier_id: str,
    consumable_id: str,
    supply_price: Optional[float] = None,
    min_order: Optional[int] = None,
) -> Dict[str, Any]:
    """创建供应商-耗材关系的参数字典

    Args:
        supplier_id: 供应商编号
        consumable_id: 耗材编号
        supply_price: 供应价格
        min_order: 最小订单量

    Returns:
        关系参数字典
    """
    props = {}
    if supply_price is not None:
        props["supply_price"] = supply_price
    if min_order is not None:
        props["min_order"] = min_order
    return create_relation_params(
        source_id=supplier_id,
        target_id=consumable_id,
        relation_type="SUPPLIES",
        properties=props if props else None,
    )


# 供应商-设备关系参数（维保服务）
def supplier_equipment_maintenance_relation_params(
    supplier_id: str,
    equipment_id: str,
    contract_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Dict[str, Any]:
    """创建供应商-设备（维保）关系的参数字典

    Args:
        supplier_id: 供应商编号
        equipment_id: 设备编号
        contract_id: 合同编号
        start_date: 维保开始日期
        end_date: 维保结束日期

    Returns:
        关系参数字典
    """
    props = {}
    if contract_id:
        props["contract_id"] = contract_id
    if start_date:
        props["start_date"] = start_date
    if end_date:
        props["end_date"] = end_date
    return create_relation_params(
        source_id=supplier_id,
        target_id=equipment_id,
        relation_type="MAINTAINS",
        properties=props if props else None,
    )


# 供应商-合同关系参数
def supplier_contract_relation_params(
    supplier_id: str,
    contract_id: str,
    is_primary: bool = False,
) -> Dict[str, Any]:
    """创建供应商-合同关系的参数字典

    Args:
        supplier_id: 供应商编号
        contract_id: 合同编号
        is_primary: 是否主合同

    Returns:
        关系参数字典
    """
    props = {"is_primary": is_primary}
    return create_relation_params(
        source_id=supplier_id,
        target_id=contract_id,
        relation_type="HAS_CONTRACT",
        properties=props,
    )


# 合同-设备关系参数
def contract_equipment_relation_params(
    contract_id: str,
    equipment_id: str,
    coverage_scope: Optional[str] = None,
) -> Dict[str, Any]:
    """创建合同-设备关系的参数字典

    Args:
        contract_id: 合同编号
        equipment_id: 设备编号
        coverage_scope: 覆盖范围描述

    Returns:
        关系参数字典
    """
    props = {}
    if coverage_scope:
        props["coverage_scope"] = coverage_scope
    return create_relation_params(
        source_id=contract_id,
        target_id=equipment_id,
        relation_type="COVERS",
        properties=props if props else None,
    )


# 耗材-供应商关系参数
def consumable_supplier_relation_params(
    consumable_id: str,
    supplier_id: str,
) -> Dict[str, Any]:
    """创建耗材-供应商关系的参数字典

    Args:
        consumable_id: 耗材编号
        supplier_id: 供应商编号

    Returns:
        关系参数字典
    """
    return create_relation_params(
        source_id=consumable_id,
        target_id=supplier_id,
        relation_type="PROVIDED_BY",
        properties=None,
    )


# 批量转换辅助函数
def batch_convert_models(
    models: List[Any],
) -> List[Dict[str, Any]]:
    """批量将数据模型对象转换为 Cypher 参数

    Args:
        models: 数据模型对象列表

    Returns:
        Cypher 参数字典列表
    """
    return [model_to_cypher_params(m) for m in models]


# 主键提取函数
def extract_primary_key(model_obj: Any) -> str:
    """提取数据模型对象的主键值

    Args:
        model_obj: 数据模型实例

    Returns:
        主键值

    Raises:
        ValueError: 当对象类型不支持时
    """
    model_name = model_obj.__class__.__name__
    key_map = {
        "Equipment": "equipment_id",
        "MaintenanceRecord": "record_id",
        "Consumable": "consumable_id",
        "Supplier": "supplier_id",
        "Contract": "contract_id",
        "Department": "department_id",
    }
    key = key_map.get(model_name)
    if key is None:
        raise ValueError(f"Unsupported model type: {model_name}")
    return getattr(model_obj, key)
