# Clean the page once, before it is split and indexed

**Status:** accepted (2026-12-21); amends ADR-0028 and ADR-0050 (where the cleaning happens), measured as cycle 19

Until now `strip_extraction_noise` ran only downstream (evidence selection, genre classification), on chunks that kept the noise: the letterhead, the electronic-process system's signature stamps and validation URLs, the vertical watermark. On SMG-040 that noise was 22.1 % of the indexed text. It decided the split (29 of the 32 pages split at 3,000 characters were long only because of it, leaving 23 empty tails), it entered the BM25 and vector indexes, and it forced the "cut" rules of the stripper to exist. Candidate 4 of the Module 2 architecture review proposed cleaning once, at extraction. On 2026-12-19 the user had both versions measured on copies ("Execute a medição do candidato 4 numa cópia"): the minimal version (split by the cleaned length) was nearly inert, and the deep one changed the examined pools of 43 of 46 Ações. The deep version then ran as C19, ten full processes on a copy (`HISTORICO.md`, 102nd pass). On 2026-12-21 the user confirmed the two readings left open by C19 and adopted it: "Confirmo as leituras e aprovo a adoção da versão profunda".

## Decision

- **`extract_document` cleans each page with `strip_extraction_noise`, then splits the cleaned text.** The chunks carry only cleaned text, so the split, the FTS, the embedder, the document index and the gate all read the same text. A page that is only noise gives no chunk and is reported in `empty_pages` (six such pages in SMG-040).
- **The raw text is kept for the auditor.** The PDF is discarded after extraction (ADR-0028), and the stamps carry the signer, the date and the document number. `ExtractedDocument.raw_pages` holds each page's text before the cleaning, and the service stores it in the `raw_pages` table (process, file, page), replaced with the file and deleted by a forced re-assessment. Nothing in retrieval or evaluation reads it: it is not in the FTS, the vector index or the document index.
- **The consumers keep their own stripping**, as C19 measured them. On the 1,394 cleaned chunks it still changes 3 chunks: second chunks of split pages, where an anchored rule meets the start of the chunk. Removing those calls would be a separate change.
- **Provenance.** `EXTRACTION_RULES_VERSION` is now `2026-12-21.1`, and `extraction_version()` names `NOISE_RULES_VERSION` too, since a noise rule now changes the chunks. The IPMP golden (ADR-0080) did not move: that PDF carries none of this noise.
- **Equivalence with the measurement: same chunks, 160 of 164 pools.**
  - **Chunks.** Extracting the three case PDFs with this code gives exactly the 1,394 chunks of the C19 copy, every field byte for byte.
  - **How the stored processes were re-extracted.** A helper called the steps of the forced `/assess`, `_force_delete` and then `_process_file`, without the route.
  - **The C19 database was hybrid.** In the C19 copy only the harness process (`SMG-040_101607_2024`) had been cleaned; `040_101607_2024` kept its 1,429 raw chunks.
  - **BM25 is shared across processes.** It is FTS5's rank over the whole `chunks_fts` table and is filtered by process afterwards, so its statistics count every process in the database.
  - **Three states, measured with a stub gate that rejects everything:**

    | State | Examined pools equal to the measurement |
    |---|---|
    | C19 copy | 164 of 164 |
    | Harness process clean, `040` raw | 164 of 164 |
    | Both processes clean (the stored state) | 160 of 164 |

  - **The four pools that move.** Each changes at its edge: one page swapped for 22.2b and for 25d, the order of the same pages for 23.4, and one page more for 45 (`_2` p.171).
  - **Consequence for the baseline.** C19 is the baseline of this extraction except for those four products, which it does not cover exactly. The user kept C19 as the baseline with that caveat (2026-12-21).

## C19 against C18 (the baseline it replaces)

- **Constancy:** 44 of 46 Ações with the same points in at least 9 of 10 processes (C18: 39). Below 9: Ações 10 and 37, both from the documented residue.
- **Nota:** median 0.120 (C18: 0.127). All five dimensions were within the margin in 10 of 10 processes (C18: Estratégica in 7 of 10).
- **Readings confirmed by the user:**
  - Ação 10: 1 → 0. The credit of 10a is DEBATÍVEL, because the passage carries the CAPEX of one option, with no O&M and no comparison of options.
  - Ação 32: the known false credit moved from 32a to 32b (`_2` p.901) and is now constant (10/10). It is recorded as residue.
- **Gains:**
  - Ação 2 = 1 and Ação 3 = 3, in 10/10.
  - Ação 23 lost its false 3s.
  - Ação 35's debated credit is gone.
- **Cost:**
  - Several pages that were ALVO in C18 left the retrieval lanes: the edital justification (`_1` p.2/3/140), the ETP (`_2` p.156/157/165) and others.
  - The points held on other pages, some equivalent (the TR justification), some debatable.
  - 4a, 15a, 23.1 and 23.3 were credited less often.
  - On another case those replacements may not exist.

## Considered Options

- **Minimal version: split the raw text only when the cleaned page exceeds 3,000 characters.** Rejected. It only merges the 29 noise-split pages; the indexes keep the noise. It was measured nearly inert (159 of 164 pools identical).
- **Keep the noise in the stored chunk and add a cleaned field next to it.** Rejected. Once the split runs on cleaned text, a raw text per chunk is not defined; the raw text is per page.
- **Store no raw text.** Rejected. It is the only trace of who signed which page once the PDF is gone.

## Consequences

- C17/C18 are no longer comparable with runs on this extraction. C19 is the baseline, with the four products above as the exception (Ações 22, 23, 25 and 45).
- A change of a noise rule now changes the chunks, the indexes and the stored extraction version. A stored case keeps its chunks and the drift warning of ADR-0080 names the difference.
- The re-extraction deleted the 46 stored evaluations of `040_101607_2024`; a new `/assess` writes them again. The gate ledger (ADR-0067) was kept: a page whose cleaned text did not change asks the same question and gets its recorded verdict; the others are judged anew.
