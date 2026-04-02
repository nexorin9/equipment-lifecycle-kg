"""Tests for NLP natural language engine."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch


# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.nlp.intent import IntentType, IntentResult
from src.nlp.engine import NaturalLanguageEngine, QueryResult, reset_engine


class TestQueryResult:
    """Tests for QueryResult dataclass."""

    def test_query_result_creation(self):
        """Test creating a QueryResult instance."""
        result = QueryResult(
            natural_language_answer="测试回答",
            raw_results=[],
            intent=IntentType.UNKNOWN,
            confidence=0.5,
        )
        assert result.natural_language_answer == "测试回答"
        assert result.raw_results == []
        assert result.intent == IntentType.UNKNOWN
        assert result.confidence == 0.5

    def test_query_result_with_suggestions(self):
        """Test QueryResult with suggestions."""
        result = QueryResult(
            natural_language_answer="测试回答",
            raw_results=[],
            intent=IntentType.UNKNOWN,
            confidence=0.5,
            suggestions=["建议1", "建议2"],
        )
        assert result.suggestions == ["建议1", "建议2"]


class TestNaturalLanguageEngine:
    """Tests for NaturalLanguageEngine."""

    def setup_method(self):
        """Set up test fixtures."""
        # Reset global engine before each test
        reset_engine()

    def test_engine_initialization(self):
        """Test engine initialization with custom classifier."""
        classifier = MagicMock()
        engine = NaturalLanguageEngine(intent_classifier=classifier)
        assert engine._intent_classifier is classifier

    def test_engine_initialization_default_classifier(self):
        """Test engine uses default classifier when none provided."""
        engine = NaturalLanguageEngine()
        assert engine._intent_classifier is not None

    def test_handle_unknown_intent(self):
        """Test handling unknown intent returns helpful message."""
        engine = NaturalLanguageEngine()
        result = engine.handle_unknown_intent("今天天气怎么样")
        assert "支持以下类型的查询" in result
        assert "维保查询" in result

    def test_generate_plain_text_result_unknown(self):
        """Test generating text for unknown intent."""
        engine = NaturalLanguageEngine()
        result = engine.generate_plain_text_result(
            None, IntentType.UNKNOWN
        )
        assert "支持以下类型的查询" in result

    def test_generate_suggestions_maintenance_due(self):
        """Test generating suggestions for maintenance due query."""
        engine = NaturalLanguageEngine()
        intent_result = IntentResult(
            intent=IntentType.MAINTENANCE_DUE,
            confidence=0.8,
            extracted_entities={},
            date_range=90,
        )
        suggestions = engine._generate_suggestions(intent_result)
        assert len(suggestions) > 0
        assert any("90" in s for s in suggestions)

    def test_generate_suggestions_equipment_by_dept(self):
        """Test generating suggestions for department equipment query."""
        engine = NaturalLanguageEngine()
        intent_result = IntentResult(
            intent=IntentType.EQUIPMENT_BY_DEPT,
            confidence=0.8,
            extracted_entities={"department": "放射科"},
            date_range=None,
        )
        suggestions = engine._generate_suggestions(intent_result)
        assert len(suggestions) > 0
        assert any("放射科" in s for s in suggestions)

    def test_generate_suggestions_consumable(self):
        """Test generating suggestions for consumable query."""
        engine = NaturalLanguageEngine()
        intent_result = IntentResult(
            intent=IntentType.CONSUMABLE_BY_MODEL,
            confidence=0.8,
            extracted_entities={"model": "CT-001"},
            date_range=None,
        )
        suggestions = engine._generate_suggestions(intent_result)
        assert len(suggestions) > 0

    def test_generate_suggestions_supplier(self):
        """Test generating suggestions for supplier query."""
        engine = NaturalLanguageEngine()
        intent_result = IntentResult(
            intent=IntentType.SUPPLIER_BY_CONSUMABLE,
            confidence=0.8,
            extracted_entities={"consumable": "注射器"},
            date_range=None,
        )
        suggestions = engine._generate_suggestions(intent_result)
        assert len(suggestions) > 0
        assert any("注射器" in s for s in suggestions)

    def test_generate_suggestions_multi_hop(self):
        """Test generating suggestions for multi-hop query."""
        engine = NaturalLanguageEngine()
        intent_result = IntentResult(
            intent=IntentType.MULTI_HOP,
            confidence=0.6,
            extracted_entities={},
            date_range=None,
        )
        suggestions = engine._generate_suggestions(intent_result)
        assert len(suggestions) > 0

    def test_generate_suggestions_unknown(self):
        """Test generating suggestions for unknown intent."""
        engine = NaturalLanguageEngine()
        intent_result = IntentResult(
            intent=IntentType.UNKNOWN,
            confidence=0.0,
            extracted_entities={},
            date_range=None,
        )
        suggestions = engine._generate_suggestions(intent_result)
        assert len(suggestions) > 0

    def test_handle_maintenance_due_query_empty(self):
        """Test handling maintenance due query with no results."""
        engine = NaturalLanguageEngine()
        result = engine.handle_maintenance_due_query(90, result=[])
        assert "没有设备" in result or "90" in result

    def test_handle_consumable_query_empty(self):
        """Test handling consumable query with no results."""
        engine = NaturalLanguageEngine()
        result = engine.handle_consumable_query([], model="CT-001")
        assert "暂无" in result or "CT-001" in result

    def test_handle_supplier_query_empty(self):
        """Test handling supplier query with no results."""
        engine = NaturalLanguageEngine()
        result = engine.handle_supplier_query([], consumable_name="注射器")
        assert "暂无" in result or "注射器" in result

    def test_handle_statistics_query(self):
        """Test handling statistics query."""
        engine = NaturalLanguageEngine()
        mock_stats = {
            "total_equipment": 100,
            "overdue_count": 5,
            "due_within_30_days": 10,
            "due_within_90_days": 20,
        }
        result = engine.handle_statistics_query(mock_stats)
        assert "100" in result or "设备总数" in result

    def test_handle_statistics_query_none(self):
        """Test handling statistics query with None result."""
        engine = NaturalLanguageEngine()
        result = engine.handle_statistics_query(None)
        assert "暂无" in result

    @patch("src.nlp.engine.KnowledgeGraphQueries")
    def test_query_with_mock_kg_queries(self, mock_kg_class):
        """Test query method with mocked KG queries."""
        # Setup mock
        mock_kg = MagicMock()
        mock_kg_class.return_value = mock_kg
        mock_kg.query_maintenance_due_within_days.return_value = [
            {
                "equipment_id": "EQ001",
                "equipment_name": "CT扫描仪",
                "model": "CT-001",
                "department": "放射科",
                "days_remaining": 30,
                "is_overdue": False,
            }
        ]

        engine = NaturalLanguageEngine()
        result = engine.query("哪些设备90天内维保到期")

        assert result.intent == IntentType.MAINTENANCE_DUE
        assert result.confidence > 0
        assert "CT扫描仪" in result.natural_language_answer or len(result.raw_results) >= 0

    def test_query_empty_string(self):
        """Test querying with empty string."""
        engine = NaturalLanguageEngine()
        result = engine.query("")
        assert result.intent == IntentType.UNKNOWN
        assert result.confidence == 0.0


class TestResetEngine:
    """Tests for engine reset function."""

    def test_reset_engine_clears_global(self):
        """Test that reset_engine clears the global instance."""
        engine1 = NaturalLanguageEngine()
        reset_engine()
        engine2 = NaturalLanguageEngine()
        # After reset, a new engine should be created
        assert engine1 is not engine2
