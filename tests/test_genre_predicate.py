"""The genre predicate of the evidence pool (ADR-0074, ADR-0077, ADR-0079).

"Not instrument text, and some text left once the extraction noise is
stripped" is decided in three places: the lane cut of the hybrid retrieval
(ADR-0079), and the two pre-gate drops of evidence selection. The
characterization tests below were written before those places moved onto the
one predicate in retrieval.genre.policy, and run unchanged after it.
"""

from __future__ import annotations

from types import SimpleNamespace

import evaluation.evidence_selection as es
import retrieval.query.hybrid as hybrid
from retrieval.genre import INSTRUMENT, OTHER
from retrieval.interfaces.contracts import RetrievedChunk

STAMP_ONLY = "em https://acesso.processo.rio/sigaex/public/app/autenticar?n=6220934-6610"


def _chunk(page: int, text: str = "Texto substantivo do estudo.", name: str = "doc.pdf") -> RetrievedChunk:
    return RetrievedChunk(
        process_number="P", filename=name, page_number=page, chunk_index=0, char_offset=0,
        page_total=9, ocr_used=False, source_type="pdf", text=text,
        cascade_step="bm25", bm25_score=1.0, rank=page,
    )


GENRES = {("doc.pdf", 1, 0): INSTRUMENT, ("doc.pdf", 2, 0): OTHER}


def test_natural_key_is_filename_page_chunk_in_both_modules():
    c = _chunk(3)
    assert es._natural_key(c) == hybrid._natural_key(c) == ("doc.pdf", 3, 0)


def test_drop_instrument_text_keeps_order_counts_and_unknown_chunks():
    ranked = [(0.9, _chunk(1)), (0.8, _chunk(2)), (0.7, _chunk(3))]  # page 3 unknown to the index
    kept, n = es._drop_instrument_text(ranked, GENRES)
    assert [c.page_number for _, c in kept] == [2, 3]
    assert [s for s, _ in kept] == [0.8, 0.7]
    assert n == 1


def test_drop_empty_text_removes_noise_only_chunks_and_keeps_raw_text():
    ranked = [(0.9, _chunk(1, STAMP_ONLY)), (0.8, _chunk(2)), (0.7, _chunk(3, "   "))]
    kept = es._drop_empty_text(ranked)
    assert [c.page_number for _, c in kept] == [2]
    assert kept[0][1].text == "Texto substantivo do estudo."  # not rewritten


def test_focal_filter_drops_instrument_chunks_when_no_product_is_exempt(monkeypatch):
    acao = SimpleNamespace(produtos_esperados=[SimpleNamespace(id="7a", scored=True)])
    monkeypatch.setattr(es, "GENRE_FILTER_ENABLED", True)
    monkeypatch.setattr(es, "_chunk_genres", lambda p: GENRES)
    monkeypatch.setattr(es, "get_ipmp_store", lambda: SimpleNamespace(acoes={7: acao}))
    monkeypatch.setattr(es, "get_genre_exemption_store", lambda: SimpleNamespace(produtos=lambda a: set()))
    chunks = [_chunk(1), _chunk(2)]
    assert [c.page_number for c in es.filter_focal_document(7, "P", chunks)] == [2]
    assert es.filter_focal_document(7, "P", [_chunk(1)]) is None
    other_only = [_chunk(2)]
    assert es.filter_focal_document(7, "P", other_only) is other_only



# --- retrieval.genre.policy, directly ---------------------------------------

from retrieval.genre import chunk_key, has_evidence_text, is_evidence_candidate, is_instrument_text


def test_policy_key_and_predicate():
    assert chunk_key(_chunk(3)) == ("doc.pdf", 3, 0)
    assert is_instrument_text(_chunk(1), GENRES)
    assert not is_instrument_text(_chunk(2), GENRES)
    assert not is_instrument_text(_chunk(3), GENRES)  # unknown -> OUTRO
    assert has_evidence_text(_chunk(2)) and not has_evidence_text(_chunk(2, STAMP_ONLY))
    assert [is_evidence_candidate(c, GENRES) for c in (_chunk(1), _chunk(2), _chunk(2, STAMP_ONLY), _chunk(3))] \
        == [False, True, False, True]


def test_the_three_places_share_the_one_predicate():
    assert es._natural_key is chunk_key and hybrid._natural_key is chunk_key
