from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from retrieval.interfaces.contracts import RetrievedChunk
from retrieval.query.document import retrieve_document_focused
from retrieval.query.hybrid import retrieve_hybrid_candidates_for_acao, retrieve_hybrid_for_acao

# The genre filter of the focal route (ADR-0074). It lives in evaluation, which
# retrieval cannot import, so the caller injects it: (acao_id, process_number,
# focal chunks) -> the chunks to use, or None to fall through to Step C.
FocalFilter = Callable[[int, str, list[RetrievedChunk]], "list[RetrievedChunk] | None"]


@dataclass(frozen=True)
class CascadeResult:
    """The route the production cascade chose for one Ação.

    focal_chunks is not None -> Step A/B: one focal document, already filtered,
    ungated. focal_chunks is None -> Step C: `candidates` go to the gate.
    Routes are told apart by `is None`, never by truthiness: an empty focal
    document still takes the focal route.
    """

    focal_chunks: list[RetrievedChunk] | None
    # A focal document was found and the filter returned None.
    focal_discarded: bool = False
    # Step C only: per-product RRF-fused candidates; {} on the focal route.
    candidates: dict[str, list[tuple[float, RetrievedChunk]]] = field(default_factory=dict)


def retrieve_cascade_for_acao(
    acao_id: int,
    process_number: str,
    *,
    focal_filter: FocalFilter,
) -> CascadeResult:
    """The production retrieval cascade: Step A/B, then Step C.

    Order of the calls, which the gate prompts and the ledger keys depend on
    (ADR-0065, ADR-0067): retrieve_document_focused -> focal_filter (only when
    a focal document exists) -> retrieve_hybrid_candidates_for_acao (only when
    no focal chunks are left). The gate itself (select_evidence) is the
    caller's: it belongs to evaluation. No rio_hints lane (ADR-0050 amendment,
    2026-12-19). focal_filter is required so no caller can skip ADR-0074.
    """
    focal = retrieve_document_focused(acao_id, process_number)
    discarded = False
    if focal is not None:
        focal = focal_filter(acao_id, process_number, focal)
        if focal is None:
            discarded = True
        else:
            return CascadeResult(focal_chunks=focal)
    return CascadeResult(
        focal_chunks=None,
        focal_discarded=discarded,
        candidates=retrieve_hybrid_candidates_for_acao(acao_id, process_number),
    )


def retrieve_for_acao(
    acao_id: int,
    process_number: str,
) -> list[RetrievedChunk]:
    """Legacy cascade, kept by the owner's decision of 2026-11-15 and called
    only by tests: it still carries the rio_hints lane, which production does
    not (ADR-0050 amendment). Production uses retrieve_cascade_for_acao().

    Execute the full retrieval cascade.

    Step A — filename match: compare indexed filenames against Rio Manual document names.
    Step B — variant match: search first chunks for Rio Manual document name patterns.
    If A or B identifies a document, return all its chunks (regex naturally scoped).
    Step C — corpus-wide hybrid retrieval: per-product BM25 + vector fusion via RRF (ADR-0049).

    Step D (corpus-wide regex) was removed in ADR-0052. Law-reference pages it found
    were structurally boilerplate (preambles, glossaries) with no product attribution;
    the ungated path allowed them to displace gate-approved evidence via the character
    budget cap; and the pattern scales destructively across 46 Ações because the same
    foundational PPP laws appear on hundreds of procedural pages.
    """
    from retrieval.query.document import retrieve_document_focused

    doc_result = retrieve_document_focused(acao_id, process_number)
    if doc_result is not None:
        return doc_result

    return retrieve_hybrid_for_acao(acao_id, process_number)
