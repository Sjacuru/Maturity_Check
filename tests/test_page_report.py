"""Page failures are visible and do not become permanent (ADR-0081).

extract_document returns its chunks with a report of the pages (failed, OCR,
empty); OCR unavailability is fatal for the document, checked by a preflight
before the first OCR; the service stores the failed pages with the
fingerprint, warns when they are lost and on every reuse, and extracts before
it deletes, so a document that cannot be extracted leaves the stored state as
it was.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

import assessment.service as service
import extraction.pdf as pdf
from assessment import configure as assessment_configure, init_db as assessment_init_db
from assessment import progress
from extraction import Chunk, ExtractedDocument, OcrUnavailableError, PageFailure, extract_document
from retrieval import configure as retrieval_configure
from retrieval.schema.ddl import init_db as retrieval_init_db

_IPMP_PDF = Path(__file__).parent.parent / "docs" / "IPMP TCU2026 - Indicador_percepcao_maturidade.pdf"


@pytest.fixture(autouse=True)
def _fresh_preflight():
    pdf._ensure_ocr_available.cache_clear()
    yield
    pdf._ensure_ocr_available.cache_clear()


def _no_tesseract(*a, **k):
    raise pdf.pytesseract.TesseractNotFoundError()


# --- the report ---------------------------------------------------------------

def test_report_of_a_clean_native_document():
    doc = extract_document(_IPMP_PDF)
    assert isinstance(doc, ExtractedDocument) and isinstance(doc, list)
    assert doc.page_total == 246 and len(doc) == 238
    assert doc.failed_pages == () and doc.ocr_pages == ()
    pages_with_chunks = {c.page_number for c in doc}
    assert set(doc.empty_pages) == set(range(1, 247)) - pages_with_chunks
    assert doc.empty_pages  # the IPMP PDF has pages without text


def test_a_failed_page_is_reported_and_the_rest_is_extracted(monkeypatch):
    original = pdf._extract_page

    def fail_page_2(page, filename, page_number, page_total):
        if page_number == 2:
            raise ValueError("pagina corrompida")
        return original(page, filename, page_number, page_total)

    monkeypatch.setattr(pdf, "_extract_page", fail_page_2)
    doc = extract_document(_IPMP_PDF)
    assert doc.failed_pages == (PageFailure(2, "ValueError: pagina corrompida"),)
    assert 2 not in doc.empty_pages and all(c.page_number != 2 for c in doc)


# --- the OCR preflight ----------------------------------------------------------

def test_missing_tesseract_does_not_matter_when_no_page_needs_ocr(monkeypatch):
    """The preflight runs only before an OCR. (The IPMP PDF itself sends 8 pages
    to OCR -- 32, 48, 196, 204, 212, 218, 224, 226 -- which give no text.)"""
    monkeypatch.setattr(pdf.pytesseract, "get_languages", _no_tesseract)
    monkeypatch.setattr(pdf, "_needs_ocr", lambda page: False)
    doc = extract_document(_IPMP_PDF)  # no OcrUnavailableError: the preflight never ran
    assert doc.failed_pages == () and doc.ocr_pages == ()


def test_missing_tesseract_is_fatal_when_a_page_needs_ocr(monkeypatch):
    monkeypatch.setattr(pdf.pytesseract, "get_languages", _no_tesseract)
    monkeypatch.setattr(pdf, "_needs_ocr", lambda page: True)
    with pytest.raises(OcrUnavailableError, match="Tesseract indisponível"):
        extract_document(_IPMP_PDF)


def test_missing_language_data_is_fatal(monkeypatch):
    monkeypatch.setattr(pdf.pytesseract, "get_languages", lambda config="": ["eng", "osd"])
    with pytest.raises(OcrUnavailableError, match="por"):
        pdf._ensure_ocr_available()


def test_a_failed_preflight_is_retried_and_a_success_is_remembered(monkeypatch):
    calls = []

    def languages(config=""):
        calls.append(1)
        if len(calls) == 1:
            raise pdf.pytesseract.TesseractNotFoundError()
        return ["por", "eng"]

    monkeypatch.setattr(pdf.pytesseract, "get_languages", languages)
    with pytest.raises(OcrUnavailableError):
        pdf._ensure_ocr_available()
    pdf._ensure_ocr_available()
    pdf._ensure_ocr_available()
    assert len(calls) == 2


# --- the service ----------------------------------------------------------------

@pytest.fixture
def db(tmp_path):
    path = tmp_path / "app.db"
    retrieval_configure(path)
    retrieval_init_db(path)
    assessment_configure(path)
    assessment_init_db(path)
    progress.start_run("P")
    return path


def _chunk(page: int) -> Chunk:
    return Chunk(filename="a.pdf", page_number=page, chunk_index=0, char_offset=0, text=f"estudo {page}",
                 text_length=8, page_total=3, ocr_used=False, source_type="text")


def _warnings():
    return [e["message"] for e in progress.get_events("P") if e["level"] == "warning"]


def _stored_chunks(path):
    con = sqlite3.connect(str(path))
    try:
        return con.execute("SELECT page_number FROM chunks WHERE process_number='P' ORDER BY 1").fetchall()
    finally:
        con.close()


def test_failed_pages_are_stored_and_said_when_lost_and_on_every_reuse(db, tmp_path, monkeypatch):
    pdf_file = tmp_path / "a.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 stand-in")
    doc = ExtractedDocument([_chunk(1), _chunk(3)], page_total=3,
                            failed_pages=(PageFailure(2, "ValueError: x"),))
    monkeypatch.setattr(service, "extract_document", lambda p: doc)
    assert service._process_file(db, "P", pdf_file) == "new"
    assert service._get_stored_failed_pages(db, "P", "a.pdf") == [{"page_number": 2, "error": "ValueError: x"}]
    assert len(_warnings()) == 1 and "páginas 2" in _warnings()[0]

    monkeypatch.setattr(service, "extract_document", lambda p: pytest.fail("must not re-extract"))
    assert service._process_file(db, "P", pdf_file) == "reused"
    assert len(_warnings()) == 2 and "extração guardada" in _warnings()[1]


def test_a_clean_extraction_stores_an_empty_list_and_says_nothing(db, tmp_path, monkeypatch):
    pdf_file = tmp_path / "a.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 stand-in")
    monkeypatch.setattr(service, "extract_document", lambda p: ExtractedDocument([_chunk(1)], page_total=1))
    service._process_file(db, "P", pdf_file)
    con = sqlite3.connect(str(db))
    assert con.execute("SELECT failed_pages FROM document_fingerprints").fetchone()[0] == "[]"
    con.close()
    assert _warnings() == []


def test_ocr_unavailable_leaves_the_stored_file_as_it_was(db, tmp_path, monkeypatch):
    """A changed file whose new version cannot be extracted keeps its old chunks
    and old fingerprint: the next upload tries again."""
    pdf_file = tmp_path / "a.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 v1")
    monkeypatch.setattr(service, "extract_document", lambda p: ExtractedDocument([_chunk(1)], page_total=1))
    service._process_file(db, "P", pdf_file)
    old_sha = service._get_stored_fingerprint(db, "P", "a.pdf")

    pdf_file.write_bytes(b"%PDF-1.4 v2")

    def unavailable(p):
        raise OcrUnavailableError("Tesseract indisponível")

    monkeypatch.setattr(service, "extract_document", unavailable)
    with pytest.raises(OcrUnavailableError):
        service._process_file(db, "P", pdf_file)
    assert _stored_chunks(db) == [(1,)]
    assert service._get_stored_fingerprint(db, "P", "a.pdf") == old_sha


def test_init_db_adds_failed_pages_to_an_old_table(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(str(path))
    con.execute("CREATE TABLE document_fingerprints (process_number TEXT NOT NULL, filename TEXT NOT NULL, "
                "sha256 TEXT NOT NULL, indexed_at TEXT NOT NULL, PRIMARY KEY (process_number, filename))")
    con.execute("INSERT INTO document_fingerprints VALUES ('P', 'a.pdf', 'abc', '2026-08-14')")
    con.commit()
    con.close()
    assessment_init_db(path)
    con = sqlite3.connect(str(path))
    assert con.execute("SELECT extraction_version, failed_pages FROM document_fingerprints").fetchall() == [(None, None)]
    con.close()  # NULL means unknown; "[]" means extracted with no failure
