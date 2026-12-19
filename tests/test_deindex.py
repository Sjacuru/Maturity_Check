"""Removing indexed chunks: per file (re-upload of a changed file) and per
process (forced re-upload). Both delete the retrieval-owned `chunks` rows and
their `chunks_fts` shadow rows (a content table: the shadow rows go by rowid).

The characterization tests were written before the two copies in the
assessment module moved onto retrieval.deindex, and run unchanged after it.
"""

from __future__ import annotations

import sqlite3

import pytest

import assessment.api.routes as routes
import assessment.service as service
from assessment import configure as assessment_configure, init_db as assessment_init_db
from extraction import Chunk
from retrieval import configure as retrieval_configure, index
from retrieval.schema.ddl import init_db as retrieval_init_db


def _chunk(filename: str, page: int, text: str) -> Chunk:
    return Chunk(filename=filename, page_number=page, chunk_index=0, char_offset=0, text=text,
                 text_length=len(text), page_total=3, ocr_used=False, source_type="text")


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "app.db"
    retrieval_configure(path)
    retrieval_init_db(path)
    assessment_configure(path)
    assessment_init_db(path)
    index("P", [_chunk("a.pdf", 1, "concessao rodoviaria alfa"), _chunk("a.pdf", 2, "estudo alfa beta")])
    index("P", [_chunk("b.pdf", 1, "estudo beta gama")])
    index("Q", [_chunk("a.pdf", 1, "estudo alfa outro processo")])
    for proc, name in (("P", "a.pdf"), ("P", "b.pdf"), ("Q", "a.pdf")):
        service._upsert_fingerprint(path, proc, name, "sha-" + proc + name)
    return path


def _state(path):
    con = sqlite3.connect(str(path))
    try:
        # rank=1 checks the index against the content table: raises when a chunk
        # was deleted and its shadow row was not (the plain form does not).
        con.execute("INSERT INTO chunks_fts(chunks_fts, rank) VALUES('integrity-check', 1)")
        fts_ids = [r[0] for r in con.execute(
            "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH 'estudo' ORDER BY rowid")]
        content_ids = [r[0] for r in con.execute(
            "SELECT id FROM chunks WHERE text LIKE '%estudo%' ORDER BY id")]
        assert fts_ids == content_ids  # no orphan rowid left in the index
        chunks = con.execute(
            "SELECT process_number, filename, page_number FROM chunks ORDER BY 1, 2, 3").fetchall()
        hits = con.execute(
            "SELECT c.process_number, c.filename, c.page_number FROM chunks_fts "
            "JOIN chunks c ON c.id = chunks_fts.rowid WHERE chunks_fts MATCH 'estudo' ORDER BY 1, 2, 3"
        ).fetchall()
        prints = con.execute(
            "SELECT process_number, filename FROM document_fingerprints ORDER BY 1, 2").fetchall()
        return chunks, hits, prints
    finally:
        con.close()


def test_delete_chunks_for_one_file(db):
    service._delete_chunks_for_file(db, "P", "a.pdf")
    chunks, hits, prints = _state(db)
    assert chunks == [("P", "b.pdf", 1), ("Q", "a.pdf", 1)]
    assert hits == [("P", "b.pdf", 1), ("Q", "a.pdf", 1)]
    assert prints == [("P", "a.pdf"), ("P", "b.pdf"), ("Q", "a.pdf")]  # fingerprints are not touched here


def test_delete_chunks_for_a_file_that_is_not_indexed(db):
    before = _state(db)
    service._delete_chunks_for_file(db, "P", "z.pdf")
    assert _state(db) == before


def test_the_state_check_sees_an_orphan_shadow_row(db):
    """Guard on the guard: deleting a chunk without its shadow row must fail _state."""
    con = sqlite3.connect(str(db))
    con.execute("DELETE FROM chunks WHERE process_number = 'P' AND filename = 'b.pdf'")
    con.commit()
    con.close()
    with pytest.raises((sqlite3.DatabaseError, AssertionError)):
        _state(db)


def test_force_delete_wipes_one_process(db, monkeypatch):
    invalidated = []
    import retrieval
    monkeypatch.setattr(retrieval, "invalidate_vector_index", lambda p: invalidated.append(("vector", p)))
    monkeypatch.setattr(retrieval, "invalidate_document_index", lambda p: invalidated.append(("document", p)))
    routes._force_delete(db, "P")
    chunks, hits, prints = _state(db)
    assert chunks == [("Q", "a.pdf", 1)]
    assert hits == [("Q", "a.pdf", 1)]
    assert prints == [("Q", "a.pdf")]
    assert invalidated == [("vector", "P"), ("document", "P")]


# --- retrieval.deindex, directly --------------------------------------------

from retrieval import deindex


def test_deindex_one_file_and_one_process(db):
    con = sqlite3.connect(str(db))
    deindex(con, "P", "a.pdf")
    con.commit()
    con.close()
    assert _state(db)[0] == [("P", "b.pdf", 1), ("Q", "a.pdf", 1)]
    con = sqlite3.connect(str(db))
    deindex(con, "P")
    con.commit()
    con.close()
    assert _state(db)[0] == [("Q", "a.pdf", 1)]


def test_deindex_does_not_commit_so_the_caller_keeps_one_transaction(db):
    before = _state(db)
    con = sqlite3.connect(str(db))
    deindex(con, "P")
    con.rollback()
    con.close()
    assert _state(db) == before
