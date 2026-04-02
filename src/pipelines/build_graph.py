"""知识图谱构建流水线 - 从 CSV 数据到完整知识图谱的端到端构建"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, TypedDict

from src.loaders.loader_factory import LoaderFactory
from src.kg import get_operations
from src.kg.exceptions import KGQueryError
from src.models.equipment import Equipment
from src.models.maintenance import MaintenanceRecord
from src.models.consumable import Consumable
from src.models.supplier import Supplier, Contract
from src.models.department import Department


class AllDataStruct(TypedDict):
    """所有加载数据的结构"""

    equipment: List[Equipment]
    maintenance: List[MaintenanceRecord]
    consumables: List[Consumable]
    contracts: List[Contract]
    suppliers: List[Supplier]
    departments: List[Department]


@dataclass
class NodeCountResult:
    """节点创建结果"""

    equipment: int = 0
    maintenance: int = 0
    consumables: int = 0
    suppliers: int = 0
    contracts: int = 0
    departments: int = 0

    @property
    def total(self) -> int:
        return (
            self.equipment
            + self.maintenance
            + self.consumables
            + self.suppliers
            + self.contracts
            + self.departments
        )


@dataclass
class RelationCountResult:
    """关系创建结果"""

    equipment_maintenance: int = 0
    equipment_consumable: int = 0
    supplier_consumable: int = 0
    equipment_department: int = 0
    contract_supplier: int = 0

    @property
    def total(self) -> int:
        return (
            self.equipment_maintenance
            + self.equipment_consumable
            + self.supplier_consumable
            + self.equipment_department
            + self.contract_supplier
        )


@dataclass
class BuildResult:
    """图谱构建结果"""

    success: bool
    message: str
    duration_seconds: float
    nodes_created: NodeCountResult = field(default_factory=NodeCountResult)
    relations_created: RelationCountResult = field(default_factory=RelationCountResult)
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，便于输出"""
        return {
            "success": self.success,
            "message": self.message,
            "duration_seconds": round(self.duration_seconds, 2),
            "nodes": {
                "equipment": self.nodes_created.equipment,
                "maintenance": self.nodes_created.maintenance,
                "consumables": self.nodes_created.consumables,
                "suppliers": self.nodes_created.suppliers,
                "contracts": self.nodes_created.contracts,
                "departments": self.nodes_created.departments,
                "total": self.nodes_created.total,
            },
            "relations": {
                "equipment_maintenance": self.relations_created.equipment_maintenance,
                "equipment_consumable": self.relations_created.equipment_consumable,
                "supplier_consumable": self.relations_created.supplier_consumable,
                "equipment_department": self.relations_created.equipment_department,
                "contract_supplier": self.relations_created.contract_supplier,
                "total": self.relations_created.total,
            },
            "errors": self.errors,
        }


