"""自然语言查询引擎 - 整合意图分类和图谱查询，生成自然语言回答"""

from dataclasses import dataclass
from typing import Any, List, Optional

from src.nlp.intent import IntentClassifier, IntentType, IntentResult
from src.nlp.hybrid_search import HybridSearcher
from src.kg.queries import KnowledgeGraphQueries


@dataclass
class QueryResult:
    """自然语言查询结果

    包含原始查询结果和生成的自然语言回答。
    """

    natural_language_answer: str
    """生成的自然语言回答"""

    raw_results: Any
    """原始查询结果（可能是 Equipment 列表、Dict 列表等）"""

    intent: IntentType
    """检测到的查询意图"""

    confidence: float
    """意图分类置信度"""

    suggestions: Optional[List[str]] = None
    """后续查询建议"""


class NaturalLanguageEngine:
    """自然语言查询引擎

    整合意图分类、语义搜索和知识图谱查询，提供智能的设备生命周期知识问答能力。

    支持的查询类型：
    - 设备查询：按科室查询设备
    - 维保预警：查询维保到期设备
    - 耗材追溯：按型号查耗材及供应商
    - 供应商查询：按耗材查供应商
    - 多跳查询：复杂关联查询
    """

    def __init__(
        self,
        intent_classifier: Optional[IntentClassifier] = None,
        kg_queries: Optional[KnowledgeGraphQueries] = None,
        hybrid_searcher: Optional[HybridSearcher] = None,
    ):
        """初始化自然语言查询引擎

        Args:
            intent_classifier: 意图分类器，若为 None 则创建默认分类器
            kg_queries: 知识图谱查询实例，若为 None 则使用全局实例
            hybrid_searcher: 混合搜索器，用于语义搜索
        """
        self._intent_classifier = intent_classifier or IntentClassifier()
        self._kg_queries = kg_queries
        self._hybrid_searcher = hybrid_searcher

    @property
    def kg_queries(self) -> KnowledgeGraphQueries:
        """获取知识图谱查询实例（懒加载）"""
        if self._kg_queries is None:
            self._kg_queries = KnowledgeGraphQueries()
        return self._kg_queries

    def query(self, query: str) -> QueryResult:
        """处理自然语言查询

        完整的查询处理流程：
        1. 意图分类
        2. 根据意图调用对应的图谱查询
        3. 生成自然语言回答

        Args:
            query: 自然语言查询字符串

        Returns:
            QueryResult: 包含自然语言回答和原始结果
        """
        # Step 1: 意图分类
        intent_result = self._intent_classifier.classify(query)

        # Step 2: 根据意图执行查询
        raw_results: Any = None
        natural_answer: str = ""

        try:
            if intent_result.intent == IntentType.MAINTENANCE_DUE:
                days = intent_result.date_range or 90
                raw_results = self.kg_queries.query_maintenance_due_within_days(days)
                natural_answer = self.generate_plain_text_result(raw_results, intent_result.intent, days=days)

            elif intent_result.intent == IntentType.EQUIPMENT_BY_DEPT:
                dept = intent_result.extracted_entities.get("department", "")
                raw_results = self.kg_queries.query_equipment_by_department(dept)
                natural_answer = self.generate_plain_text_result(raw_results, intent_result.intent, department=dept)

            elif intent_result.intent == IntentType.CONSUMABLE_BY_MODEL:
                model = intent_result.extracted_entities.get("model", "")
                consumable_name = intent_result.extracted_entities.get("consumable", "")
                if consumable_name:
                    # 按耗材名查询
                    raw_results = self.kg_queries.query_consumables_by_equipment_model(consumable_name)
                    natural_answer = self.generate_plain_text_result(raw_results, intent_result.intent, consumable=consumable_name)
                elif model:
                    # 按型号查询耗材
                    raw_results = self.kg_queries.query_consumables_by_equipment_model(model)
                    natural_answer = self.generate_plain_text_result(raw_results, intent_result.intent, model=model)
                else:
                    raw_results = []
                    natural_answer = self.handle_unknown_intent(query)

            elif intent_result.intent == IntentType.SUPPLIER_BY_CONSUMABLE:
                consumable = intent_result.extracted_entities.get("consumable", "")
                if consumable:
                    raw_results = self.kg_queries.query_supplier_by_consumable(consumable)
                    natural_answer = self.generate_plain_text_result(raw_results, intent_result.intent, consumable=consumable)
                else:
                    raw_results = []
                    natural_answer = self.handle_unknown_intent(query)

            elif intent_result.intent == IntentType.MULTI_HOP:
                # 多跳查询需要更多信息，这里返回提示
                raw_results = []
                natural_answer = "多跳查询需要指定具体设备编号才能追溯完整关系链路。请告诉我您想查询的设备编号。"

            elif intent_result.intent == IntentType.STATISTICS:
                raw_results = self.kg_queries.query_maintenance_statistics()
                natural_answer = self.generate_plain_text_result(raw_results, intent_result.intent)

            else:
                natural_answer = self.handle_unknown_intent(query)

        except Exception as e:
            # 查询异常处理
            natural_answer = f"查询过程中遇到问题：{str(e)}。请检查数据库连接或稍后重试。"
            raw_results = None

        # Step 3: 生成后续建议
        suggestions = self._generate_suggestions(intent_result)

        return QueryResult(
            natural_language_answer=natural_answer,
            raw_results=raw_results,
            intent=intent_result.intent,
            confidence=intent_result.confidence,
            suggestions=suggestions,
        )

    def generate_plain_text_result(
        self,
        result: Any,
        intent: IntentType,
        **kwargs
    ) -> str:
        """根据查询结果和意图生成可读的自然语言回答

        Args:
            result: 原始查询结果
            intent: 查询意图类型
            **kwargs: 额外参数（如 days, department, model 等）

        Returns:
            str: 自然语言格式的回答
        """
        if intent == IntentType.MAINTENANCE_DUE:
            days = kwargs.get("days", 90)
            return self.handle_maintenance_due_query(days, result)
        elif intent == IntentType.CONSUMABLE_BY_MODEL:
            model = kwargs.get("model", "")
            consumable = kwargs.get("consumable", "")
            if consumable:
                return self.handle_consumable_query(result, consumable_name=consumable)
            return self.handle_consumable_query(result, model=model)
        elif intent == IntentType.SUPPLIER_BY_CONSUMABLE:
            consumable = kwargs.get("consumable", "")
            return self.handle_supplier_query(result, consumable_name=consumable)
        elif intent == IntentType.STATISTICS:
            return self.handle_statistics_query(result)
        else:
            return self.handle_unknown_intent(str(result) if result else "")

    def handle_maintenance_due_query(self, days: int, result: Any = None) -> str:
        """处理维保到期查询的回答生成

        Args:
            days: 天数阈值
            result: 维保到期查询结果

        Returns:
            str: 自然语言格式的维保到期回答
        """
        if result is None:
            try:
                result = self.kg_queries.query_maintenance_due_within_days(days)
            except Exception:
                result = []

        if not result:
            return f"查询 {days} 天内维保到期的设备：目前没有设备在 {days} 天内维保到期，设备状态良好。"

        # 按状态分组
        overdue = [r for r in result if r.get("is_overdue", False)]
        due_soon = [r for r in result if not r.get("is_overdue", False)]

        parts = [f"查询 {days} 天内维保到期的设备，共找到 {len(result)} 台：\n"]

        if overdue:
            parts.append(f"\n【已过期】（{len(overdue)} 台）：")
            for r in overdue[:5]:
                days_over = abs(r.get("days_remaining", 0))
                parts.append(
                    f"  • {r.get('equipment_name', r.get('name', '未知'))}（编号：{r.get('equipment_id', '未知')}）- "
                    f"已过期 {days_over} 天，型号：{r.get('model', '未知')}，科室：{r.get('department', '未知')}"
                )
            if len(overdue) > 5:
                parts.append(f"  ... 还有 {len(overdue) - 5} 台已过期设备")

        if due_soon:
            parts.append(f"\n【即将到期】（{len(due_soon)} 台）：")
            for r in due_soon[:5]:
                days_left = r.get("days_remaining", 0)
                parts.append(
                    f"  • {r.get('equipment_name', r.get('name', '未知'))}（编号：{r.get('equipment_id', '未知')}）- "
                    f"剩余 {days_left} 天到期，型号：{r.get('model', '未知')}，科室：{r.get('department', '未知')}"
                )
            if len(due_soon) > 5:
                parts.append(f"  ... 还有 {len(due_soon) - 5} 台即将到期设备")

        if len(result) > 10:
            parts.append(f"\n提示：更多设备请使用 'kgctl alert --days {days}' 查看完整列表")

        return "\n".join(parts)

    def handle_consumable_query(
        self,
        result: Any,
        model: str = "",
        consumable_name: str = ""
    ) -> str:
        """处理耗材追溯查询的回答生成

        Args:
            result: 耗材查询结果
            model: 设备型号
            consumable_name: 耗材名称

        Returns:
            str: 自然语言格式的耗材追溯回答
        """
        if result is None:
            result = []

        context = ""
        if model:
            context = f"型号 {model}"
        elif consumable_name:
            context = f"耗材 {consumable_name}"

        if not result:
            if context:
                return f"查询 {context} 使用的耗材：暂无相关耗材记录。"
            return "未找到匹配的耗材记录。"

        parts = [f"查询 {context} 使用的耗材，共找到 {len(result)} 种：\n"]

        for c in result[:10]:
            consumable_id = getattr(c, "consumable_id", "") if hasattr(c, "consumable_id") else c.get("consumable_id", "未知")
            name = getattr(c, "name", "") if hasattr(c, "name") else c.get("name", "未知")
            eq_model = getattr(c, "equipment_model", "") if hasattr(c, "equipment_model") else c.get("equipment_model", "未知")
            unit = getattr(c, "unit", "") if hasattr(c, "unit") else c.get("unit", "个")
            price = getattr(c, "unit_price", 0) if hasattr(c, "unit_price") else c.get("unit_price", 0)
            supplier_id = getattr(c, "supplier_id", "") if hasattr(c, "supplier_id") else c.get("supplier_id", "未知")

            parts.append(
                f"  • {name}（编号：{consumable_id}）- "
                f"适用型号：{eq_model}，单位：{unit}，单价：¥{price:.2f}，供应商：{supplier_id}"
            )

        if len(result) > 10:
            parts.append(f"  ... 还有 {len(result) - 10} 种耗材")

        return "\n".join(parts)

    def handle_supplier_query(
        self,
        result: Any,
        consumable_name: str = ""
    ) -> str:
        """处理供应商查询的回答生成

        Args:
            result: 供应商查询结果
            consumable_name: 耗材名称

        Returns:
            str: 自然语言格式的供应商回答
        """
        if result is None:
            result = []

        context = f"耗材 {consumable_name}" if consumable_name else ""

        if not result:
            if context:
                return f"查询 {context} 的供应商：暂无相关供应商记录。"
            return "未找到匹配的供应商记录。"

        parts = [f"查询 {context} 的供应商，共找到 {len(result)} 家：\n"]

        for s in result[:10]:
            supplier_id = getattr(s, "supplier_id", "") if hasattr(s, "supplier_id") else s.get("supplier_id", "未知")
            name = getattr(s, "name", "") if hasattr(s, "name") else s.get("name", "未知")

            parts.append(f"  • {name}（编号：{supplier_id}）")

        if len(result) > 10:
            parts.append(f"  ... 还有 {len(result) - 10} 家供应商")

        return "\n".join(parts)

    def handle_statistics_query(self, result: Any) -> str:
        """处理统计查询的回答生成

        Args:
            result: 统计查询结果

        Returns:
            str: 自然语言格式的统计回答
        """
        if result is None:
            return "暂无统计数据。"

        total = result.get("total_equipment", 0)
        overdue = result.get("overdue_count", 0)
        due_30 = result.get("due_within_30_days", 0)
        due_90 = result.get("due_within_90_days", 0)

        parts = [
            "【设备维保统计概览】",
            f"  • 设备总数：{total} 台",
            f"  • 已过期：{overdue} 台",
            f"  • 30 天内到期：{due_30} 台",
            f"  • 90 天内到期：{due_90} 台",
        ]

        if overdue > 0:
            parts.append(f"\n⚠️ 提醒：目前有 {overdue} 台设备已过维保期，建议尽快安排维保！")

        if due_30 > 0:
            parts.append(f"📅 提示：{due_30} 台设备将在 30 天内维保到期，请提前准备。")

        return "\n".join(parts)

    def handle_unknown_intent(self, query: str) -> str:
        """处理无法解析的查询

        当意图分类置信度过低或无法理解查询时，返回友好的提示信息。

        Args:
            query: 用户的原始查询

        Returns:
            str: 友好的提示信息，引导用户使用正确的查询方式
        """
        suggestions = [
            "我目前支持以下类型的查询：",
            "  • 维保查询：'哪些设备90天内维保到期'、'查看维保预警'",
            "  • 科室设备：'放射科有哪些设备'、'查询ICU的设备'",
            "  • 耗材追溯：'CT机使用哪些耗材'、'某型号用什么配件'",
            "  • 供应商查询：'注射器供应商是谁'、'哪家供应商提供...'",
            "  • 统计概览：'查看设备统计'、'维保情况汇总'",
            "",
            f"您刚才的查询是：'{query}'",
            "请尝试使用上述格式重新提问，或者告诉我您想查询的具体设备或科室。",
        ]
        return "\n".join(suggestions)

    def _generate_suggestions(self, intent_result: IntentResult) -> List[str]:
        """根据意图生成后续查询建议

        Args:
            intent_result: 意图分类结果

        Returns:
            List[str]: 后续查询建议列表
        """
        suggestions = []

        if intent_result.intent == IntentType.MAINTENANCE_DUE:
            days = intent_result.date_range or 90
            suggestions.append(f"查看 {days} 天内维保到期设备的详细维保记录")
            suggestions.append("哪些设备已过期需要维修")
            suggestions.append("按科室统计维保状态")

        elif intent_result.intent == IntentType.EQUIPMENT_BY_DEPT:
            dept = intent_result.extracted_entities.get("department", "")
            suggestions.append(f"查看 {dept} 设备的维保历史")
            suggestions.append(f"{dept} 的耗材使用情况")
            suggestions.append("该科室设备的供应商信息")

        elif intent_result.intent == IntentType.CONSUMABLE_BY_MODEL:
            model = intent_result.extracted_entities.get("model", "")
            consumable = intent_result.extracted_entities.get("consumable", "")
            target = model or consumable
            if target:
                suggestions.append(f"{target} 的供应商是谁")
                suggestions.append(f"{target} 的库存情况")
            suggestions.append("查看其他型号的耗材")

        elif intent_result.intent == IntentType.SUPPLIER_BY_CONSUMABLE:
            consumable = intent_result.extracted_entities.get("consumable", "")
            if consumable:
                suggestions.append(f"{consumable} 适用于哪些设备型号")
            suggestions.append("查看供应商的完整产品列表")
            suggestions.append("供应商合同到期情况")

        elif intent_result.intent == IntentType.MULTI_HOP:
            suggestions.append("请提供具体设备编号以查询完整关系")
            suggestions.append("查询某型号设备的完整供应链")

        elif intent_result.intent == IntentType.UNKNOWN:
            suggestions.append("尝试：'哪些设备90天内维保到期'")
            suggestions.append("尝试：'放射科有哪些设备'")

        return suggestions


# 全局引擎实例
_engine: Optional[NaturalLanguageEngine] = None


def get_engine(
    intent_classifier: Optional[IntentClassifier] = None,
    kg_queries: Optional[KnowledgeGraphQueries] = None,
) -> NaturalLanguageEngine:
    """获取全局自然语言引擎实例

    Args:
        intent_classifier: 可选的意图分类器
        kg_queries: 可选的知识图谱查询实例

    Returns:
        NaturalLanguageEngine: 引擎实例
    """
    global _engine
    if _engine is None:
        _engine = NaturalLanguageEngine(
            intent_classifier=intent_classifier,
            kg_queries=kg_queries,
        )
    return _engine


def reset_engine() -> None:
    """重置全局引擎实例（用于测试或重新初始化）"""
    global _engine
    _engine = None
