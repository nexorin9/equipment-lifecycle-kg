"""Embedding-based semantic search for equipment descriptions."""

import os
import pickle
import threading
from typing import List, Tuple, Optional, Dict, Any

# Lazy import to avoid heavy loading at module import time
_sentence_transformer_model: Optional[Any] = None
_model_lock = threading.Lock()


def load_model(model_name: str = "paraphrase-multilingual-MiniLM-L12-v2") -> Any:
    """Load and cache the sentence transformer model.

    Uses lazy loading with thread-safe singleton pattern.
    Model is cached after first load.

    Args:
        model_name: Name of the sentence-transformers model.
                   Defaults to multilingual MiniLM for Chinese support.

    Returns:
        Loaded SentenceTransformer model instance.
    """
    global _sentence_transformer_model

    if _sentence_transformer_model is not None:
        return _sentence_transformer_model

    with _model_lock:
        # Double-check locking pattern
        if _sentence_transformer_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                _sentence_transformer_model = SentenceTransformer(model_name)
            except ImportError:
                raise ImportError(
                    "sentence-transformers not installed. "
                    "Install with: pip install sentence-transformers"
                )

    return _sentence_transformer_model


class EmbeddingSearcher:
    """Semantic searcher using sentence-transformers and FAISS."""

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        """Initialize the embedding searcher.

        Args:
            model_name: Sentence-transformer model name.
        """
        self.model_name = model_name
        self._model: Optional[Any] = None
        self._index: Optional[Any] = None  # FAISS index
        self._equipment_list: List[Any] = []
        self._embeddings: Optional[Any] = None  # numpy array
        self._index_path: Optional[str] = None

    @property
    def model(self) -> Any:
        """Lazy load the model on first access."""
        if self._model is None:
            self._model = load_model(self.model_name)
        return self._model

    @property
    def is_indexed(self) -> bool:
        """Check if equipment has been indexed."""
        return self._index is not None and len(self._equipment_list) > 0

    def _get_cache_dir(self) -> str:
        """Get the cache directory for index files."""
        cache_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "data",
            ".embedding_cache"
        )
        os.makedirs(cache_dir, exist_ok=True)
        return cache_dir

    def _equipment_to_text(self, equipment: Any) -> str:
        """Convert equipment object to searchable text description.

        Args:
            equipment: Equipment model instance.

        Returns:
            Text description combining key attributes.
        """
        parts = [
            equipment.name or "",
            equipment.model or "",
            equipment.department or "",
            equipment.equipment_id or "",
        ]
        # Add warranty status context
        try:
            if hasattr(equipment, "is_under_warranty"):
                status = "在保" if equipment.is_under_warranty else "已过保"
                parts.append(status)
        except Exception:
            pass

        # Filter empty strings and join
        return " ".join(filter(None, parts))

    def index_equipment_descriptions(
        self,
        equipment_list: List[Any],
        index_path: Optional[str] = None
    ) -> int:
        """Build FAISS index from equipment descriptions.

        Args:
            equipment_list: List of Equipment model instances to index.
            index_path: Optional path to save/load the index.

        Returns:
            Number of equipment indexed.
        """
        if not equipment_list:
            self._equipment_list = []
            self._index = None
            self._embeddings = None
            return 0

        self._equipment_list = equipment_list
        self._index_path = index_path or os.path.join(
            self._get_cache_dir(), "equipment_index.faiss"
        )

        # Generate text descriptions
        texts = [self._equipment_to_text(eq) for eq in equipment_list]

        # Encode to embeddings
        embeddings = self.model.encode(texts, show_progress_bar=False)

        # Normalize for cosine similarity
        import numpy as np
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)  # Avoid division by zero
        embeddings = embeddings / norms
        self._embeddings = embeddings

        # Build FAISS index (inner product = cosine similarity on normalized vectors)
        try:
            import faiss
            dimension = embeddings.shape[1]
            self._index = faiss.IndexFlatIP(dimension)
            self._index.add(embeddings.astype(np.float32))

            # Save index to disk if path provided
            if self._index_path:
                faiss.write_index(
                    self._index,
                    self._index_path
                )
                # Save equipment list
                equipment_path = self._index_path.replace(".faiss", "_equipment.pkl")
                with open(equipment_path, "wb") as f:
                    pickle.dump(self._equipment_list, f)

        except ImportError:
            raise ImportError(
                "faiss not installed. Install with: pip install faiss-cpu"
            )

        return len(equipment_list)

    def load_index(self, index_path: str) -> bool:
        """Load pre-built index from disk.

        Args:
            index_path: Path to the FAISS index file.

        Returns:
            True if index loaded successfully, False otherwise.
        """
        try:
            import faiss
        except ImportError:
            return False

        if not os.path.exists(index_path):
            return False

        try:
            self._index = faiss.read_index(index_path)
            equipment_path = index_path.replace(".faiss", "_equipment.pkl")
            if os.path.exists(equipment_path):
                with open(equipment_path, "rb") as f:
                    self._equipment_list = pickle.load(f)
            self._index_path = index_path
            return True
        except Exception:
            return False

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0
    ) -> List[Tuple[Any, float]]:
        """Search for similar equipment using semantic similarity.

        Args:
            query: Natural language search query.
            top_k: Number of top results to return.
            min_score: Minimum similarity score threshold (0-1).

        Returns:
            List of (Equipment, similarity_score) tuples, sorted by score descending.
        """
        if not self.is_indexed:
            return []

        # Encode query
        import numpy as np
        query_embedding = self.model.encode([query], show_progress_bar=False)
        query_norm = np.linalg.norm(query_embedding, axis=1, keepdims=True)
        query_norm = np.where(query_norm == 0, 1, query_norm)
        query_embedding = query_embedding / query_norm

        # Search FAISS
        k = min(top_k, len(self._equipment_list))
        scores, indices = self._index.search(
            query_embedding.astype(np.float32),
            k
        )

        # Build results
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self._equipment_list) and score >= min_score:
                results.append((self._equipment_list[idx], float(score)))

        return results

    def search_by_text(
        self,
        text: str,
        top_k: int = 5
    ) -> List[Tuple[Any, float]]:
        """Search using raw text (not a query about equipment).

        Useful for finding equipment similar to a description.

        Args:
            text: Text description to match against indexed equipment.
            top_k: Number of top results to return.

        Returns:
            List of (Equipment, similarity_score) tuples.
        """
        return self.search(text, top_k=top_k)

    def get_vector(self, text: str) -> List[float]:
        """Get embedding vector for text.

        Args:
            text: Input text.

        Returns:
            Embedding vector as list of floats.
        """
        embedding = self.model.encode([text], show_progress_bar=False)
        return embedding[0].tolist()


