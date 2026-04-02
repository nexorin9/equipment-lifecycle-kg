"""知识图谱预定义查询模块 - 常用的 Cypher 查询函数"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from src.kg.connection import Neo4jConnection, get_connection
from src.models.equipment import Equipment
from src.models.consumable import Consumable
from src.models.supplier import Supplier


class KnowledgeGraphQueries:
    """知识图谱预定义查询类

    提供常用的 Cypher 查询函数，支持：
    - 按科室查询设备
    - 维保到期预警查询
    - 耗材追溯查询
    - 供应商查询
    - 多跳遍历查询
    - 科室设备数量聚合查询
    """

    def __init__(self, connection: Optional[Neo4jConnection] = None):
        """初始化查询类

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

    # ==================== 设备查询 ====================

    def query_equipment_by_department(self, dept_name: str) -> List[Equipment]:
        """按科室名称查询设备

        通过设备节点与科室节点的 BELONGS_TO 或 LOCATED_AT 关系查询属于指定科室的设备。

        Args:
            dept_name: 科室名称（支持模糊匹配）

        Returns:
            List[Equipment]: 设备列表
        """
        cypher = """
        MATCH (e:Equipment)-[:BELONGS_TO|LOCATED_AT]->(d:Department)
        WHERE d.name CONTAINS $dept_name OR $dept_name = ""
        RETURN e.equipment_id AS equipment_id,
               e.name AS name,
               e.model AS model,
               e.purchase_date AS purchase_date,
               e.warranty_expiry AS warranty_expiry,
               e.responsible_person AS responsible_person,
               e.department AS department,
               e.purchase_amount AS purchase_amount,
               d.name AS department_name
        ORDER BY e.name
        """
        params = {"dept_name": dept_name}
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

    def query_all_equipment(self, limit: int = 100) -> List[Equipment]:
        """查询所有设备（带分页）

        Args:
            limit: 返回数量限制

        Returns:
            List[Equipment]: 设备列表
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
        ORDER BY e.name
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

    def query_equipment_by_id(self, equipment_id: str) -> Optional[Equipment]:
        """根据设备编号精确查询设备

        Args:
            equipment_id: 设备编号

        Returns:
            Optional[Equipment]: 设备对象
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
        r = result[0]
        return Equipment(
            equipment_id=r["equipment_id"],
            name=r["name"],
            model=r["model"],
            purchase_date=r["purchase_date"],
            warranty_expiry=r["warranty_expiry"],
            responsible_person=r["responsible_person"],
            department=r["department"],
            purchase_amount=float(r["purchase_amount"]),
        )

    # ==================== 维保到期预警查询 ====================

    def query_maintenance_due_within_days(self, days: int) -> List[Dict[str, Any]]:
        """查询指定天数内维保到期的设备

        Args:
            days: 天数阈值（如 90 表示查询 90 天内维保到期的设备）

        Returns:
            List[Dict]: 包含设备信息和维保到期信息的列表
        """
        today = datetime.now()
        target_date = (today + timedelta(days=days)).strftime("%Y-%m-%d")

        cypher = """
        MATCH (e:Equipment)
        WHERE e.warranty_expiry <= $target_date
        RETURN e.equipment_id AS equipment_id,
               e.name AS equipment_name,
               e.model AS model,
               e.warranty_expiry AS warranty_expiry,
               e.responsible_person AS responsible_person,
               e.department AS department
        ORDER BY e.warranty_expiry ASC
        """
        params = {"target_date": target_date}
        result = self._execute_cypher(cypher, params)

        # 计算剩余天数
        enriched_result = []
        for r in result:
            expiry_date = datetime.strptime(r["warranty_expiry"], "%Y-%m-%d")
            days_remaining = (expiry_date - today).days
            r["days_remaining"] = days_remaining
            r["is_overdue"] = days_remaining < 0
            enriched_result.append(r)

        return enriched_result

    def query_overdue_maintenance(self) -> List[Dict[str, Any]]:
        """查询已过保的设备

        Returns:
            List[Dict]: 已过保的设备列表
        """
        today = datetime.now().strftime("%Y-%m-%d")

        cypher = """
        MATCH (e:Equipment)
        WHERE e.warranty_expiry < $today
        RETURN e.equipment_id AS equipment_id,
               e.name AS equipment_name,
               e.model AS model,
               e.warranty_expiry AS warranty_expiry,
               e.responsible_person AS responsible_person,
               e.department AS department
        ORDER BY e.warranty_expiry ASC
        """
        params = {"today": today}
        result = self._execute_cypher(cypher, params)

        # 计算过期天数
        enriched_result = []
        for r in result:
            expiry_date = datetime.strptime(r["warranty_expiry"], "%Y-%m-%d")
            days_overdue = (datetime.now() - expiry_date).days
            r["days_overdue"] = days_overdue
            enriched_result.append(r)

        return enriched_result

    def query_maintenance_due_with_details(
        self, days: int
    ) -> List[Dict[str, Any]]:
        """查询维保到期设备（包含最近一次维保记录详情）

        Args:
            days: 天数阈值

        Returns:
            List[Dict]: 包含设备信息和最近维保记录的列表
        """
        today = datetime.now()
        target_date = (today + timedelta(days=days)).strftime("%Y-%m-%d")

        cypher = """
        MATCH (e:Equipment)
        WHERE e.warranty_expiry <= $target_date
        OPTIONAL MATCH (e)-[:HAS_MAINTENANCE]->(m:Maintenance)
        WITH e, m
        ORDER BY e.equipment_id, m.maintenance_date DESC
        WITH e, collect(m)[0] AS latest_maintenance
        RETURN e.equipment_id AS equipment_id,
               e.name AS equipment_name,
               e.model AS model,
               e.warranty_expiry AS warranty_expiry,
               e.responsible_person AS responsible_person,
               e.department AS department,
               latest_maintenance.maintenance_date AS last_maintenance_date,
               latest_maintenance.maintenance_type AS last_maintenance_type,
               latest_maintenance.vendor AS last_vendor,
               latest_maintenance.cost AS last_cost
        ORDER BY e.warranty_expiry ASC
        """
        params = {"target_date": target_date}
        result = self._execute_cypher(cypher, params)

        # 计算剩余天数
        enriched_result = []
        for r in result:
            expiry_date = datetime.strptime(r["warranty_expiry"], "%Y-%m-%d")
            days_remaining = (expiry_date - today).days
            r["days_remaining"] = days_remaining
            r["is_overdue"] = days_remaining < 0
            enriched_result.append(r)

        return enriched_result

    # ==================== 耗材追溯查询 ====================

    def query_consumables_by_equipment_model(
        self, model: str
    ) -> List[Consumable]:
        """按设备型号查询使用的耗材

        通过 USES 关系查询指定设备型号关联的耗材。

        Args:
            model: 设备型号（支持模糊匹配）

        Returns:
            List[Consumable]: 耗材列表
        """
        cypher = """
        MATCH (e:Equipment)-[:USES]->(c:Consumable)
        WHERE e.model = $model OR $model = ""
        RETURN c.consumable_id AS consumable_id,
               c.name AS name,
               c.equipment_model AS equipment_model,
               c.unit AS unit,
               c.unit_price AS unit_price,
               c.supplier_id AS supplier_id,
               c.safety_stock AS safety_stock
        ORDER BY c.name
        """
        params = {"model": model}
        result = self._execute_cypher(cypher, params)
        return [
            Consumable(
                consumable_id=r["consumable_id"],
                name=r["name"],
                equipment_model=r["equipment_model"],
                unit=r["unit"],
                unit_price=float(r["unit_price"]),
                supplier_id=r["supplier_id"],
                safety_stock=int(r["safety_stock"]),
            )
            for r in result
        ]

    def query_consumables_by_equipment_id(
        self, equipment_id: str
    ) -> List[Consumable]:
        """根据设备编号查询该设备使用的耗材

        Args:
            equipment_id: 设备编号

        Returns:
            List[Consumable]: 耗材列表
        """
        cypher = """
        MATCH (e:Equipment {equipment_id: $equipment_id})-[:USES]->(c:Consumable)
        RETURN c.consumable_id AS consumable_id,
               c.name AS name,
               c.equipment_model AS equipment_model,
               c.unit AS unit,
               c.unit_price AS unit_price,
               c.supplier_id AS supplier_id,
               c.safety_stock AS safety_stock
        ORDER BY c.name
        """
        params = {"equipment_id": equipment_id}
        result = self._execute_cypher(cypher, params)
        return [
            Consumable(
                consumable_id=r["consumable_id"],
                name=r["name"],
                equipment_model=r["equipment_model"],
                unit=r["unit"],
                unit_price=float(r["unit_price"]),
                supplier_id=r["supplier_id"],
                safety_stock=int(r["safety_stock"]),
            )
            for r in result
        ]

    # ==================== 供应商查询 ====================

    def query_supplier_by_consumable(
        self, consumable_name: str
    ) -> List[Supplier]:
        """根据耗材名称查询供应商

        通过耗材节点与供应商节点的 PROVIDED_BY 关系查询供应商。

        Args:
            consumable_name: 耗材名称（支持模糊匹配）

        Returns:
            List[Supplier]: 供应商列表
        """
        cypher = """
        MATCH (c:Consumable)-[:PROVIDED_BY]->(s:Supplier)
        WHERE c.name CONTAINS $consumable_name OR $consumable_name = ""
        RETURN DISTINCT s.supplier_id AS supplier_id,
               s.name AS name
        ORDER BY s.name
        """
        params = {"consumable_name": consumable_name}
        result = self._execute_cypher(cypher, params)
        return [
            Supplier(
                supplier_id=r["supplier_id"],
                name=r["name"],
            )
            for r in result
        ]

    def query_suppliers_by_equipment_model(
        self, model: str
    ) -> List[Supplier]:
        """根据设备型号查询相关供应商（通过耗材供应关系）

        Args:
            model: 设备型号

        Returns:
            List[Supplier]: 供应商列表
        """
        cypher = """
        MATCH (e:Equipment {model: $model})-[:USES]->(c:Consumable)-[:PROVIDED_BY]->(s:Supplier)
        RETURN DISTINCT s.supplier_id AS supplier_id,
               s.name AS name
        ORDER BY s.name
        """
        params = {"model": model}
        result = self._execute_cypher(cypher, params)
        return [
            Supplier(
                supplier_id=r["supplier_id"],
                name=r["name"],
            )
            for r in result
        ]

    # ==================== 多跳遍历查询 ====================

    def query_equipment_multi_hop(
        self, equipment_id: str, depth: int = 2
    ) -> List[Dict[str, Any]]:
        """多跳遍历查询设备的关联信息

        从指定设备出发，按深度遍历所有关联节点。

        Args:
            equipment_id: 设备编号
            depth: 遍历深度（默认 2）

        Returns:
            List[Dict]: 包含路径信息的列表
        """
        cypher = f"""
        MATCH path = (e:Equipment {{equipment_id: $equipment_id}})-[r*1..{depth}]->(related)
        RETURN path,
               length(path) AS hops,
               last(nodes(path)).equipment_id AS related_id,
               last(nodes(path)).name AS related_name,
               type(last(relationships(path))) AS relation_type
        ORDER BY hops ASC
        """
        params = {"equipment_id": equipment_id, "depth": depth}
        result = self._execute_cypher(cypher, params)

        formatted_result = []
        for r in result:
            path = r["path"]
            nodes_list = list(path.nodes)
            relationships_list = list(path.relationships)

            # 构建路径描述
            path_description = []
            for i, node in enumerate(nodes_list):
                label = list(node.labels)[0] if node.labels else "Unknown"
                name = node.get("name", node.get("equipment_id", ""))
                path_description.append(f"{label}:{name}")
                if i < len(relationships_list):
                    rel_type = relationships_list[i].type
                    path_description.append(f"-[{rel_type}]->")

            formatted_result.append({
                "equipment_id": equipment_id,
                "related_id": r["related_id"],
                "related_name": r["related_name"],
                "relation_type": r["relation_type"],
                "hops": r["hops"],
                "path": "".join(path_description),
            })

        return formatted_result

    def query_equipment_maintenance_history(
        self, equipment_id: str
    ) -> List[Dict[str, Any]]:
        """查询设备的完整维保历史

        Args:
            equipment_id: 设备编号

        Returns:
            List[Dict]: 维保记录列表
        """
        cypher = """
        MATCH (e:Equipment {equipment_id: $equipment_id})-[:HAS_MAINTENANCE]->(m:Maintenance)
        RETURN m.record_id AS record_id,
               m.maintenance_type AS maintenance_type,
               m.maintenance_date AS maintenance_date,
               m.vendor AS vendor,
               m.cost AS cost,
               m.notes AS notes
        ORDER BY m.maintenance_date DESC
        """
        params = {"equipment_id": equipment_id}
        result = self._execute_cypher(cypher, params)
        return result

    # ==================== 聚合查询 ====================

    def query_department_equipment_count(self) -> List[Dict[str, Any]]:
        """查询每个科室的设备数量

        Returns:
            List[Dict]: 每科室设备数量列表
        """
        cypher = """
        MATCH (e:Equipment)-[:BELONGS_TO|LOCATED_AT]->(d:Department)
        RETURN d.department_id AS department_id,
               d.name AS department_name,
               count(e) AS equipment_count
        ORDER BY equipment_count DESC
        """
        result = self._execute_cypher(cypher)
        return result

    def query_department_summary(self) -> List[Dict[str, Any]]:
        """查询科室汇总信息（含设备数量、总价值、维保状态）

        Returns:
            List[Dict]: 科室汇总信息
        """
        cypher = """
        MATCH (e:Equipment)-[:BELONGS_TO|LOCATED_AT]->(d:Department)
        WITH d, count(e) AS equipment_count, sum(e.purchase_amount) AS total_value
        OPTIONAL MATCH (e2:Equipment)-[:BELONGS_TO|LOCATED_AT]->(d)
        WHERE e2.warranty_expiry < date()
        WITH d, equipment_count, total_value, count(e2) AS overdue_count
        RETURN d.department_id AS department_id,
               d.name AS department_name,
               equipment_count,
               total_value,
               overdue_count,
               equipment_count - overdue_count AS active_count
        ORDER BY equipment_count DESC
        """
        result = self._execute_cypher(cypher)
        return result

    def query_maintenance_statistics(self) -> Dict[str, Any]:
        """查询维保统计信息

        Returns:
            Dict: 包含维保统计信息的字典
        """
        today = datetime.now().strftime("%Y-%m-%d")

        cypher_total = """
        MATCH (e:Equipment)
        RETURN count(e) AS total_equipment
        """
        cypher_overdue = """
        MATCH (e:Equipment)
        WHERE e.warranty_expiry < $today
        RETURN count(e) AS overdue_count
        """
        cypher_due_30 = """
        MATCH (e:Equipment)
        WHERE e.warranty_expiry >= $today AND e.warranty_expiry <= $date_30
        RETURN count(e) AS due_30_count
        """
        cypher_due_90 = """
        MATCH (e:Equipment)
        WHERE e.warranty_expiry >= $today AND e.warranty_expiry <= $date_90
        RETURN count(e) AS due_90_count
        """

        date_30 = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        date_90 = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")

        total_result = self._execute_cypher(cypher_total)
        overdue_result = self._execute_cypher(cypher_overdue, {"today": today})
        due_30_result = self._execute_cypher(
            cypher_due_30, {"today": today, "date_30": date_30}
        )
        due_90_result = self._execute_cypher(
            cypher_due_90, {"today": today, "date_90": date_90}
        )

        return {
            "total_equipment": total_result[0]["total_equipment"] if total_result else 0,
            "overdue_count": overdue_result[0]["overdue_count"] if overdue_result else 0,
            "due_within_30_days": due_30_result[0]["due_30_count"] if due_30_result else 0,
            "due_within_90_days": due_90_result[0]["due_90_count"] if due_90_result else 0,
        }

    def query_consumable_supply_chain(
        self, consumable_name: str
    ) -> List[Dict[str, Any]]:
        """查询耗材的完整供应链（供应商 -> 耗材 -> 设备型号）

        Args:
            consumable_name: 耗材名称

        Returns:
            List[Dict]: 供应链信息列表
        """
        cypher = """
        MATCH (s:Supplier)-[:SUPPLIES]->(c:Consumable)
        WHERE c.name CONTAINS $consumable_name OR $consumable_name = ""
        MATCH (e:Equipment)-[:USES]->(c)
        RETURN c.consumable_id AS consumable_id,
               c.name AS consumable_name,
               c.equipment_model AS equipment_model,
               c.unit AS unit,
               c.unit_price AS unit_price,
               s.supplier_id AS supplier_id,
               s.name AS supplier_name,
               collect(DISTINCT e.model) AS related_equipment_models
        ORDER BY c.name, s.name
        """
        params = {"consumable_name": consumable_name}
        result = self._execute_cypher(cypher, params)
        return result


# 全局查询实例
_queries: Optional[KnowledgeGraphQueries] = None


def get_queries(connection: Optional[Neo4jConnection] = None) -> KnowledgeGraphQueries:
    """获取全局图谱查询实例

    Args:
        connection: Neo4j 连接实例

    Returns:
        KnowledgeGraphQueries: 图谱查询实例
    """
    global _queries
    if _queries is None:
        _queries = KnowledgeGraphQueries(connection)
    return _queries
