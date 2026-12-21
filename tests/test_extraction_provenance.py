"""Extraction provenance (ADR-0080): what produced the stored chunks.

The stored case (SMG-040) re-extracts byte for byte only under PyMuPDF 1.26.5;
1.28.2 gives 6 of its 1,001 chunks of _2.pdf different whitespace. These tests
pin the library, fix the exact output of extract_document on a committed PDF,
tie the noise rules to the genre index, and check that the version is stored
with the fingerprint and that a drift is reported without re-extracting.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path

import pymupdf
import pytest

import assessment.service as service
from assessment import configure as assessment_configure, init_db as assessment_init_db
from assessment import progress
from extraction import (
    EXTRACTION_RULES_VERSION,
    NOISE_RULES_VERSION,
    Chunk,
    extract_document,
    extraction_version,
)
from retrieval import configure as retrieval_configure
from retrieval.genre import index as genre_index
from retrieval.schema.ddl import init_db as retrieval_init_db

_ROOT = Path(__file__).parent.parent
_IPMP_PDF = _ROOT / "docs" / "IPMP TCU2026 - Indicador_percepcao_maturidade.pdf"
_PINNED = "1.26.5"
# sha256 of every field of every chunk extract_document gives for the IPMP PDF
# under PyMuPDF 1.26.5 (MuPDF 1.26.10); identical on Python 3.11 and 3.13.
_IPMP_GOLDEN = "6d2f44345886c9742949a7ae03478890f1689979c8873a255a7e64cb58cd3818"


def test_pymupdf_is_the_pinned_version():
    assert pymupdf.VersionBind == _PINNED
    pyproject = (_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'"pymupdf=={_PINNED}"' in pyproject


def test_extract_document_output_is_fixed_on_the_ipmp_pdf():
    """Native-text path only (no page of this PDF needs OCR). A change of the
    library or of the extraction rules turns this red: bump
    EXTRACTION_RULES_VERSION and record the new golden deliberately."""
    chunks = extract_document(_IPMP_PDF)
    rows = [[c.filename, c.page_number, c.chunk_index, c.char_offset, c.text_length, c.page_total,
             c.ocr_used, c.source_type, c.text] for c in chunks]
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    assert (len(chunks), digest) == (238, _IPMP_GOLDEN)


def test_extraction_version_names_rules_library_and_ocr():
    """The noise rules are named too: they decide the chunks' text (ADR-0082)."""
    v = extraction_version()
    assert v.startswith(f"rules={EXTRACTION_RULES_VERSION};noise={NOISE_RULES_VERSION};"
                        f"pymupdf={_PINNED};mupdf=")
    assert re.search(r";tesseract=[^;]+;ocr_lang=por\+eng$", v)
    assert extraction_version() is v  # read once per process


def test_genre_index_was_built_for_the_current_noise_rules():
    """Changing extraction.noise changes the text the genre classifier reads:
    bump GENRE_RULES_VERSION and NOISE_RULES_VERSION_BUILT_FOR with it."""
    assert genre_index.NOISE_RULES_VERSION_BUILT_FOR == NOISE_RULES_VERSION


# --- the version stored with the fingerprint ---------------------------------

@pytest.fixture
def db(tmp_path):
    path = tmp_path / "app.db"
    retrieval_configure(path)
    retrieval_init_db(path)
    assessment_configure(path)
    assessment_init_db(path)
    progress.start_run("P")
    return path


def _events():
    return [(e["stage"], e["level"]) for e in progress.get_events("P")]


def test_init_db_adds_the_column_to_an_old_table_and_leaves_old_rows_unknown(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(str(path))
    con.execute("CREATE TABLE document_fingerprints (process_number TEXT NOT NULL, filename TEXT NOT NULL, "
                "sha256 TEXT NOT NULL, indexed_at TEXT NOT NULL, PRIMARY KEY (process_number, filename))")
    con.execute("INSERT INTO document_fingerprints VALUES ('P', 'a.pdf', 'abc', '2026-08-14')")
    con.commit()
    con.close()
    assessment_init_db(path)
    assessment_init_db(path)  # idempotent
    con = sqlite3.connect(str(path))
    assert con.execute("SELECT sha256, extraction_version FROM document_fingerprints").fetchall() == [("abc", None)]
    con.close()


def test_a_new_file_is_indexed_with_the_current_version(db, tmp_path, monkeypatch):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4 stand-in")
    chunk = Chunk(filename="a.pdf", page_number=1, chunk_index=0, char_offset=0, text="estudo",
                  text_length=6, page_total=1, ocr_used=False, source_type="text")
    monkeypatch.setattr(service, "extract_document", lambda p: [chunk])
    monkeypatch.setattr(service, "extraction_version", lambda: "rules=X;pymupdf=Y")
    assert service._process_file(db, "P", pdf) == "new"
    assert service._get_stored_extraction_version(db, "P", "a.pdf") == "rules=X;pymupdf=Y"


@pytest.mark.parametrize("stored, current, warned", [
    (None, "v2", False),   # indexed before ADR-0080: unknown, not a drift
    ("v2", "v2", False),
    ("v1", "v2", True),
])
def test_reuse_warns_only_on_a_recorded_drift_and_never_re_extracts(db, tmp_path, monkeypatch, stored, current, warned):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4 stand-in")
    service._upsert_fingerprint(db, "P", "a.pdf", service._compute_sha256(pdf), stored)
    monkeypatch.setattr(service, "extraction_version", lambda: current)
    monkeypatch.setattr(service, "extract_document", lambda p: pytest.fail("must not re-extract"))
    assert service._process_file(db, "P", pdf) == "reused"
    assert (("documentos_disponiveis", "warning") in _events()) is warned
    assert service._get_stored_extraction_version(db, "P", "a.pdf") == stored  # never restamped
