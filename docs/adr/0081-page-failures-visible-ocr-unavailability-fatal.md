# Page failures are visible; OCR unavailability is fatal for the document

**Status:** accepted (2026-12-19); amends ADR-0012 and ADR-0013

ADR-0012 made a page failure non-fatal with a structured log entry. In practice the log was the only trace: `extract_document` returned the chunks of the pages that worked, `_process_file` stored the fingerprint, and the next upload of the same file was "reused", so the lost pages never came back and the auditor never saw a sign. The worst case is the OCR engine being unreachable (Tesseract off the PATH, a wrong `TESSERACT_CMD`, missing `por` data): every scanned page fails, one by one, silently. On the stored case that would have dropped page 10 of `SMG-040_101607_2024_3.pdf` and five pages of `_2.pdf`. On 2026-12-19 the user opened the Module 2 phase with this change: "Execute o candidato 2 com preflight do Tesseract e relatório de páginas".

## Decision

- **OCR preflight, fatal for the document.** Before the first OCR of the process, `_ensure_ocr_available()` checks that Tesseract answers and has the `por` and `eng` data. If not, `OcrUnavailableError` stops the extraction of the document; it is not swallowed as a page failure. A success is remembered for the process, a failure is not. A document with no page that needs OCR never runs the preflight, so a machine without Tesseract still extracts digital PDFs.
- **Page report.** `extract_document` returns an `ExtractedDocument`: still a `list[Chunk]` (ADR-0013 holds for every caller), with `page_total`, `failed_pages` (page number and error), `ocr_pages` (pages whose text came from OCR) and `empty_pages` (pages with no text, an OCR that read nothing included). Other page failures stay non-fatal (ADR-0012), now reported.
- **The failed pages are stored with the fingerprint** (`document_fingerprints.failed_pages`, JSON; NULL for rows indexed before this ADR, `[]` for a clean extraction). A progress warning names them when they are lost and again on every reuse, until the file is re-uploaded with forced replacement.
- **Extract before deleting.** `_process_file` extracts the new version of a file before it deletes the stored chunks, so a document that cannot be extracted leaves the stored chunks and fingerprint as they were, and the next upload tries again.

## Considered Options

- **Do not store the fingerprint when a page failed** — rejected: heals itself once the cause is fixed, but a page that always fails would re-extract and re-index the file (and invalidate the vector index) on every upload. The preflight covers the cause that matters most; the rest is recorded and said.
- **A separate `extract_document_with_report`** — rejected: about 45 test patches of `assessment.service.extract_document` would have silently stopped applying.

## Consequences

- The chunks do not change: the stored case re-extracts to the same 1,429 chunks.
- The IPMP PDF sends 8 pages to OCR (32, 48, 196, 204, 212, 218, 224, 226), which read no text. Its extraction, and so the fast tests that extract it, now need a reachable Tesseract; before, those pages failed silently when it was missing.
