"""NLP module for natural language query processing."""

from src.nlp.intent import IntentType, IntentClassifier, IntentResult
from src.nlp.embedding import (
    EmbeddingSearcher,
    load_model,
    generate_cypher_hints,
)
from src.nlp.hybrid_search import (
    HybridSearcher,
    HybridSearchResult,
    create_hybrid_searcher,
)
from src.nlp.engine import (
    NaturalLanguageEngine,
    QueryResult,
    get_engine,
    reset_engine,
)

__all__ = [
    # Intent classification
    "IntentType",
    "IntentClassifier",
    "IntentResult",
    # Embedding search
    "EmbeddingSearcher",
    "load_model",
    "generate_cypher_hints",
    # Hybrid search
    "HybridSearcher",
    "HybridSearchResult",
    "create_hybrid_searcher",
    # Natural language engine
    "NaturalLanguageEngine",
    "QueryResult",
    "get_engine",
    "reset_engine",
]