def generate_cypher_hints(query: str) -> Dict[str, Any]:
    """Generate Cypher query hints from natural language.

    Analyzes natural language query to extract parameters that can
    help construct Cypher queries.

    Args:
        query: Natural language query string.

    Returns:
        Dictionary with hints for Cypher query construction:
        - entity_type: Type of entity to search (equipment, consumable, etc.)
        - department: Department name if found
        - model: Equipment model if found
        - days: Time range in days if found
        - search_depth: Suggested traversal depth
        - filters: Additional filter conditions
    """
    from src.nlp import patterns as _p

    hints: Dict[str, Any] = {
        "entity_type": None,
        "department": None,
        "model": None,
        "consumable": None,
        "supplier": None,
        "days": None,
        "search_depth": 2,
        "filters": {},
    }

    # Extract entities
    hints["department"] = _p.extract_department(query)
    hints["model"] = _p.extract_model(query)
    hints["consumable"] = _p.extract_consumable(query)
    hints["days"] = _p.extract_date_range(query)

    # Extract supplier if present
    for p in _p.SUPPLIER_PATTERNS:
        import re
        m = re.search(p, query, re.IGNORECASE)
        if m and m.lastindex and m.lastindex >= 1:
            hints["supplier"] = m.group(1).strip()
            break

    # Determine entity type based on what was extracted
    if hints["model"] or hints["consumable"]:
        hints["entity_type"] = "consumable"
    elif hints["department"]:
        hints["entity_type"] = "equipment"
    elif hints["days"]:
        hints["entity_type"] = "equipment"

    # Set search depth based on query complexity
    multi_hop_signals = [
        "所有", "完整", "追溯", "链路", "关系", "路径",
        "上下游", "全部"
    ]
    if any(signal in query for signal in multi_hop_signals):
        hints["search_depth"] = 3

    return hints