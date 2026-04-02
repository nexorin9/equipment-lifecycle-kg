"""Hybrid search combining rule-based and embedding-based approaches."""

from typing import List, Tuple, Optional, Dict, Any

from src.nlp.intent import IntentClassifier, IntentType, IntentResult
from src.nlp.embedding import EmbeddingSearcher, generate_cypher_hints


class HybridSearchResult:
    """Result from hybrid search combining multiple search strategies."""

    def __init__(
        self,
        results: List[Any],
        intent: IntentType,
        confidence: float,
        method: str,
        embedding_scores: Optional[List[float]] = None,
        rule_based_matches: Optional[List[Any]] = None
    ):
        """Initialize hybrid search result.

        Args:
            results: Combined search results.
            intent: Detected query intent.
            confidence: Intent classification confidence.
            method: Search method used ('embedding', 'rule', 'hybrid').
            embedding_scores: Similarity scores from embedding search.
            rule_based_matches: Results from rule-based search.
        """
        self.results = results
        self.intent = intent
        self.confidence = confidence
        self.method = method
        self.embedding_scores = embedding_scores or []
        self.rule_based_matches = rule_based_matches or []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "intent": self.intent.value if self.intent else None,
            "confidence": self.confidence,
            "method": self.method,
            "result_count": len(self.results),
            "results": [
                {
                    "equipment_id": getattr(r, "equipment_id", None) if hasattr(r, "equipment_id") else str(r),
                    "score": self.embedding_scores[i] if i < len(self.embedding_scores) else None
                }
                for i, r in enumerate(self.results)
            ]
        }


