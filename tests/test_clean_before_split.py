"""The page is cleaned once, before it is split and indexed (ADR-0082).

The chunks carry the cleaned text; the split sees only it, so the noise no
longer decides where a page is cut; a page that is only noise gives no chunk;
the raw text of every page is kept for the auditor in raw_pages, read by
nothing in the pipeline.
"""

from __future__ import annotations

import sqlite3

import assessment.service as service
from assessment import configure as assessment_configure, init_db as assessment_init_db
from assessment import progress
from extraction import Chunk, ExtractedDocument
from extraction.pdf import _PAGE_CHUNK_MAX_CHARS, _extract_page
from retrieval import configure as retrieval_configure
from retrieval.schema.ddl import init_db as retrieval_init_db

_STAMP = (
    "Assinado com senha por FULANO DE TAL - 24/05/2024 às 10:11:12.\n"
    "Documento Nº: 6220934-6610 - consulta à autenticidade em "
    "https://acesso.processo.rio/sigaex/public/app/autenticar?n=6220934-6610\n"
)
_WATERMARK = "p\nr\no\nc\ne\ns\ns\no\n.\nr\ni\no\nSMG040\n"


class _Page:
    """A digital page (no images, so no OCR) with the given text."""

    class rect:
        height = 842.0
        width = 595.0

    def __init__(self, text):
        self._text = text

    def get_text(self, mode="text"):
        return [] if mode == "words" else self._text

    def get_images(self, full=False):
        return []


def test_noise_does_not_decide_the_split_and_the_raw_text_is_kept():
    prose = ("Estudo de viabilidade da concessão. " * 80).strip()  # under the limit alone
    raw = prose + "\n" + _STAMP + _WATERMARK
    assert len(prose) <= _PAGE_CHUNK_MAX_CHARS < len(raw)

    chunks = _extract_page(_Page(raw), "a.pdf", page_number=1, page_total=1)

    assert [c.text for c in chunks] == [prose]  # one chunk, no noise in it
    assert chunks[0].text_length == len(prose)
    assert chunks.raw_text == raw.strip()


def test_a_page_of_noise_only_gives_no_chunk_but_keeps_its_raw_text():
    chunks = _extract_page(_Page(_STAMP + _WATERMARK), "a.pdf", page_number=1, page_total=1)
    assert chunks == [] and chunks.raw_text == (_STAMP + _WATERMARK).strip()


def test_the_service_stores_the_raw_pages_and_replaces_them(tmp_path, monkeypatch):
    db = tmp_path / "app.db"
    retrieval_configure(db)
    retrieval_init_db(db)
    assessment_configure(db)
    assessment_init_db(db)
    progress.start_run("P")
    pdf_file = tmp_path / "a.pdf"
    chunk = Chunk(filename="a.pdf", page_number=1, chunk_index=0, char_offset=0, text="estudo",
                  text_length=6, page_total=2, ocr_used=False, source_type="text")

    def stored():
        con = sqlite3.connect(str(db))
        try:
            return con.execute("SELECT page_number, text FROM raw_pages WHERE process_number='P' "
                               "AND filename='a.pdf' ORDER BY 1").fetchall()
        finally:
            con.close()

    pdf_file.write_bytes(b"%PDF-1.4 v1")
    monkeypatch.setattr(service, "extract_document", lambda p: ExtractedDocument(
        [chunk], page_total=2, raw_pages={1: "estudo\n" + _STAMP, 2: _STAMP}))
    service._process_file(db, "P", pdf_file)
    assert stored() == [(1, "estudo\n" + _STAMP), (2, _STAMP)]

    pdf_file.write_bytes(b"%PDF-1.4 v2")
    monkeypatch.setattr(service, "extract_document", lambda p: ExtractedDocument(
        [chunk], page_total=1, raw_pages={1: "estudo"}))
    service._process_file(db, "P", pdf_file)
    assert stored() == [(1, "estudo")]  # the old file's pages are gone
