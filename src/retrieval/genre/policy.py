"""The genre predicate of the evidence pool, in one place (ADR-0074, ADR-0077, ADR-0079).

A chunk can be evidence when its document is not instrument text and some text
is left once the extraction noise is stripped. Three places decide it: the lane
cut of the hybrid retrieval (ADR-0079) and the two pre-gate drops of evidence
selection. They read it from here; WHICH genres they pass (narrative sections
released or not) and WHETHER the filter is on stay with each caller, as
ADR-0079 records: the harness switches in evaluation do not reach the lanes.
"""

from __future__ import annotations

from extraction.noise import strip_extraction_noise
from retrieval.genre.classifier import INSTRUMENT
from retrieval.interfaces.contracts import RetrievedChunk

ChunkKey = tuple[str, int, int]


def chunk_key(chunk: RetrievedChunk) -> ChunkKey:
    """(filename, page_number, chunk_index): the key of the genre index."""
    return (chunk.filename, chunk.page_number, chunk.chunk_index)


def is_instrument_text(chunk: RetrievedChunk, genres: dict[ChunkKey, str]) -> bool:
    """The index reads the chunk as instrument text. A chunk the index does not
    know is not: in doubt, the classifier's rule is OUTRO."""
    return genres.get(chunk_key(chunk)) == INSTRUMENT


def has_evidence_text(chunk: RetrievedChunk) -> bool:
    """Some text is left once the extraction noise is stripped."""
    return bool(strip_extraction_noise(chunk.text))


def is_evidence_candidate(chunk: RetrievedChunk, genres: dict[ChunkKey, str]) -> bool:
    """Not instrument text, and some text left: the whole predicate."""
    return not is_instrument_text(chunk, genres) and has_evidence_text(chunk)