class HybridSearcher:
    """Hybrid search combining rule-based intent matching with embedding similarity."""

    def __init__(
        self,
        embedding_searcher: Optional[EmbeddingSearcher] = None,
        intent_classifier: Optional[IntentClassifier] = None
    ):
        """Initialize hybrid searcher.

        Args:
            embedding_searcher: Optional pre-configured embedding searcher.
                               If None, creates a new one.
            intent_classifier: Optional pre-configured intent classifier.
                              If None, creates a new one.
        """
        self._embedding_searcher = embedding_searcher
        self._intent_classifier = intent_classifier or IntentClassifier()

    @property
    def embedding_searcher(self) -> EmbeddingSearcher:
        """Lazy initialization of embedding searcher."""
        if self._embedding_searcher is None:
            self._embedding_searcher = EmbeddingSearcher()
        return self._embedding_searcher

    def classify_intent(self, query: str) -> IntentResult:
        """Classify query intent using rule-based classifier.

        Args:
            query: Natural language query.

        Returns:
            Intent classification result.
        """
        return self._intent_classifier.classify(query)

    def search_by_intent(
        self,
        query: str,
        equipment_list: List[Any],
        kg_queries: Optional[Any] = None,
        top_k: int = 10
    ) -> HybridSearchResult:
        """Search using hybrid approach: intent classification + embedding.

        1. Classify query intent to understand what user is looking for
        2. Use embedding search to find semantically similar equipment
        3. Combine results based on intent type

        Args:
            query: Natural language search query.
            equipment_list: List of equipment to search within.
            kg_queries: Optional KnowledgeGraphQueries instance for KG-backed search.
            top_k: Number of results to return.

        Returns:
            HybridSearchResult with combined findings.
        """
        # Step 1: Classify intent
        intent_result = self.classify_intent(query)

        # Step 2: Try embedding search if index is built
        embedding_results: List[Tuple[Any, float]] = []
        if self.embedding_searcher.is_indexed:
            embedding_results = self.embedding_searcher.search(query, top_k=top_k)

        # Step 3: Generate Cypher hints for knowledge graph queries
        cypher_hints = generate_cypher_hints(query)

        # Step 4: Combine results based on strategy
        combined_results: List[Any] = []
        embedding_scores: List[float] = []
        method = "hybrid"

        if intent_result.intent == IntentType.UNKNOWN or not embedding_results:
            # Fall back to pure embedding search or return empty
            if embedding_results:
                combined_results = [eq for eq, score in embedding_results]
                embedding_scores = [score for eq, score in embedding_results]
                method = "embedding"
            else:
                method = "rule"
                combined_results = []

        elif intent_result.intent == IntentType.MAINTENANCE_DUE:
            # For maintenance queries, prioritize by warranty expiry
            if embedding_results:
                # Combine embedding similarity with warranty status
                scored = self._score_by_maintenance(
                    embedding_results,
                    intent_result.date_range or 90
                )
                combined_results = [eq for eq, score in scored]
                embedding_scores = [score for eq, score in scored]
                method = "embedding"
            else:
                combined_results = []
                method = "rule"

        elif intent_result.intent == IntentType.EQUIPMENT_BY_DEPT:
            # Filter by department from intent
            dept = intent_result.extracted_entities.get("department")
            if embedding_results and dept:
                filtered = [
                    (eq, score) for eq, score in embedding_results
                    if hasattr(eq, "department") and dept in eq.department
                ]
                if filtered:
                    combined_results = [eq for eq, score in filtered]
                    embedding_scores = [score for eq, score in filtered]
                    method = "embedding"
                else:
                    # Fall back to all embedding results
                    combined_results = [eq for eq, score in embedding_results]
                    embedding_scores = [score for eq, score in embedding_results]
            elif embedding_results:
                combined_results = [eq for eq, score in embedding_results]
                embedding_scores = [score for eq, score in embedding_results]

        elif intent_result.intent == IntentType.CONSUMABLE_BY_MODEL:
            # Filter by model
            model = intent_result.extracted_entities.get("model")
            if embedding_results:
                if model:
                    filtered = [
                        (eq, score) for eq, score in embedding_results
                        if hasattr(eq, "model") and model.lower() in eq.model.lower()
                    ]
                    if filtered:
                        combined_results = [eq for eq, score in filtered]
                        embedding_scores = [score for eq, score in filtered]
                    else:
                        combined_results = [eq for eq, score in embedding_results]
                        embedding_scores = [score for eq, score in embedding_results]
                else:
                    combined_results = [eq for eq, score in embedding_results]
                    embedding_scores = [score for eq, score in embedding_results]

        elif intent_result.intent == IntentType.MULTI_HOP:
            # For multi-hop, use embedding to find seed equipment
            if embedding_results:
                combined_results = [eq for eq, score in embedding_results[:3]]
                embedding_scores = [score for eq, score in embedding_results[:3]]
            # Note: Full multi-hop traversal would use kg_queries

        else:
            # Default: use embedding results
            if embedding_results:
                combined_results = [eq for eq, score in embedding_results]
                embedding_scores = [score for eq, score in embedding_results]
                method = "embedding"

        return HybridSearchResult(
            results=combined_results,
            intent=intent_result.intent,
            confidence=intent_result.confidence,
            method=method,
            embedding_scores=embedding_scores
        )

    def _score_by_maintenance(
        self,
        embedding_results: List[Tuple[Any, float]],
        days_threshold: int
    ) -> List[Tuple[Any, float]]:
        """Re-score equipment by maintenance urgency.

        Args:
            embedding_results: List of (Equipment, embedding_score) tuples.
            days_threshold: Days threshold for warranty expiry.

        Returns:
            Re-scored list with maintenance priority.
        """
        scored = []
        for equipment, emb_score in embedding_results:
            if not hasattr(equipment, "days_until_warranty_expiry"):
                scored.append((equipment, emb_score))
                continue

            days_left = equipment.days_until_warranty_expiry

            if days_left < 0:
                # Overdue: boost score significantly
                urgency = 1.0 + min(1.0, abs(days_left) / 90)
            elif days_left <= days_threshold:
                # Due soon: moderate boost
                urgency = 1.0 + 0.5 * (1 - days_left / days_threshold)
            else:
                # Not urgent: slight boost
                urgency = 1.0

            combined_score = emb_score * urgency
            scored.append((equipment, combined_score))

        # Sort by combined score descending
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def build_index(
        self,
        equipment_list: List[Any],
        force_rebuild: bool = False
    ) -> int:
        """Build embedding index for equipment list.

        Args:
            equipment_list: List of Equipment instances to index.
            force_rebuild: If True, rebuild even if index exists.

        Returns:
            Number of equipment indexed.
        """
        if force_rebuild or not self.embedding_searcher.is_indexed:
            return self.embedding_searcher.index_equipment_descriptions(
                equipment_list
            )
        return len(self.embedding_searcher._equipment_list)

    def suggest_follow_up(self, result: HybridSearchResult) -> List[str]:
        """Generate follow-up query suggestions based on search result.

        Args:
            result: Previous search result.

        Returns:
            List of suggested follow-up queries.
        """
        suggestions = []

        if result.intent == IntentType.MAINTENANCE_DUE:
            suggestions.append("查看这些设备的维保历史记录")
            suggestions.append("哪些设备已过期需要维修")
        elif result.intent == IntentType.EQUIPMENT_BY_DEPT:
            suggestions.append("查看设备的使用频率")
            suggestions.append("哪些设备维保即将到期")
        elif result.intent == IntentType.CONSUMABLE_BY_MODEL:
            suggestions.append("这些耗材的供应商是谁")
            suggestions.append("查看耗材的库存情况")
        elif result.intent == IntentType.MULTI_HOP:
            suggestions.append("查看完整的关系链路")
            suggestions.append("追溯供应商信息")

        return suggestions


def create_hybrid_searcher() -> HybridSearcher:
    """Factory function to create a pre-configured hybrid searcher.

    Returns:
        Configured HybridSearcher instance.
    """
    return HybridSearcher(
        embedding_searcher=EmbeddingSearcher(),
        intent_classifier=IntentClassifier()
    )