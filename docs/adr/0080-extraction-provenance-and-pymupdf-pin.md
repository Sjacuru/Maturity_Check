# Extraction provenance and the PyMuPDF pin

**Status:** accepted (2026-12-19)

Nothing recorded which extractor produced the stored chunks, and `pyproject.toml` accepted any `pymupdf>=1.24`. On 2026-12-19 the stored case (SMG-040, 1,429 chunks per process) re-extracted byte for byte only under PyMuPDF 1.26.5 (MuPDF 1.26.10), the version in the `rel_voto` environment; the base Anaconda `python` on PATH had 1.28.2, which gave 6 of the 1,001 chunks of `SMG-040_101607_2024_2.pdf` (pages 134, 477, 479, 480, 591, 767) different whitespace. The words were the same, but the text after `strip_extraction_noise` changed too, and with it the gate ledger keys of those chunks. A `force=true` re-upload or the second case document would have been extracted by a different extractor with no warning. The user decided on 2026-12-19: "Execute o candidato 1 com pymupdf 1.26.5".

## Decision

- **Pin `pymupdf==1.26.5`**, the version that reproduces the corpus every measurement (C17, C18, the ledger, the stored evaluations) was made on. The base environment was moved from 1.28.2 to 1.26.5 the same day; after it, the `python` on PATH re-extracts all 1,429 chunks with 0 differences in every field, the 6 OCR chunks included. The IPMP PDF gives the same golden on Python 3.11 and 3.13, so the cause was the library, not the interpreter.
- **`extraction.extraction_version()`** names what produces chunks: `EXTRACTION_RULES_VERSION` (bumped by hand on any change to `src/extraction/pdf.py`'s behaviour), the PyMuPDF and MuPDF versions, the Tesseract version and the OCR language.
- **The version is stored with the fingerprint** (`document_fingerprints.extraction_version`). A reused file whose recorded version differs from the current one raises a progress warning; its chunks are kept, never re-extracted, because re-extracting would change what the case's measurements were made on. Rows indexed before this ADR stay NULL ("unknown"): they are never stamped with today's version, which may not be the one that produced them.
- **A golden test** fixes every field of every chunk `extract_document` gives for the committed IPMP PDF (238 chunks, native text only). A library or rules change turns it red.
- **`extraction.noise.NOISE_RULES_VERSION`** and `retrieval.genre.index.NOISE_RULES_VERSION_BUILT_FOR`: a test fails when the noise rules change without the genre index being bumped with them. `GENRE_RULES_VERSION` keeps its value, so the stored document index is not rebuilt.
- `src/extraction/pdf.py` imports `pymupdf`, no longer the deprecated `fitz` alias (same library, same behaviour).

## Considered Options

- **Pin 1.28.2, the version then on PATH** — rejected: it does not reproduce the stored chunks, so the pin would have fixed a version no measurement was made with. Moving to 1.28.x stays a measured step of the extraction phase, together with a re-extraction and a new baseline.
- **Stamp the existing fingerprint rows** — rejected: the producing version is inferred (installation dates), not recorded.
- **Re-extract on drift** — rejected: silently invalidates every measurement of the case.

## Consequences

- Upgrading PyMuPDF is now a decision, not an accident: change the pin, re-record the golden, bump `EXTRACTION_RULES_VERSION` if the code changes, and expect the drift warning on every stored case.
- The golden covers the native-text path only; the OCR path is pinned by the recorded Tesseract version and by the slow OCR tests.
- Errata: ADR-0012, ADR-0013, DAN-0001 and the Module 2 PRD still named `unstructured[pdf]`; the extraction moved to PyMuPDF and pytesseract on 2026-07-15 (`2fe0b92`) without an ADR. Each now carries a dated note.
