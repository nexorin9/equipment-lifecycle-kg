"""知识图谱节点 CRUD 操作模块 - 节点的创建、查询、更新、删除"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

from src.kg.connection import Neo4jConnection, get_connection
from src.kg.exceptions import KGQueryError
from src.kg.mapper import (
    equipment_to_cypher_params,
    maintenance_to_cypher_params,
    consumable_to_cypher_params,
    supplier_to_cypher_params,
    contract_to_cypher_params,
    department_to_cypher_params,
)
from src.kg.relations import (
    BELONGS_TO_TEMPLATE,
    LOCATED_AT_TEMPLATE,
    get_relation_template,
)
from src.models.equipment import Equipment
from src.models.maintenance import MaintenanceRecord
from src.models.consumable import Consumable
from src.models.supplier import Supplier, Contract
from src.models.department import Department


@dataclass
class RelationInput:
    """批量创建关系的输入结构"""

    source_label: str  # 源节点标签
    source_id_field: str  # 源节点主键字段名
    source_id_value: Any  # 源节点主键值
    target_label: str  # 目标节点标签
    target_id_field: str  # 目标节点主键字段名
    target_id_value: Any  # 目标节点主键值
    relation_type: str  # 关系类型
    properties: Optional[Dict[str, Any]] = None  # 关系属性


class GraphOperations:
    """知识图谱节点 CRUD 操作类

    提供节点的创建、查询、更新、删除等基础操作。
    使用 MERGE 语句实现 upsert 语义（存在则更新，不存在则创建）。
    """

    def __init__(self, connection: Optional[Neo4jConnection] = None):
        """初始化图谱操作类

        Args:
            connection: Neo4j 连接实例，若为 None 则使用全局连接
        """
        self._connection = connection or get_connection()

    def _execute_cypher(
        self, cypher: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """执行 Cypher 查询

        Args:
            cypher: Cypher 查询语句
            parameters: 查询参数

        Returns:
            查询结果列表

        Raises:
            KGQueryError: 查询执行失败时抛出
        """
        return self._connection.execute_query(cypher, parameters)

    def _execute_write(
        self, cypher: str, parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """执行写操作

        Args:
            cypher: Cypher 写语句
            parameters: 写语句参数

        Returns:
            包含计数器的结果字典

        Raises:
            KGQueryError: 写操作失败时抛出
        """
        return self._connection.execute_write(cypher, parameters)

    # ==================== Equipment 节点操作 ====================

    def create_equipment_node(self, equipment: Equipment) -> str:
        """创建设备节点

        使用 MERGE 语句实现 upsert：若设备编号已存在则更新属性，不存在则创建。

        Args:
            equipment: 设备对象

        Returns:
            str: 设备编号（equipment_id）

        Raises:
            KGQueryError: 创建失败时抛出
        """
        cypher = """
        MERGE (e:Equipment {equipment_id: $equipment_id})
        SET e.name = $name,
            e.model = $model,
            e.purchase_date = $purchase_date,
            e.warranty_expiry = $warranty_expiry,
            e.responsible_person = $responsible_person,
            e.department = $department,
            e.purchase_amount = $purchase_amount
        RETURN e.equipment_id AS equipment_id
        """
        params = equipment_to_cypher_params(equipment)
        result = self._execute_cypher(cypher, params)
        if result:
            return result[0]["equipment_id"]
        raise KGQueryError(
            message="创建设备节点失败",
            details=f"equipment_id: {equipment.equipment_id}",
        )

    def get_equipment_by_id(self, equipment_id: str) -> Optional[Equipment]:
        """根据设备编号查询设备

        Args:
            equipment_id: 设备编号

        Returns:
            Optional[Equipment]: 设备对象，若不存在则返回 None
        """
        cypher = """
        MATCH (e:Equipment {equipment_id: $equipment_id})
        RETURN e.equipment_id AS equipment_id,
               e.name AS name,
               e.model AS model,
               e.purchase_date AS purchase_date,
               e.warranty_expiry AS warranty_expiry,
               e.responsible_person AS responsible_person,
               e.department AS department,
               e.purchase_amount AS purchase_amount
        """
        params = {"equipment_id": equipment_id}
        result = self._execute_cypher(cypher, params)
        if not result:
            return None
        record = result[0]
        return Equipment(
            equipment_id=record["equipment_id"],
            name=record["name"],
            model=record["model"],
            purchase_date=record["purchase_date"],
            warranty_expiry=record["warranty_expiry"],
            responsible_person=record["responsible_person"],
            department=record["department"],
            purchase_amount=float(record["purchase_amount"]),
        )

    def get_all_equipment(self, limit: int = 100) -> List[Equipment]:
        """查询所有设备

        Args:
            limit: 返回数量限制

        Returns:
            设备列表
        """
        cypher = """
        MATCH (e:Equipment)
        RETURN e.equipment_id AS equipment_id,
               e.name AS name,
               e.model AS model,
               e.purchase_date AS purchase_date,
               e.warranty_expiry AS warranty_expiry,
               e.responsible_person AS responsible_person,
               e.department AS department,
               e.purchase_amount AS purchase_amount
        LIMIT $limit
        """
        params = {"limit": limit}
        result = self._execute_cypher(cypher, params)
        return [
            Equipment(
                equipment_id=r["equipment_id"],
                name=r["name"],
                model=r["model"],
                purchase_date=r["purchase_date"],
                warranty_expiry=r["warranty_expiry"],
                responsible_person=r["responsible_person"],
                department=r["department"],
                purchase_amount=float(r["purchase_amount"]),
            )
            for r in result
        ]

    def update_equipment_node(self, equipment: Equipment) -> bool:
        """更新设备节点

        Args:
            equipment: 设备对象（根据 equipment_id 定位）

        Returns:
            bool: 更新是否成功
        """
        cypher = """
        MATCH (e:Equipment {equipment_id: $equipment_id})
        SET e.name = $name,
            e.model = $model,
            e.purchase_date = $purchase_date,
            e.warranty_expiry = $warranty_expiry,
            e.responsible_person = $responsible_person,
            e.department = $department,
            e.purchase_amount = $purchase_amount
        RETURN e.equipment_id AS equipment_id
        """
        params = equipment_to_cypher_params(equipment)
        result = self._execute_cypher(cypher, params)
        return len(result) > 0

    def delete_equipment_node(self, equipment_id: str) -> bool:
        """删除设备节点

        Args:
            equipment_id: 设备编号

        Returns:
            bool: 删除是否成功
        """
        cypher = """
        MATCH (e:Equipment {equipment_id: $equipment_id})
        DELETE e
        RETURN count(*) AS deleted_count
        """
        params = {"equipment_id": equipment_id}
        result = self._execute_cypher(cypher, params)
        return len(result) > 0 and result[0].get("deleted_count", 0) >= 0

    # ==================== Maintenance 节点操作 ====================

    def create_maintenance_node(self, record: MaintenanceRecord) -> str:
        """创建维保记录节点

        Args:
            record: 维保记录对象

        Returns:
            str: 记录编号（record_id）
        """
        cypher = """
        MERGE (m:Maintenance {record_id: $record_id})
        SET m.equipment_id = $equipment_id,
            m.maintenance_type = $maintenance_type,
            m.maintenance_date = $maintenance_date,
            m.vendor = $vendor,
            m.cost = $cost,
            m.notes = $notes
        RETURN m.record_id AS record_id
        """
        params = maintenance_to_cypher_params(record)
        result = self._execute_cypher(cypher, params)
        if result:
            return result[0]["record_id"]
        raise KGQueryError(
            message="创建维保记录节点失败",
            details=f"record_id: {record.record_id}",
        )

    def get_maintenance_by_id(self, record_id: str) -> Optional[MaintenanceRecord]:
        """根据记录编号查询维保记录

        Args:
            record_id: 记录编号

        Returns:
            Optional[MaintenanceRecord]: 维保记录对象
        """
        cypher = """
        MATCH (m:Maintenance {record_id: $record_id})
        RETURN m.record_id AS record_id,
               m.equipment_id AS equipment_id,
               m.maintenance_type AS maintenance_type,
               m.maintenance_date AS maintenance_date,
               m.vendor AS vendor,
               m.cost AS cost,
               m.notes AS notes
        """
        params = {"record_id": record_id}
        result = self._execute_cypher(cypher, params)
        if not result:
            return None
        record = result[0]
        return MaintenanceRecord(
            record_id=record["record_id"],
            equipment_id=record["equipment_id"],
            maintenance_type=record["maintenance_type"],
            maintenance_date=record["maintenance_date"],
            vendor=record["vendor"],
            cost=float(record["cost"]) if record["cost"] else 0.0,
            notes=record.get("notes", ""),
        )

    def get_maintenance_by_equipment(
        self, equipment_id: str
    ) -> List[MaintenanceRecord]:
        """查询某设备的所有维保记录

        Args:
            equipment_id: 设备编号

        Returns:
            维保记录列表
        """
        cypher = """
        MATCH (m:Maintenance {equipment_id: $equipment_id})
        RETURN m.record_id AS record_id,
               m.equipment_id AS equipment_id,
               m.maintenance_type AS maintenance_type,
               m.maintenance_date AS maintenance_date,
               m.vendor AS vendor,
               m.cost AS cost,
               m.notes AS notes
        ORDER BY m.maintenance_date DESC
        """
        params = {"equipment_id": equipment_id}
        result = self._execute_cypher(cypher, params)
        return [
            MaintenanceRecord(
                record_id=r["record_id"],
                equipment_id=r["equipment_id"],
                maintenance_type=r["maintenance_type"],
                maintenance_date=r["maintenance_date"],
                vendor=r["vendor"],
                cost=float(r["cost"]) if r["cost"] else 0.0,
                notes=r.get("notes", ""),
            )
            for r in result
        ]

    # ==================== Consumable 节点操作 ====================

    def create_consumable_node(self, consumable: Consumable) -> str:
        """创建耗材节点

        Args:
            consumable: 耗材对象

        Returns:
            str: 耗材编号（consumable_id）
        """
        cypher = """
        MERGE (c:Consumable {consumable_id: $consumable_id})
        SET c.name = $name,
            c.equipment_model = $equipment_model,
            c.unit = $unit,
            c.unit_price = $unit_price,
            c.supplier_id = $supplier_id,
            c.safety_stock = $safety_stock
        RETURN c.consumable_id AS consumable_id
        """
        params = consumable_to_cypher_params(consumable)
        result = self._execute_cypher(cypher, params)
        if result:
            return result[0]["consumable_id"]
        raise KGQueryError(
            message="创建耗材节点失败",
            details=f"consumable_id: {consumable.consumable_id}",
        )

    def get_consumable_by_id(
        self, consumable_id: str
    ) -> Optional[Consumable]:
        """根据耗材编号查询耗材

        Args:
            consumable_id: 耗材编号

        Returns:
            Optional[Consumable]: 耗材对象
        """
        cypher = """
        MATCH (c:Consumable {consumable_id: $consumable_id})
        RETURN c.consumable_id AS consumable_id,
               c.name AS name,
               c.equipment_model AS equipment_model,
               c.unit AS unit,
               c.unit_price AS unit_price,
               c.supplier_id AS supplier_id,
               c.safety_stock AS safety_stock
        """
        params = {"consumable_id": consumable_id}
        result = self._execute_cypher(cypher, params)
        if not result:
            return None
        record = result[0]
        return Consumable(
            consumable_id=record["consumable_id"],
            name=record["name"],
            equipment_model=record["equipment_model"],
            unit=record["unit"],
            unit_price=float(record["unit_price"]),
            supplier_id=record["supplier_id"],
            safety_stock=int(record["safety_stock"]),
        )

    # ==================== Supplier 节点操作 ====================

    def create_supplier_node(self, supplier: Supplier) -> str:
        """创建供应商节点

        Args:
            supplier: 供应商对象

        Returns:
            str: 供应商编号（supplier_id）
        """
        cypher = """
        MERGE (s:Supplier {supplier_id: $supplier_id})
        SET s.name = $name
        RETURN s.supplier_id AS supplier_id
        """
        params = supplier_to_cypher_params(supplier)
        result = self._execute_cypher(cypher, params)
        if result:
            return result[0]["supplier_id"]
        raise KGQueryError(
            message="创建供应商节点失败",
            details=f"supplier_id: {supplier.supplier_id}",
        )

    def get_supplier_by_id(self, supplier_id: str) -> Optional[Supplier]:
        """根据供应商编号查询供应商

        Args:
            supplier_id: 供应商编号

        Returns:
            Optional[Supplier]: 供应商对象
        """
        cypher = """
        MATCH (s:Supplier {supplier_id: $supplier_id})
        RETURN s.supplier_id AS supplier_id,
               s.name AS name
        """
        params = {"supplier_id": supplier_id}
        result = self._execute_cypher(cypher, params)
        if not result:
            return None
        record = result[0]
        return Supplier(
            supplier_id=record["supplier_id"],
            name=record["name"],
        )

    # ==================== Contract 节点操作 ====================

    def create_contract_node(self, contract: Contract) -> str:
        """创建合同节点

        Args:
            contract: 合同对象

        Returns:
            str: 合同编号（contract_id）
        """
        cypher = """
        MERGE (c:Contract {contract_id: $contract_id})
        SET c.supplier_name = $supplier_name,
            c.summary = $summary,
            c.signed_date = $signed_date,
            c.expiry_date = $expiry_date,
            c.warranty_type = $warranty_type
        RETURN c.contract_id AS contract_id
        """
        params = contract_to_cypher_params(contract)
        result = self._execute_cypher(cypher, params)
        if result:
            return result[0]["contract_id"]
        raise KGQueryError(
            message="创建合同节点失败",
            details=f"contract_id: {contract.contract_id}",
        )

    # ==================== Department 节点操作 ====================

    def create_department_node(self, department: Department) -> str:
        """创建科室节点

        Args:
            department: 科室对象

        Returns:
            str: 科室编号（department_id）
        """
        cypher = """
        MERGE (d:Department {department_id: $department_id})
        SET d.name = $name,
            d.staff_count = $staff_count,
            d.bed_count = $bed_count
        RETURN d.department_id AS department_id
        """
        params = department_to_cypher_params(department)
        result = self._execute_cypher(cypher, params)
        if result:
            return result[0]["department_id"]
        raise KGQueryError(
            message="创建科室节点失败",
            details=f"department_id: {department.department_id}",
        )

    def get_department_by_id(self, department_id: str) -> Optional[Department]:
        """根据科室编号查询科室

        Args:
            department_id: 科室编号

        Returns:
            Optional[Department]: 科室对象
        """
        cypher = """
        MATCH (d:Department {department_id: $department_id})
        RETURN d.department_id AS department_id,
               d.name AS name,
               d.staff_count AS staff_count,
               d.bed_count AS bed_count
        """
        params = {"department_id": department_id}
        result = self._execute_cypher(cypher, params)
        if not result:
            return None
        record = result[0]
        return Department(
            department_id=record["department_id"],
            name=record["name"],
            staff_count=int(record["staff_count"]),
            bed_count=int(record["bed_count"]),
        )

    # ==================== 批量操作 ====================

    def create_equipment_nodes_batch(
        self, equipment_list: List[Equipment]
    ) -> int:
        """批量创建设备节点

        Args:
            equipment_list: 设备列表

        Returns:
            int: 成功创建/更新的设备数量
        """
        count = 0
        for equipment in equipment_list:
            try:
                self.create_equipment_node(equipment)
                count += 1
            except KGQueryError:
                continue
        return count

    def create_maintenance_nodes_batch(
        self, records: List[MaintenanceRecord]
    ) -> int:
        """批量创建维保记录节点

        Args:
            records: 维保记录列表

        Returns:
            int: 成功创建/更新的记录数量
        """
        count = 0
        for record in records:
            try:
                self.create_maintenance_node(record)
                count += 1
            except KGQueryError:
                continue
        return count

    def create_consumable_nodes_batch(
        self, consumables: List[Consumable]
    ) -> int:
        """批量创建耗材节点

        Args:
            consumables: 耗材列表

        Returns:
            int: 成功创建/更新的耗材数量
        """
        count = 0
        for consumable in consumables:
            try:
                self.create_consumable_node(consumable)
                count += 1
            except KGQueryError:
                continue
        return count

    def create_supplier_nodes_batch(self, suppliers: List[Supplier]) -> int:
        """批量创建供应商节点

        Args:
            suppliers: 供应商列表

        Returns:
            int: 成功创建/更新的供应商数量
        """
        count = 0
        for supplier in suppliers:
            try:
                self.create_supplier_node(supplier)
                count += 1
            except KGQueryError:
                continue
        return count

    def create_contract_nodes_batch(self, contracts: List[Contract]) -> int:
        """批量创建合同节点

        Args:
            contracts: 合同列表

        Returns:
            int: 成功创建/更新的合同数量
        """
        count = 0
        for contract in contracts:
            try:
                self.create_contract_node(contract)
                count += 1
            except KGQueryError:
                continue
        return count

    def create_department_nodes_batch(
        self, departments: List[Department]
    ) -> int:
        """批量创建科室节点

        Args:
            departments: 科室列表

        Returns:
            int: 成功创建/更新的科室数量
        """
        count = 0
        for department in departments:
            try:
                self.create_department_node(department)
                count += 1
            except KGQueryError:
                continue
        return count

    # ==================== 统计与删除操作 ====================

    def get_node_count(self, label: str) -> int:
        """获取指定标签的节点数量

        Args:
            label: 节点标签（如 'Equipment', 'Maintenance'）

        Returns:
            int: 节点数量
        """
        cypher = f"MATCH (n:{label}) RETURN count(n) AS count"
        result = self._execute_cypher(cypher)
        if result:
            return result[0].get("count", 0)
        return 0

    def get_total_node_counts(self) -> Dict[str, int]:
        """获取所有类型节点的总数

        Returns:
            Dict[str, int]: 各类型节点的计数
        """
        labels = ["Equipment", "Maintenance", "Consumable", "Supplier", "Contract", "Department"]
        counts = {}
        for label in labels:
            counts[label] = self.get_node_count(label)
        return counts

    def delete_all_nodes(self) -> int:
        """删除所有节点和关系（用于重置图谱）

        使用 DETACH DELETE 确保先删除关系再删除节点。

        Returns:
            int: 删除的节点总数
        """
        # 先获取节点总数
        cypher_count = """
        MATCH (n)
        RETURN count(n) AS total_count
        """
        result = self._execute_cypher(cypher_count)
        total = result[0].get("total_count", 0) if result else 0

        # 删除所有节点和关系
        cypher_delete = """
        DETACH DELETE MATCH (n)
        """
        self._execute_write(cypher_delete)
        return total

    def delete_nodes_by_label(self, label: str) -> int:
        """删除指定标签的所有节点

        Args:
            label: 节点标签

        Returns:
            int: 删除的节点数量
        """
        cypher = f"""
        MATCH (n:{label})
        DETACH DELETE n
        RETURN count(n) AS deleted_count
        """
        result = self._execute_cypher(cypher)
        if result:
            return result[0].get("deleted_count", 0)
        return 0

    # ==================== 关系创建操作 ====================

    def create_equipment_maintenance_relations(
        self,
        equipment_id: str,
        maintenance_records: List[MaintenanceRecord],
    ) -> int:
        """创建设备与维保记录之间的关系

        Args:
            equipment_id: 设备编号
            maintenance_records: 维保记录列表

        Returns:
            int: 成功创建的关系数量
        """
        count = 0
        for i, record in enumerate(maintenance_records):
            cypher = """
            MATCH (e:Equipment {equipment_id: $equipment_id})
            MATCH (m:Maintenance {record_id: $record_id})
            MERGE (e)-[r:HAS_MAINTENANCE]->(m)
            SET r.sequence = $sequence
            RETURN count(r) AS created
            """
            params = {
                "equipment_id": equipment_id,
                "record_id": record.record_id,
                "sequence": i + 1,
            }
            try:
                result = self._execute_write(cypher, params)
                if result.get("counters", {}).get("relationships_created", 0) > 0 or result:
                    count += 1
            except KGQueryError:
                continue
        return count

    def create_equipment_consumable_relations(
        self,
        equipment_model: str,
        consumables: List[Consumable],
    ) -> int:
        """创建设备型号与耗材之间的关系

        通过设备型号匹配：MATCH (e:Equipment {model: $model}) 然后建立 USES 关系

        Args:
            equipment_model: 设备型号
            consumables: 耗材列表

        Returns:
            int: 成功创建的关系数量
        """
        count = 0
        for consumable in consumables:
            cypher = """
            MATCH (e:Equipment {model: $model})
            MATCH (c:Consumable {consumable_id: $consumable_id})
            MERGE (e)-[r:USES]->(c)
            SET r.usage_frequency = $usage_frequency
            RETURN count(r) AS created
            """
            params = {
                "model": equipment_model,
                "consumable_id": consumable.consumable_id,
                "usage_frequency": None,
            }
            try:
                result = self._execute_write(cypher, params)
                if result.get("counters", {}).get("relationships_created", 0) > 0 or result:
                    count += 1
            except KGQueryError:
                continue
        return count

    def create_supplier_consumable_relations(
        self,
        supplier_id: str,
        consumables: List[Consumable],
    ) -> int:
        """创建供应商与耗材之间的供应关系

        Args:
            supplier_id: 供应商编号
            consumables: 耗材列表

        Returns:
            int: 成功创建的关系数量
        """
        count = 0
        for consumable in consumables:
            cypher = """
            MATCH (s:Supplier {supplier_id: $supplier_id})
            MATCH (c:Consumable {consumable_id: $consumable_id})
            MERGE (s)-[r:SUPPLIES]->(c)
            SET r.supply_price = $supply_price,
                r.min_order = $min_order
            RETURN count(r) AS created
            """
            params = {
                "supplier_id": supplier_id,
                "consumable_id": consumable.consumable_id,
                "supply_price": consumable.unit_price,
                "min_order": None,
            }
            try:
                result = self._execute_write(cypher, params)
                if result.get("counters", {}).get("relationships_created", 0) > 0 or result:
                    count += 1
            except KGQueryError:
                continue
        return count

    def create_equipment_department_relation(
        self,
        equipment_id: str,
        department_id: str,
        relation_type: str = "BELONGS_TO",
        extra_props: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """创建设备与科室之间的关系

        Args:
            equipment_id: 设备编号
            department_id: 科室编号
            relation_type: 关系类型（BELONGS_TO 或 LOCATED_AT）
            extra_props: 额外关系属性

        Returns:
            bool: 创建是否成功
        """
        if relation_type == "LOCATED_AT":
            template = LOCATED_AT_TEMPLATE
        else:
            template = BELONGS_TO_TEMPLATE

        rel_type = template.relation_type.value
        cypher = f"""
        MATCH (e:Equipment {{equipment_id: $equipment_id}})
        MATCH (d:Department {{department_id: $department_id}})
        MERGE (e)-[r:{rel_type}]->(d)
        """
        params: Dict[str, Any] = {
            "equipment_id": equipment_id,
            "department_id": department_id,
        }

        if extra_props:
            set_clauses = [f"r.{k} = ${k}" for k in extra_props.keys()]
            cypher += " SET " + ", ".join(set_clauses)
            params.update(extra_props)

        cypher += " RETURN count(r) AS created"

        try:
            result = self._execute_write(cypher, params)
            return True
        except KGQueryError:
            return False

    def bulk_create_relations(
        self,
        relations: List[RelationInput],
    ) -> int:
        """批量创建关系

        Args:
            relations: 关系输入列表

        Returns:
            int: 成功创建的关系数量
        """
        count = 0
        for rel in relations:
            template = get_relation_template(rel.relation_type)
            if template is None:
                continue

            rel_type = template.relation_type.value
            cypher = f"""
            MATCH (source:{rel.source_label} {{{rel.source_id_field}: $source_id}})
            MATCH (target:{rel.target_label} {{{rel.target_id_field}: $target_id}})
            MERGE (source)-[r:{rel_type}]->(target)
            """

            params: Dict[str, Any] = {
                "source_id": rel.source_id_value,
                "target_id": rel.target_id_value,
            }

            if rel.properties:
                set_clauses = [f"r.{k} = ${k}" for k in rel.properties.keys()]
                cypher += " SET " + ", ".join(set_clauses)
                params.update(rel.properties)

            cypher += " RETURN count(r) AS created"

            try:
                result = self._execute_write(cypher, params)
                count += 1
            except KGQueryError:
                continue

        return count

    def get_relation_count(self, relation_type: Optional[str] = None) -> Union[int, Dict[str, int]]:
        """获取关系数量

        Args:
            relation_type: 关系类型（如 'BELONGS_TO'），若为 None 则返回所有关系计数

        Returns:
            int 或 Dict[str, int]: 关系数量
        """
        if relation_type:
            cypher = f"""
            MATCH ()-[r:{relation_type}]->()
            RETURN count(r) AS count
            """
            result = self._execute_cypher(cypher)
            if result:
                return result[0].get("count", 0)
            return 0
        else:
            cypher = """
            MATCH ()-[r]->()
            RETURN type(r) AS relation_type, count(r) AS count
            """
            result = self._execute_cypher(cypher)
            counts: Dict[str, int] = {}
            for record in result:
                counts[record.get("relation_type", "")] = record.get("count", 0)
            return counts


# 全局图谱操作实例
_operations: Optional[GraphOperations] = None


def get_operations(connection: Optional[Neo4jConnection] = None) -> GraphOperations:
    """获取全局图谱操作实例

    Args:
        connection: Neo4j 连接实例

    Returns:
        GraphOperations: 图谱操作实例
    """
    global _operations
    if _operations is None:
        _operations = GraphOperations(connection)
    return _operations