class GraphBuilder:
    """知识图谱构建器

    负责从 CSV 文件加载数据并构建完整的知识图谱。
    支持增量构建和完整重构建。
    """

    def __init__(self, data_dir: str = "data"):
        """初始化图谱构建器

        Args:
            data_dir: CSV 数据文件所在目录
        """
        self.data_dir = data_dir
        self._operations = get_operations()
        self._data: Optional[AllDataStruct] = None

    def load_all_data(self) -> AllDataStruct:
        """加载所有 CSV 数据

        Returns:
            AllDataStruct: 包含所有数据的结构

        Raises:
            Exception: 数据加载失败时抛出
        """
        try:
            raw_data = LoaderFactory.load_all(self.data_dir)

            self._data = AllDataStruct(
                equipment=raw_data.get("equipment", []),
                maintenance=raw_data.get("maintenance", []),
                consumables=raw_data.get("consumables", []),
                contracts=raw_data.get("contracts", []),
                suppliers=raw_data.get("suppliers", []),
                departments=raw_data.get("departments", []),
            )

            return self._data

        except Exception as e:
            raise Exception(f"加载数据失败: {str(e)}") from e

    @property
    def data(self) -> AllDataStruct:
        """获取已加载的数据"""
        if self._data is None:
            self.load_all_data()
        return self._data

    def create_all_nodes(self) -> NodeCountResult:
        """创建所有节点

        按照以下顺序创建节点：
        1. 科室节点（其他节点的关联基础）
        2. 供应商节点
        3. 合同节点
        4. 设备节点
        5. 耗材节点
        6. 维保记录节点

        Returns:
            NodeCountResult: 各类型节点创建数量
        """
        result = NodeCountResult()

        # 1. 创建科室节点（先创建，因为设备会关联到科室）
        for dept in self.data["departments"]:
            try:
                self._operations.create_department_node(dept)
                result.departments += 1
            except KGQueryError:
                continue

        # 2. 创建供应商节点
        for supplier in self.data["suppliers"]:
            try:
                self._operations.create_supplier_node(supplier)
                result.suppliers += 1
            except KGQueryError:
                continue

        # 3. 创建合同节点
        for contract in self.data["contracts"]:
            try:
                self._operations.create_contract_node(contract)
                result.contracts += 1
            except KGQueryError:
                continue

        # 4. 创建设备节点
        for equipment in self.data["equipment"]:
            try:
                self._operations.create_equipment_node(equipment)
                result.equipment += 1
            except KGQueryError:
                continue

        # 5. 创建耗材节点
        for consumable in self.data["consumables"]:
            try:
                self._operations.create_consumable_node(consumable)
                result.consumables += 1
            except KGQueryError:
                continue

        # 6. 创建维保记录节点
        for maintenance in self.data["maintenance"]:
            try:
                self._operations.create_maintenance_node(maintenance)
                result.maintenance += 1
            except KGQueryError:
                continue

        return result

    def create_all_relations(self) -> RelationCountResult:
        """创建所有关系

        按照以下顺序创建关系：
        1. 设备-维保记录关系 (HAS_MAINTENANCE)
        2. 设备-耗材关系 (USES)
        3. 供应商-耗材关系 (SUPPLIES)
        4. 设备-科室关系 (BELONGS_TO)
        5. 合同-供应商关系 (HAS_CONTRACT)

        Returns:
            RelationCountResult: 各类型关系创建数量
        """
        result = RelationCountResult()

        # 1. 设备-维保记录关系
        # 按设备编号分组维保记录
        maintenance_by_equipment: Dict[str, List[MaintenanceRecord]] = {}
        for maint in self.data["maintenance"]:
            if maint.equipment_id not in maintenance_by_equipment:
                maintenance_by_equipment[maint.equipment_id] = []
            maintenance_by_equipment[maint.equipment_id].append(maint)

        for equipment_id, records in maintenance_by_equipment.items():
            try:
                count = self._operations.create_equipment_maintenance_relations(
                    equipment_id, records
                )
                result.equipment_maintenance += count
            except KGQueryError:
                continue

        # 2. 设备-耗材关系（通过设备型号匹配）
        # 按设备型号分组耗材
        consumables_by_model: Dict[str, List[Consumable]] = {}
        for consumable in self.data["consumables"]:
            model = consumable.equipment_model
            if model not in consumables_by_model:
                consumables_by_model[model] = []
            consumables_by_model[model].append(consumable)

        # 获取所有设备型号，然后为每型号的设备创建耗材关系
        equipment_models = set(eq.model for eq in self.data["equipment"])
        for model in equipment_models:
            if model in consumables_by_model:
                try:
                    count = self._operations.create_equipment_consumable_relations(
                        model, consumables_by_model[model]
                    )
                    result.equipment_consumable += count
                except KGQueryError:
                    continue

        # 3. 供应商-耗材关系
        # 按供应商编号分组耗材
        consumables_by_supplier: Dict[str, List[Consumable]] = {}
        for consumable in self.data["consumables"]:
            sid = consumable.supplier_id
            if sid not in consumables_by_supplier:
                consumables_by_supplier[sid] = []
            consumables_by_supplier[sid].append(consumable)

        for supplier_id, consumables in consumables_by_supplier.items():
            try:
                count = self._operations.create_supplier_consumable_relations(
                    supplier_id, consumables
                )
                result.supplier_consumable += count
            except KGQueryError:
                continue

        # 4. 设备-科室关系
        # 通过科室名称匹配：Equipment.department -> Department.name
        dept_name_to_id: Dict[str, str] = {
            dept.name: dept.department_id for dept in self.data["departments"]
        }

        for equipment in self.data["equipment"]:
            dept_name = equipment.department
            if dept_name in dept_name_to_id:
                try:
                    success = self._operations.create_equipment_department_relation(
                        equipment.equipment_id,
                        dept_name_to_id[dept_name],
                        relation_type="BELONGS_TO",
                    )
                    if success:
                        result.equipment_department += 1
                except KGQueryError:
                    continue

        # 5. 合同-供应商关系
        # 通过供应商名称匹配：Contract.supplier_name -> Supplier.name
        supplier_name_to_id: Dict[str, str] = {
            supp.name: supp.supplier_id for supp in self.data["suppliers"]
        }

        for contract in self.data["contracts"]:
            supplier_name = contract.supplier_name
            if supplier_name in supplier_name_to_id:
                try:
                    from src.kg import RelationInput

                    rel_input = RelationInput(
                        source_label="Contract",
                        source_id_field="contract_id",
                        source_id_value=contract.contract_id,
                        target_label="Supplier",
                        target_id_field="supplier_id",
                        target_id_value=supplier_name_to_id[supplier_name],
                        relation_type="HAS_CONTRACT",
                    )
                    count = self._operations.bulk_create_relations([rel_input])
                    if count > 0:
                        result.contract_supplier += 1
                except KGQueryError:
                    continue

        return result

    def build_full_graph(self, clear_existing: bool = True) -> BuildResult:
        """构建完整知识图谱

        完整流程：
        1. 加载所有数据
        2. 清空现有图谱（可选）
        3. 创建所有节点
        4. 创建所有关系

        Args:
            clear_existing: 是否清空现有图谱

        Returns:
            BuildResult: 构建结果
        """
        start_time = time.time()
        errors: List[str] = []

        try:
            # 步骤1: 加载数据
            self.load_all_data()

            # 步骤2: 清空现有图谱
            if clear_existing:
                try:
                    deleted = self._operations.delete_all_nodes()
                except KGQueryError:
                    errors.append("清空图谱时出现错误，继续构建...")

            # 步骤3: 创建所有节点
            nodes_result = self.create_all_nodes()

            # 步骤4: 创建所有关系
            relations_result = self.create_all_relations()

            duration = time.time() - start_time

            return BuildResult(
                success=True,
                message="图谱构建成功",
                duration_seconds=duration,
                nodes_created=nodes_result,
                relations_created=relations_result,
                errors=errors,
            )

        except Exception as e:
            duration = time.time() - start_time
            return BuildResult(
                success=False,
                message=f"图谱构建失败: {str(e)}",
                duration_seconds=duration,
                errors=errors + [str(e)],
            )


def build_full_graph(data_dir: str = "data", clear_existing: bool = True) -> BuildResult:
    """快捷函数：构建完整知识图谱

    Args:
        data_dir: CSV 数据文件所在目录
        clear_existing: 是否清空现有图谱

    Returns:
        BuildResult: 构建结果
    """
    builder = GraphBuilder(data_dir=data_dir)
    return builder.build_full_graph(clear_existing=clear_existing)