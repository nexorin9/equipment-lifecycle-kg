"""知识图谱可视化器 - 基于 pyvis 的图谱可视化组件"""

from typing import Any, Dict, Optional, Set

from pyvis.network import Network

from src.kg.connection import Neo4jConnection, get_connection
from src.kg.queries import KnowledgeGraphQueries, get_queries
from src.visualization.styles import GraphStyles


class GraphVisualizer:
    """知识图谱可视化器

    基于 pyvis 生成交互式知识图谱可视化。
    支持生成子图、科室设备图、全局图谱等。
    """

    def __init__(
        self,
        connection: Optional[Neo4jConnection] = None,
        queries: Optional[KnowledgeGraphQueries] = None,
        height: str = "600px",
        width: str = "100%",
        bgcolor: str = "#ffffff",
        font_color: str = "#333333",
    ):
        """初始化可视化器

        Args:
            connection: Neo4j 连接实例
            queries: 图谱查询实例
            height: 画布高度
            width: 画布宽度
            bgcolor: 背景颜色
            font_color: 字体颜色
        """
        self._connection = connection or get_connection()
        self._queries = queries or get_queries(self._connection)
        self._height = height
        self._width = width
        self._bgcolor = bgcolor
        self._font_color = font_color
        self._node_ids: Set[str] = set()  # 用于去重

    def _create_network(self) -> Network:
        """创建新的 pyvis 网络

        Returns:
            Network: 配置好的 pyvis 网络实例
        """
        net = Network(
            height=self._height,
            width=self._width,
            bgcolor=self._bgcolor,
            font_color=self._font_color,
            directed=True,
            notebook=False,
            select_menu=True,
            filter_menu=True,
        )
        return net

    def _add_node(
        self,
        net: Network,
        node_id: str,
        label: str,
        node_type: str,
        properties: Optional[Dict[str, Any]] = None,
        title: Optional[str] = None,
    ) -> None:
        """向网络添加节点（去重）

        Args:
            net: pyvis 网络实例
            node_id: 节点唯一标识
            label: 节点显示标签
            node_type: 节点类型（用于样式）
            properties: 节点属性
            title: 鼠标悬停提示
        """
        if node_id in self._node_ids:
            return

        self._node_ids.add(node_id)
        style_dict = GraphStyles.get_node_style_dict(node_type)

        # 构建悬停提示
        if title is None and properties:
            title = self._format_tooltip(node_type, properties)

        net.add_node(
            node_id,
            label=label,
            title=title,
            **style_dict,
        )

    def _add_edge(
        self,
        net: Network,
        source_id: str,
        target_id: str,
        relation_type: str,
        label: Optional[str] = None,
        properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        """向网络添加边

        Args:
            net: pyvis 网络实例
            source_id: 源节点ID
            target_id: 目标节点ID
            relation_type: 关系类型
            label: 边标签
            properties: 边属性
        """
        # 确保节点已添加
        if source_id not in self._node_ids:
            self._add_node(net, source_id, source_id, "Unknown")
        if target_id not in self._node_ids:
            self._add_node(net, target_id, target_id, "Unknown")

        style_dict = GraphStyles.get_edge_style_dict(relation_type)

        # 简化标签
        display_label = label if label else relation_type

        net.add_edge(
            source_id,
            target_id,
            label=display_label,
            title=self._format_relation_tooltip(relation_type, properties) if properties else None,
            **style_dict,
        )

    def _format_tooltip(self, node_type: str, properties: Dict[str, Any]) -> str:
        """格式化节点悬停提示

        Args:
            node_type: 节点类型
            properties: 节点属性

        Returns:
            str: HTML 格式的提示文本
        """
        lines = [f"<b>{node_type}</b>"]
        for key, value in properties.items():
            if value is not None and key not in ("equipment_id", "name", "label"):
                lines.append(f"{key}: {value}")
        return "<br>".join(lines)

    def _format_relation_tooltip(
        self, relation_type: str, properties: Dict[str, Any]
    ) -> str:
        """格式化关系悬停提示

        Args:
            relation_type: 关系类型
            properties: 关系属性

        Returns:
            str: HTML 格式的提示文本
        """
        lines = [f"<b>{relation_type}</b>"]
        for key, value in properties.items():
            if value is not None:
                lines.append(f"{key}: {value}")
        return "<br>".join(lines)

    def _clear_node_ids(self) -> None:
        """清空已添加节点ID集合"""
        self._node_ids.clear()

    def visualize_subgraph(
        self,
        equipment_id: str,
        depth: int = 2,
    ) -> Network:
        """生成设备子图可视化

        从指定设备出发，按深度遍历生成子图。

        Args:
            equipment_id: 设备编号
            depth: 遍历深度（默认 2）

        Returns:
            Network: pyvis 网络实例
        """
        self._clear_node_ids()
        net = self._create_network()

        # 查询多跳关系
        results = self._queries.query_equipment_multi_hop(equipment_id, depth)

        for result in results:
            related_id = result.get("related_id")
            related_name = result.get("related_name", "")
            relation_type = result.get("relation_type", "")
            hops = result.get("hops", 1)

            # 获取相关节点的详细信息
            self._add_related_node_with_details(net, related_id, related_name, relation_type)

            # 添加边
            if related_id:
                self._add_edge(
                    net,
                    equipment_id,
                    related_id,
                    relation_type,
                )

        # 确保起始设备节点存在
        equipment = self._queries.query_equipment_by_id(equipment_id)
        if equipment:
            eq_props = {
                "name": equipment.name,
                "model": equipment.model,
                "department": equipment.department,
            }
            self._add_node(
                net,
                equipment_id,
                equipment.name or equipment_id,
                "Equipment",
                properties=eq_props,
            )

        return net

    def _add_related_node_with_details(
        self,
        net: Network,
        node_id: Optional[str],
        node_name: str,
        relation_type: str,
    ) -> None:
        """根据关系类型添加关联节点

        Args:
            net: pyvis 网络实例
            node_id: 节点ID
            node_name: 节点名称
            relation_type: 关系类型
        """
        if node_id is None:
            return

        # 根据关系类型推断节点类型并获取详细信息
        if relation_type == "HAS_MAINTENANCE":
            # 查询维保记录详情
            cypher = """
            MATCH (m:Maintenance {record_id: $node_id})
            RETURN m.record_id AS record_id, m.maintenance_type AS maintenance_type,
                   m.maintenance_date AS maintenance_date, m.vendor AS vendor, m.cost AS cost
            """
            result = self._connection.execute_query(cypher, {"node_id": node_id})
            if result:
                props = result[0]
                self._add_node(
                    net, node_id, f"维保:{props.get('maintenance_type', '')}",
                    "Maintenance", props
                )
        elif relation_type == "USES":
            # 查询耗材详情
            cypher = """
            MATCH (c:Consumable {consumable_id: $node_id})
            RETURN c.consumable_id AS consumable_id, c.name AS name,
                   c.equipment_model AS equipment_model, c.unit AS unit
            """
            result = self._connection.execute_query(cypher, {"node_id": node_id})
            if result:
                props = result[0]
                self._add_node(
                    net, node_id, node_name or props.get("name", node_id),
                    "Consumable", props
                )
        elif relation_type in ("BELONGS_TO", "LOCATED_AT"):
            # 查询科室详情
            cypher = """
            MATCH (d:Department {department_id: $node_id})
            RETURN d.department_id AS department_id, d.name AS name,
                   d.staff_count AS staff_count, d.bed_count AS bed_count
            """
            result = self._connection.execute_query(cypher, {"node_id": node_id})
            if result:
                props = result[0]
                self._add_node(
                    net, node_id, node_name or props.get("name", node_id),
                    "Department", props
                )
        elif relation_type == "PROVIDED_BY":
            # 查询供应商详情
            cypher = """
            MATCH (s:Supplier {supplier_id: $node_id})
            RETURN s.supplier_id AS supplier_id, s.name AS name
            """
            result = self._connection.execute_query(cypher, {"node_id": node_id})
            if result:
                props = result[0]
                self._add_node(
                    net, node_id, node_name or props.get("name", node_id),
                    "Supplier", props
                )
        else:
            # 通用节点
            self._add_node(net, node_id, node_name or node_id, "Unknown")

    def visualize_department_equipment(self, dept_name: str) -> Network:
        """生成科室设备图可视化

        显示指定科室的所有设备及其关联信息。

        Args:
            dept_name: 科室名称（支持模糊匹配）

        Returns:
            Network: pyvis 网络实例
        """
        self._clear_node_ids()
        net = self._create_network()

        # 查询科室信息
        cypher_dept = """
        MATCH (d:Department)
        WHERE d.name CONTAINS $dept_name OR $dept_name = ""
        RETURN d.department_id AS department_id, d.name AS name,
               d.staff_count AS staff_count, d.bed_count AS bed_count
        LIMIT 1
        """
        dept_result = self._connection.execute_query(cypher_dept, {"dept_name": dept_name})

        if not dept_result:
            return net

        dept = dept_result[0]
        dept_id = dept["department_id"]
        dept_name_display = dept["name"]

        # 添加科室节点
        self._add_node(
            net,
            dept_id,
            dept_name_display,
            "Department",
            properties=dept,
        )

        # 查询该科室的设备
        cypher_equipment = """
        MATCH (e:Equipment)-[:BELONGS_TO|LOCATED_AT]->(d:Department {department_id: $dept_id})
        RETURN e.equipment_id AS equipment_id, e.name AS name, e.model AS model,
               e.warranty_expiry AS warranty_expiry, e.responsible_person AS responsible_person
        """
        equip_results = self._connection.execute_query(cypher_equipment, {"dept_id": dept_id})

        for equip in equip_results:
            equip_id = equip["equipment_id"]
            equip_name = equip.get("name", "")

            # 添加设备节点
            self._add_node(
                net,
                equip_id,
                equip_name,
                "Equipment",
                properties=equip,
            )

            # 添加设备到科室的边
            self._add_edge(
                net,
                equip_id,
                dept_id,
                "BELONGS_TO",
            )

            # 查询设备的维保记录
            cypher_maint = """
            MATCH (e:Equipment {equipment_id: $equip_id})-[:HAS_MAINTENANCE]->(m:Maintenance)
            RETURN m.record_id AS record_id, m.maintenance_type AS maintenance_type,
                   m.maintenance_date AS maintenance_date, m.vendor AS vendor
            ORDER BY m.maintenance_date DESC
            LIMIT 5
            """
            maint_results = self._connection.execute_query(
                cypher_maint, {"equip_id": equip_id}
            )

            for maint in maint_results:
                maint_id = maint["record_id"]
                maint_label = f"维保:{maint.get('maintenance_type', '')}"

                self._add_node(
                    net,
                    maint_id,
                    maint_label,
                    "Maintenance",
                    properties=maint,
                )
                self._add_edge(
                    net,
                    equip_id,
                    maint_id,
                    "HAS_MAINTENANCE",
                )

            # 查询设备使用的耗材
            cypher_consumable = """
            MATCH (e:Equipment {equipment_id: $equip_id})-[:USES]->(c:Consumable)
            RETURN c.consumable_id AS consumable_id, c.name AS name, c.unit AS unit
            LIMIT 10
            """
            consumable_results = self._connection.execute_query(
                cypher_consumable, {"equip_id": equip_id}
            )

            for cons in consumable_results:
                cons_id = cons["consumable_id"]
                cons_name = cons.get("name", "")

                self._add_node(
                    net,
                    cons_id,
                    cons_name,
                    "Consumable",
                    properties=cons,
                )
                self._add_edge(
                    net,
                    equip_id,
                    cons_id,
                    "USES",
                )

        return net

    def visualize_full_graph(self, max_nodes: int = 100) -> Network:
        """生成全图谱可视化（采样渲染）

        采样渲染全图以避免节点过多导致性能问题。

        Args:
            max_nodes: 最大节点数（默认 100）

        Returns:
            Network: pyvis 网络实例
        """
        self._clear_node_ids()
        net = self._create_network()

        # 查询所有节点类型，限制数量
        node_queries = {
            "Equipment": """
            MATCH (e:Equipment) RETURN e.equipment_id AS node_id, e.name AS name,
                   'Equipment' AS node_type, e.model AS model, e.department AS department
            LIMIT $limit
            """,
            "Department": """
            MATCH (d:Department) RETURN d.department_id AS node_id, d.name AS name,
                   'Department' AS node_type
            LIMIT $limit
            """,
            "Consumable": """
            MATCH (c:Consumable) RETURN c.consumable_id AS node_id, c.name AS name,
                   'Consumable' AS node_type, c.equipment_model AS equipment_model
            LIMIT $limit
            """,
            "Supplier": """
            MATCH (s:Supplier) RETURN s.supplier_id AS node_id, s.name AS name,
                   'Supplier' AS node_type
            LIMIT $limit
            """,
            "Maintenance": """
            MATCH (m:Maintenance) RETURN m.record_id AS node_id, m.maintenance_type AS name,
                   'Maintenance' AS node_type, m.maintenance_date AS maintenance_date
            LIMIT $limit
            """,
        }

        # 采样添加节点
        nodes_added = 0
        for node_type, cypher in node_queries.items():
            if nodes_added >= max_nodes:
                break

            per_type_limit = max_nodes // 5
            result = self._connection.execute_query(
                cypher, {"limit": per_type_limit}
            )

            for row in result:
                if nodes_added >= max_nodes:
                    break

                node_id = row.get("node_id")
                node_name = row.get("name", "")
                if node_id:
                    self._add_node(
                        net,
                        node_id,
                        node_name,
                        node_type,
                        properties=row,
                    )
                    nodes_added += 1

        # 添加关键关系（采样）
        relation_queries = [
            # 设备-科室关系
            """
            MATCH (e:Equipment)-[r:BELONGS_TO|LOCATED_AT]->(d:Department)
            WHERE e.equipment_id IN $node_ids AND d.department_id IN $node_ids
            RETURN e.equipment_id AS source, d.department_id AS target,
                   type(r) AS relation_type
            LIMIT $limit
            """,
            # 设备-维保关系
            """
            MATCH (e:Equipment)-[r:HAS_MAINTENANCE]->(m:Maintenance)
            WHERE e.equipment_id IN $node_ids AND m.record_id IN $node_ids
            RETURN e.equipment_id AS source, m.record_id AS target,
                   type(r) AS relation_type
            LIMIT $limit
            """,
            # 设备-耗材关系
            """
            MATCH (e:Equipment)-[r:USES]->(c:Consumable)
            WHERE e.equipment_id IN $node_ids AND c.consumable_id IN $node_ids
            RETURN e.equipment_id AS source, c.consumable_id AS target,
                   type(r) AS relation_type
            LIMIT $limit
            """,
            # 耗材-供应商关系
            """
            MATCH (c:Consumable)-[r:PROVIDED_BY]->(s:Supplier)
            WHERE c.consumable_id IN $node_ids AND s.supplier_id IN $node_ids
            RETURN c.consumable_id AS source, s.supplier_id AS target,
                   type(r) AS relation_type
            LIMIT $limit
            """,
        ]

        node_ids_list = list(self._node_ids)
        for cypher in relation_queries:
            result = self._connection.execute_query(
                cypher,
                {"node_ids": node_ids_list, "limit": max_nodes // 2},
            )
            for row in result:
                self._add_edge(
                    net,
                    row["source"],
                    row["target"],
                    row["relation_type"],
                )

        return net

    def visualize_maintenance_alerts(
        self,
        days_threshold: int = 90,
    ) -> Network:
        """生成维保到期告警图

        显示即将到期或已到期的设备及其维保状态。

        Args:
            days_threshold: 告警天数阈值

        Returns:
            Network: pyvis 网络实例
        """
        self._clear_node_ids()
        net = self._create_network()

        # 查询维保即将到期的设备
        due_equipment = self._queries.query_maintenance_due_within_days(days_threshold)

        # 查询已过期设备
        overdue_equipment = self._queries.query_overdue_maintenance()

        # 合并并去重
        all_alerts = {e["equipment_id"]: e for e in due_equipment}
        for e in overdue_equipment:
            all_alerts[e["equipment_id"]] = e

        if not all_alerts:
            return net

        # 添加告警汇总节点
        self._add_node(
            net,
            "alert_center",
            f"维保告警中心\n({len(all_alerts)}台设备)",
            "Department",
            properties={"type": "alert_center"},
        )

        for equip_id, equip in all_alerts.items():
            is_overdue = equip.get("is_overdue", False)
            days_remaining = equip.get("days_remaining", 0)

            # 设备节点
            equip_label = equip.get("equipment_name", equip_id)
            if is_overdue:
                equip_label += "\n[已过期!]"
            elif days_remaining <= 30:
                equip_label += f"\n[剩{days_remaining}天]"

            self._add_node(
                net,
                equip_id,
                equip_label,
                "Equipment",
                properties=equip,
            )

            # 添加到告警中心的边
            edge_style = "OVERDUE" if is_overdue else "DUE_SOON"
            self._add_edge(
                net,
                "alert_center",
                equip_id,
                edge_style,
            )

            # 添加维保记录
            maint_history = self._queries.query_equipment_maintenance_history(equip_id)
            if maint_history:
                latest = maint_history[0]
                maint_id = latest.get("record_id")
                if maint_id:
                    self._add_node(
                        net,
                        maint_id,
                        f"最近维保:\n{latest.get('maintenance_type', '')}",
                        "Maintenance",
                        properties=latest,
                    )
                    self._add_edge(
                        net,
                        equip_id,
                        maint_id,
                        "HAS_MAINTENANCE",
                    )

        return net

    def visualize_supply_chain(self, consumable_name: str = "") -> Network:
        """生成供应链图

        显示供应商 -> 耗材 -> 设备的关系链。

        Args:
            consumable_name: 耗材名称（模糊匹配，空则显示全部）

        Returns:
            Network: pyvis 网络实例
        """
        self._clear_node_ids()
        net = self._create_network()

        supply_chain = self._queries.query_consumable_supply_chain(consumable_name)

        for item in supply_chain:
            supplier_id = item.get("supplier_id")
            supplier_name = item.get("supplier_name", "")
            consumable_id = item.get("consumable_id")
            consumable_name_disp = item.get("consumable_name", "")
            equipment_models = item.get("related_equipment_models", [])

            # 添加供应商节点
            self._add_node(
                net,
                supplier_id,
                supplier_name,
                "Supplier",
                properties={"name": supplier_name},
            )

            # 添加耗材节点
            self._add_node(
                net,
                consumable_id,
                consumable_name_disp,
                "Consumable",
                properties=item,
            )

            # 添加供应商到耗材的边
            self._add_edge(
                net,
                supplier_id,
                consumable_id,
                "SUPPLIES",
            )

            # 添加耗材到设备型号的边
            for model in equipment_models:
                model_node_id = f"model_{model}"
                self._add_node(
                    net,
                    model_node_id,
                    f"型号:{model}",
                    "Equipment",
                    properties={"model": model},
                )
                self._add_edge(
                    net,
                    consumable_id,
                    model_node_id,
                    "USES",
                )

        return net