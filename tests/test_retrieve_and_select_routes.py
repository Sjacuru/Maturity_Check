"""Characterization of the production retrieval route (assessment.service._retrieve_and_select).

Pins, for every route, the order of the calls (focal document -> focal genre
filter -> hybrid candidates -> gate), what is NOT called, the identity of what
is handed on, the returned triple and the progress events. Written before the
route choice moved into retrieval (retrieve_cascade_for_acao) and run
unchanged after it: the gate prompts and the ledger keys (ADR-0065, ADR-0067)
depend on this order and on these exact objects.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import assessment.service as service
import evaluation.evidence_selection as es
import retrieval.query.cascade as cascade
from assessment import progress
from retrieval.genre import INSTRUMENT
from retrieval.interfaces.contracts import RetrievedChunk

PROCESS = "P-ROUTES"


def _chunk(name: str = "doc.pdf", page: int = 1) -> RetrievedChunk:
    return RetrievedChunk(
        process_number=PROCESS, filename=name, page_number=page, chunk_index=0,
        char_offset=0, page_total=1, ocr_used=False, source_type="pdf", text="texto",
        cascade_step="filename_match", bm25_score=None, rank=None,
    )


class _Spies:
    def __init__(self, monkeypatch, *, focal, filtered="same", candidates=None, real_filter=False):
        self.calls: list[tuple] = []
        self.focal = focal
        self.filtered = focal if filtered == "same" else filtered
        self.candidates = {"1a": [(1.0, _chunk("c.pdf"))]} if candidates is None else candidates
        self.selection = SimpleNamespace(accepted=[_chunk("acc.pdf")], rejected=["rej"], product_reports=["rep"])
        for mod in (service, cascade):
            monkeypatch.setattr(mod, "retrieve_document_focused", self.document_focused, raising=False)
            monkeypatch.setattr(mod, "retrieve_hybrid_candidates_for_acao", self.hybrid, raising=False)
        if not real_filter:
            monkeypatch.setattr(service, "filter_focal_document", self.focal_filter)
        monkeypatch.setattr(service, "select_evidence", self.select)

    def document_focused(self, acao_id, process_number):
        self.calls.append(("focal", acao_id, process_number))
        return self.focal

    def focal_filter(self, acao_id, process_number, chunks):
        self.calls.append(("filter", acao_id, process_number, chunks))
        return self.filtered

    def hybrid(self, acao_id, process_number):
        self.calls.append(("hybrid", acao_id, process_number))
        return self.candidates

    def select(self, acao_id, process_number, candidates):
        self.calls.append(("select", acao_id, process_number, candidates))
        return self.selection


def _events():
    return [(e["stage"], e["message"], e["level"]) for e in progress.get_events(PROCESS)]


@pytest.fixture(autouse=True)
def _fresh_log():
    progress.start_run(PROCESS)


_START = ("recuperando_evidencias", "Ação 7: buscando documento focal reconhecido...", "info")
_FOCAL = ("selecionando_rota", "Ação 7: documento focal encontrado — usando correspondência "
          "direta (sem gate de relevância).", "info")
_INSTRUMENT = ("selecionando_rota", "Ação 7: documento focal é texto de instrumento — seguindo pela "
               "busca BM25 + vetorial com gate.", "info")
_HYBRID = ("selecionando_rota", "Ação 7: sem documento focal — usando busca BM25 + vetorial com gate.", "info")


def test_focal_document_accepted(monkeypatch):
    focal = [_chunk()]
    spies = _Spies(monkeypatch, focal=focal)
    result = service._retrieve_and_select(7, PROCESS)
    assert spies.calls == [("focal", 7, PROCESS), ("filter", 7, PROCESS, focal)]
    assert spies.calls[1][3] is focal
    assert result == (focal, [], [])
    assert result[0] is spies.filtered
    assert _events() == [_START, _FOCAL]


def test_focal_document_filtered_out_falls_through_to_the_gate(monkeypatch):
    focal = [_chunk()]
    spies = _Spies(monkeypatch, focal=focal, filtered=None)
    result = service._retrieve_and_select(7, PROCESS)
    assert spies.calls == [
        ("focal", 7, PROCESS), ("filter", 7, PROCESS, focal),
        ("hybrid", 7, PROCESS), ("select", 7, PROCESS, spies.candidates),
    ]
    assert spies.calls[3][3] is spies.candidates
    assert result == (spies.selection.accepted, ["rej"], ["rep"])
    assert _events() == [_START, _INSTRUMENT, _HYBRID]


def test_no_focal_document_skips_the_filter(monkeypatch):
    spies = _Spies(monkeypatch, focal=None)
    result = service._retrieve_and_select(7, PROCESS)
    assert spies.calls == [
        ("focal", 7, PROCESS), ("hybrid", 7, PROCESS), ("select", 7, PROCESS, spies.candidates),
    ]
    assert spies.calls[2][3] is spies.candidates
    assert result == (spies.selection.accepted, ["rej"], ["rep"])
    assert _events() == [_START, _HYBRID]


def test_empty_focal_document_stays_on_the_focal_route(monkeypatch):
    """Routes are told apart by `is None`, never by truthiness."""
    focal: list[RetrievedChunk] = []
    spies = _Spies(monkeypatch, focal=focal)
    result = service._retrieve_and_select(7, PROCESS)
    assert spies.calls == [("focal", 7, PROCESS), ("filter", 7, PROCESS, focal)]
    assert result == ([], [], [])
    assert _events() == [_START, _FOCAL]


def test_no_candidates_still_go_through_the_gate(monkeypatch):
    spies = _Spies(monkeypatch, focal=None, candidates={})
    service._retrieve_and_select(7, PROCESS)
    assert spies.calls == [("focal", 7, PROCESS), ("hybrid", 7, PROCESS), ("select", 7, PROCESS, {})]
    assert spies.calls[2][3] is spies.candidates


def test_real_focal_filter_still_reads_the_harness_switches(monkeypatch):
    """The production filter reads GENRE_FILTER_ENABLED, _chunk_genres and the
    stores from evidence_selection's namespace, which the battery harness
    swaps in memory; the route must still honour them."""
    focal = [_chunk()]
    spies = _Spies(monkeypatch, focal=focal, real_filter=True)
    monkeypatch.setattr(es, "GENRE_FILTER_ENABLED", True)
    monkeypatch.setattr(es, "_chunk_genres", lambda p: {("doc.pdf", 1, 0): INSTRUMENT})
    acao = SimpleNamespace(produtos_esperados=[SimpleNamespace(id="7a", scored=True)])
    monkeypatch.setattr(es, "get_ipmp_store", lambda: SimpleNamespace(acoes={7: acao}))
    monkeypatch.setattr(es, "get_genre_exemption_store", lambda: SimpleNamespace(produtos=lambda a: set()))
    service._retrieve_and_select(7, PROCESS)
    assert [c[0] for c in spies.calls] == ["focal", "hybrid", "select"]

    spies.calls.clear()
    monkeypatch.setattr(es, "GENRE_FILTER_ENABLED", False)
    result = service._retrieve_and_select(7, PROCESS)
    assert [c[0] for c in spies.calls] == ["focal"]
    assert result == (focal, [], [])


# --- retrieval.retrieve_cascade_for_acao, directly -------------------------


def _cascade(monkeypatch, *, focal, filtered="same", candidates=None):
    spies = _Spies(monkeypatch, focal=focal, filtered=filtered, candidates=candidates)
    result = cascade.retrieve_cascade_for_acao(7, PROCESS, focal_filter=spies.focal_filter)
    return spies, result


def test_cascade_focal_route(monkeypatch):
    focal = [_chunk()]
    spies, result = _cascade(monkeypatch, focal=focal)
    assert result.focal_chunks is spies.filtered
    assert (result.focal_discarded, result.candidates) == (False, {})
    assert [c[0] for c in spies.calls] == ["focal", "filter"]


def test_cascade_focal_discarded(monkeypatch):
    spies, result = _cascade(monkeypatch, focal=[_chunk()], filtered=None)
    assert result.focal_chunks is None and result.focal_discarded
    assert result.candidates is spies.candidates
    assert [c[0] for c in spies.calls] == ["focal", "filter", "hybrid"]


def test_cascade_without_focal_document(monkeypatch):
    spies, result = _cascade(monkeypatch, focal=None)
    assert result.focal_chunks is None and not result.focal_discarded
    assert result.candidates is spies.candidates
    assert [c[0] for c in spies.calls] == ["focal", "hybrid"]


def test_cascade_empty_focal_is_the_focal_route(monkeypatch):
    spies, result = _cascade(monkeypatch, focal=[])
    assert result.focal_chunks == [] and not result.focal_discarded
    assert [c[0] for c in spies.calls] == ["focal", "filter"]


def test_cascade_requires_the_focal_filter():
    with pytest.raises(TypeError):
        cascade.retrieve_cascade_for_acao(7, PROCESS)  # type: ignore[call-arg]
