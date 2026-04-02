"""Intent classification for natural language queries."""

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from src.nlp import patterns as _p


class IntentType(Enum):
    """Query intent types for equipment lifecycle knowledge graph."""

    EQUIPMENT_BY_DEPT = "equipment_by_department"
    MAINTENANCE_DUE = "maintenance_due"
    CONSUMABLE_BY_MODEL = "consumable_by_model"
    SUPPLIER_BY_CONSUMABLE = "supplier_by_consumable"
    MULTI_HOP = "multi_hop"
    STATISTICS = "statistics"
    UNKNOWN = "unknown"


@dataclass
class IntentResult:
    """Result of intent classification."""

    intent: IntentType
    confidence: float
    extracted_entities: dict
    date_range: Optional[int] = None


class IntentClassifier:
    """Rule-based intent classifier for equipment lifecycle queries."""

    def __init__(self):
        self._dept_patterns = [re.compile(p, re.IGNORECASE) for p in _p.DEPARTMENT_PATTERNS]
        self._model_patterns = [re.compile(p, re.IGNORECASE) for p in _p.MODEL_PATTERNS]
        self._maint_patterns = [re.compile(p, re.IGNORECASE) for p in _p.MAINTENANCE_PATTERNS]
        self._consumable_patterns = [re.compile(p, re.IGNORECASE) for p in _p.CONSUMABLE_PATTERNS]
        self._supplier_patterns = [re.compile(p, re.IGNORECASE) for p in _p.SUPPLIER_PATTERNS]
        self._multi_hop_patterns = [re.compile(p, re.IGNORECASE) for p in _p.MULTI_HOP_PATTERNS]

    def _find_match(self, query: str, patterns: list) -> Optional[str]:
        """Find first matching pattern and return its first capture group.

        If the matching pattern has no capture group, returns the full match text.
        """
        for pattern in patterns:
            m = pattern.search(query)
            if m:
                if m.lastindex and m.lastindex >= 1:
                    return m.group(1).strip()
                return m.group(0).strip()
        return None

    def _has_match(self, query: str, patterns: list) -> bool:
        """Check if any pattern matches the query."""
        for pattern in patterns:
            if pattern.search(query):
                return True
        return False

    def _compute_confidence(
        self,
        intent: IntentType,
        has_entity: bool,
        has_date_range: bool,
        num_signals: int,
    ) -> float:
        """Compute confidence score (0.0-0.95)."""
        base = 0.4
        if has_entity:
            base += 0.3
        if has_date_range:
            base += 0.15
        if num_signals > 1:
            base += 0.05
        return min(base, 0.95)

    def classify(self, query: str) -> IntentResult:
        """Classify the intent of a natural language query.

        Args:
            query: Natural language query string.

        Returns:
            IntentResult with intent type, confidence, extracted entities, and date range.
        """
        query = query.strip()
        if not query:
            return IntentResult(
                intent=IntentType.UNKNOWN,
                confidence=0.0,
                extracted_entities={},
                date_range=None,
            )

        date_range = _p.extract_date_range(query)
        entities: dict = {}
        signals: int = 0

        # Check maintenance signals (highest priority - very specific)
        maint_matched = self._has_match(query, self._maint_patterns)
        if maint_matched:
            signals += 1

        # Check department signals
        dept_val = self._find_match(query, self._dept_patterns)
        if dept_val:
            entities["department"] = dept_val
            signals += 1

        # Check model signals (model patterns are very specific)
        model_val = self._find_match(query, self._model_patterns)
        if model_val:
            entities["model"] = model_val
            signals += 1

        # Check consumable signals (only if no model found)
        cons_val = None
        if not model_val:
            cons_val = self._find_match(query, self._consumable_patterns)
            if cons_val:
                entities["consumable"] = cons_val
                signals += 1

        # Check supplier signals
        supp_val = self._find_match(query, self._supplier_patterns)
        if supp_val:
            entities["supplier"] = supp_val
            signals += 1

        # Check multi-hop signals
        multi_matched = self._has_match(query, self._multi_hop_patterns)
        if multi_matched:
            signals += 1

        # Determine best intent
        if maint_matched and not dept_val and not model_val:
            intent = IntentType.MAINTENANCE_DUE
        elif dept_val and not maint_matched and not model_val:
            intent = IntentType.EQUIPMENT_BY_DEPT
        elif model_val or cons_val:
            intent = IntentType.CONSUMABLE_BY_MODEL
        elif supp_val:
            intent = IntentType.SUPPLIER_BY_CONSUMABLE
        elif multi_matched:
            intent = IntentType.MULTI_HOP
        elif maint_matched:
            intent = IntentType.MAINTENANCE_DUE
        else:
            intent = IntentType.UNKNOWN

        if intent == IntentType.UNKNOWN:
            confidence = 0.0
        else:
            confidence = self._compute_confidence(
                intent,
                has_entity=bool(entities),
                has_date_range=date_range is not None,
                num_signals=signals,
            )

        return IntentResult(
            intent=intent,
            confidence=confidence,
            extracted_entities=entities,
            date_range=date_range,
        )
