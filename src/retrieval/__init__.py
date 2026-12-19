from __future__ import annotations

from retrieval._config import configure
from retrieval.genre import (
    get_chunk_genres,
    get_document_index,
    get_narrative_sections,
    invalidate_document_index,
)
from retrieval.interfaces.contracts import RetrievedChunk
from retrieval.indexing.writer import deindex, index
from retrieval.query.cascade import CascadeResult, retrieve_cascade_for_acao, retrieve_for_acao
from retrieval.query.hybrid import retrieve_hybrid_candidates_for_acao
from retrieval.query.neighbors import fetch_neighbor_chunks
from retrieval.query.vector import invalidate_vector_index

__all__ = [
    "configure",
    "index",
    "deindex",
    "retrieve_for_acao",
    "retrieve_cascade_for_acao",
    "CascadeResult",
    "retrieve_hybrid_candidates_for_acao",
    "fetch_neighbor_chunks",
    "RetrievedChunk",
    "invalidate_vector_index",
    "get_chunk_genres",
    "get_document_index",
    "get_narrative_sections",
    "invalidate_document_index",
]
