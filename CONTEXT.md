# PPP Maturity Check System — Domain Context

A system that evaluates Brazilian public procurement (PPP) case documents against the IPMP framework, producing a 0/1/3 maturity score for each of 46 actions across 5 dimensions, validated by a human auditor.

---

## Language

### Evaluation Domain

**Ação**: One of 46 numbered evaluation units in the IPMP framework, each representing a planning quality criterion to be assessed against case documents.
_Avoid_: step, item, criterion, check, action (use the Portuguese term)

**Dimensão**: One of 5 analytical groupings of Ações in the M5D (Modelo de Cinco Dimensões) framework IPMP adapts from the British Five Case Model: Estratégica, Econômica, Comercial, Financeira, Gerencial. Source: IPMP Guide §2.2. Orthogonal to **Fase** — every Ação belongs to exactly one Dimensão and exactly one Fase.
_Avoid_: category, dimension, area, group; the incorrect list (Técnica, Ambiental e Social, Jurídica e Regulatória) that appeared here before 2026-08-21 — never verified against the source PDF

**Fase**: One of 3 sequential stages of the investment-structuring lifecycle that IPMP's 46 Ações are organized into, as chapter 4 of the Guide groups them: Ações 1-20 (estudo das alternativas), Ações 21-37 (aprimoramento da alternativa escolhida), Ações 38-46 (consulta pública, revisões e atualizações). The M5D flowcharts (Figuras 3-5) draw their Inicial, Intermediária and Final phases with other boundaries (1-16, 17-38, 39-46), each closed by **Pontos de Transição**; the `fase` field follows chapter 4. Source: IPMP Guide §4, Figuras 3-5.
_Avoid_: stage, step, phase (use the Portuguese term), sprint

**Ponto de Transição**: A structural marker the IPMP Guide's own flowcharts (Figuras 3-5) place on 5 specific Ações (16, 37, 38, 45, 46) that close a flowchart phase, right after the step "Obtenha aprovações necessárias": 16 closes the initial phase, 37 and 38 the intermediate one, 45 and 46 the final one — not a sixth Dimensão. Marks an approval/gating checkpoint, not a content theme. Carried by the `ponto_transicao` field, which the **Nota iPMP** groups (ADR-0075).
_Avoid_: transition dimension, sixth dimension, gate (unqualified)

**Maturity Score**: The 0/1/3 integer assigned to an Ação after LLM evaluation against the IPMP rubric and scored examples, validated by the Auditor.
_Avoid_: grade, rating, result, mark

**Nota iPMP**: The IPMP's percentual de atendimento for one **Case**, between 0 and 1: the points counted over three times the Ações counted (138 for all 46). Each Ação gives its **Final Score** when reviewed, else its proposed **Maturity Score**, with `no_evidence_found` counting 0; an Ação the Auditor marked **Não Aplicável** leaves the count; an Ação without a score is left out and the nota is marked partial. Also reported per **Dimensão**, per **Fase** and over the **Pontos de Transição**, and read against the Guide's two limits, 0.2 and 0.8. Computed on read, never stored (ADR-0075). The interface shows it as the percentual de aderência (the nota times 100, one decimal: 0.114 reads 11,4%).
_Avoid_: maturity score (that is one Ação's 0/1/3), total score, grade, index

**Auditor**: The human reviewer who validates the system's proposed Maturity Score and retrieved evidence for each Ação before the score is accepted.
_Avoid_: user, reviewer, operator, evaluator

**Case**: A PPP procurement business process submitted for evaluation, identified by its `process_number`. Composed of one or more Document Artifacts. May have a `contract_number` if a contract was signed.
_Avoid_: project, submission, dossier, folder

**Process Number**: The canonical business identifier of a Case, assigned during the administrative process lifecycle. Always present.
_Avoid_: case ID, process ID, identifier

**Contract Number**: An optional identifier for a signed contract within a Case. Cannot exist without a `process_number`; a Case may exist without one.
_Avoid_: contract ID, deal number

**Document Artifact**: An individual PDF file associated with a Case. Identified by filename within its Case.
_Avoid_: Case Document (retired), input document, target file, source file, PDF

**Chunk**: The atomic unit of extracted text produced by the extraction module. Page boundaries are the primary provenance boundary; a single page may produce multiple Chunks when the page is large. Carries domain-neutral extraction metadata: `filename`, `page_number`, `chunk_index` (intra-page position), `char_offset`, `text`, `text_length`, `page_total`, `ocr_used`, `source_type`. No Case or business-domain identifiers — those are added by the indexing layer.
_Avoid_: passage, segment, excerpt, text unit

**Expected Product** (Produto Esperado): One entry in the `produtos_esperados` list of an Ação, identified by a canonical id (e.g., `1`, `1a`, `1b`). Parent items (numeric-only id) provide display context; letter-suffixed items are the primary evidence boundaries.
_Avoid_: sub-item, checklist item, requirement, sub-criterion

**IPMP**: The primary scoring reference — defines expected products, scoring rubric (0/1/3), scored examples, and narrative criteria per Ação. All scoring decisions are grounded in IPMP.
_Avoid_: framework, standard, criteria document, TCU document

**Rio Manual**: The secondary retrieval reference — provides Rio de Janeiro-specific document names, legal vocabulary, and planning instrument terms that appear in Rio PPP case documents but are absent from IPMP text.
_Avoid_: manual, secondary source, local reference, Rio document

### Data Layer

**Source-of-truth artifact**: A JSON file in `data/ipmp/` or `data/rio_manual/` that is the authoritative, canonical representation of one Ação's evaluation or retrieval data. Multiple downstream modules consume the same artifact for different purposes.
_Avoid_: config file, data file, input file, reference file

**Canonical domain structure**: The validated Python object produced by loading a source-of-truth artifact; preserves the original hierarchy, identifiers, and field organization of the source JSON exactly.
_Avoid_: parsed data, model instance, record, normalized object

**Structural normalization**: The only transformations the ingestion module may apply to a loaded artifact — schema enforcement, type coercion, whitespace cleanup — that do not alter content, meaning, or hierarchy.
_Avoid_: data cleaning, ETL, processing, enrichment

**Intentional incompleteness**: A valid state of a source-of-truth artifact where certain fields are empty or contain placeholder values because the corresponding business data has not yet been researched or confirmed (e.g., unknown law number, empty `regex_variants`).
_Avoid_: missing data, error, invalid state, gap (when the incompleteness is deliberate)

**Progressive enrichment**: The expected lifecycle of source-of-truth artifacts — fields are populated incrementally as domain research advances, without invalidating previously valid structure.
_Avoid_: data migration, update cycle, versioning, backfill

**Artifact integrity**: The structural soundness of a source-of-truth artifact — parseable JSON, structurally valid schema, internally consistent identifiers (e.g., filename suffix matches `acao_id`).
_Avoid_: data quality, completeness, domain validity

**Retrieval Profile**: A derived knowledge artifact (`data/retrieval_profiles/acao_NN.json`) containing the evidence ontology for one Ação — Evidence Intent, Retrieval Signal Concepts, Query Terms, Evidence Logic Patterns, and profile maturity level. Synthesised from IPMP, Rio Manual, acronym tables, and real-document observation; distinct from all three because it evolves and is not a canonical normative source.
_Avoid_: query artifact, query file, search config, retrieval config

**Profile Maturity**: The confidence level of a Retrieval Profile, reflecting how extensively it has been grounded in real PPP case documents. Three levels: `seed` (canonical sources only, not yet trusted for production), `observed` (validated against at least one real case document: in a population session (Stage B), or in full-process test cycles when the user so decides), `mature` (validated across multiple cases and sectors). Stored as `profile_maturity` in the profile JSON.
_Avoid_: profile version, profile quality, profile completeness

**Term Status**: The current confidence level of an individual Query Term within a Retrieval Profile, based on accumulated empirical evidence from retrieval testing. Four values: `active` (in use, untested), `experimental` (tentatively added, pending validation), `validated` (confirmed to contribute useful recall), `deprecated` (empirically shown to be noise; retained for auditability). Distinct from **Provenance**, which explains origin rather than confidence.
_Avoid_: term quality, term confidence, term flag

**Provenance**: The origin classification of an individual Query Term, distinct from **Term Status** (confidence, not origin). Three values: `canonical` (general vocabulary of the concept, valid for any document of any type. It comes from a source outside any case document: the IPMP or Rio Manual text, the legislation and official standards the criterion relies on, or established domain vocabulary. Never tailored to the document under analysis — ADR-0073), `real_world` (observed in an actual PPP case document during a Stage B population session), `synthetic` (derived from general domain knowledge of Brazilian PPP contracting practice, applied offline during profile generation, grounded in neither a specific case document nor the IPMP text itself).
_Avoid_: source, origin, source type

### Module Concepts

**Ingestion module**: The Python package (`src/ingestion/`) responsible for loading, validating, and exposing canonical domain structures from source-of-truth artifacts. Owns no retrieval semantics.
_Avoid_: parser, loader, ETL layer, data access layer

**Extraction module**: The Python package (`src/extraction/`) responsible for reading a Document Artifact (PDF) and returning a list of Chunks. Pure transformation layer — no knowledge of Cases, SQLite, BM25, or business-domain identifiers. Public interface: `extract_document(path: Path) -> list[Chunk]`.
_Avoid_: PDF parser, chunker, pipeline, ingestion (that term is taken)

**Retrieval module**: The Python package (`src/retrieval/`) responsible for indexing Document Artifact chunks into SQLite and executing the retrieval cascade to produce evidence for a given Ação. Sub-packages: `indexing/`, `query/`, `schema/`, `interfaces/`. Public write-path entries: `index(process_number: str, chunks: list[Chunk])` and `deindex(con, process_number, filename=None)` (removes chunks with their FTS shadow rows on the caller's connection, without committing). Public read-path entry: `retrieve_cascade_for_acao(acao_id, process_number, *, focal_filter) -> CascadeResult` (the route: focal chunks, or per-product candidates for the gate; the focal genre filter is injected because it lives in evaluation). `retrieve_for_acao` is the legacy entry, called only by tests.
_Avoid_: search module, BM25 module, query layer

**RetrievedChunk**: The domain-level retrieval result returned by the retrieval cascade. Carries: full `Chunk` provenance (`process_number`, `filename`, `page_number`, `chunk_index`, `char_offset`, `page_total`, `ocr_used`, `source_type`), `text`, `cascade_step` (`"filename_match"` | `"variant_match"` | `"bm25"` | `"regex"` | `"vector"` — `"regex"` is a preserved-but-unused value since ADR-0052), `expected_product_ids` (list — the Expected Product ids this chunk was retrieved for; empty on document-focused, regex, and vector paths; merged across products by cross-product dedup), `bm25_score` (null on document-focused, regex, and vector paths), `rank` (null on document-focused, regex, and vector paths), `retrieval_mode` (`"lexical"` | `"vector_fallback"`, default `"lexical"` — the field and its values predate ADR-0049 and are not fully accurate to it: vector is no longer only used "as a fallback," it's fused with BM25 unconditionally, but the field itself was not renamed), `matched_concepts` (list — Retrieval Signal Concept keys whose Query Terms matched this chunk's text, populated deterministically post-gate; empty on ungated paths), `gate_reasoning` (dict product id → **Gate Reasoning** text, one entry per product that accepted the chunk), `gate_source` (dict product id → **Gate Source**), `gate_prompt_hash` (dict product id → the **Gate Verdict Ledger** key). Does not expose SQLite row IDs, FTS5 docids, or other storage internals.
_Avoid_: search result, hit, match, ranked chunk

**Retrieval semantics**: Any logic that interprets canonical domain structures for search purposes — BM25 query construction, acronym expansion, cascade execution, chunk ranking, vector similarity.
_Avoid_: search logic, query logic, downstream logic

**Evidence Ontology**: The four-layer framework used to model what an Expected Product is asking for and how to retrieve it. Layer A (Evidence Intent) — what the requirement verifies; Layer B (Retrieval Signal Concept) — what concepts indicate the evidence; Layer C (Query Terms) — how those concepts appear in real documents; Layer D (Evidence Logic Pattern) — what relational structure constitutes strong evidence. Layers A, B, and D are never FTS5 inputs; only Layer C terms enter the retrieval pipeline.
_Avoid_: evidence model, retrieval model, evidence framework

**Evidence Intent**: A Layer A artifact in the Evidence Ontology — a one-sentence description of what an Expected Product is verifying, expressed as an evaluation objective. Never a query term. Example: "Justificativa do projeto — motivos pelos quais o projeto é necessário."
_Avoid_: evidence description, evaluation goal, retrieval objective

**Retrieval Signal Concept**: A Layer B artifact in the Evidence Ontology — a conceptual bridge between an Evidence Intent and the observable language in real documents. Names a concept that, if present in a document, indicates the evidence is likely there. Never a query term. Example: "diagnóstico do estado atual do problema."
_Avoid_: retrieval concept, search concept, evidence indicator

**Query Term**: A Layer C artifact in the Evidence Ontology — the actual FTS5 input derived from a Retrieval Signal Concept. Carries: `encoding` (phrase or near), query text or tokens, `type` (A/B/C), **Provenance**, **Term Status**, optional `concept_ref`, and optional `sector_hint` (set only on `synthetic` Provenance terms, drawn from the **Sector Taxonomy**). All query-facing string values are in Portuguese. One Retrieval Signal Concept may generate multiple Query Terms.
_Avoid_: anchor, search term, BM25 term, retrieval term

**Sector Taxonomy**: The canonical reference list (`data/sector_taxonomy.json`) of Brazilian PPP/concession sector labels that the synthetic-generation skill draws from to set `sector_hint` on `synthetic` Provenance Query Terms. Extended only by a deliberate edit to the file — never invented ad hoc during a generation run.
_Avoid_: sector list, sector enum, sector vocabulary

**Evidence Logic Pattern**: A Layer D artifact in the Evidence Ontology — a description of the relational or causal structure that constitutes strong evidence for an Expected Product (e.g., Problema → Necessidade → Intervenção → Resultado). Never a query term; used only by future reranking agents and the LLM evaluation layer to assess evidence strength.
_Avoid_: evidence pattern, scoring logic, evaluation rule

**Evaluation module**: The Python package (`src/evaluation/`) responsible for assembling the LLM prompt, executing a single LLM call per Ação, parsing the response, and returning an `EvaluationResult`. Evaluation layer with no knowledge of Auditor rendering. It uses the public surface of retrieval (`fetch_neighbor_chunks`, `get_chunk_genres`; ADR-0050, ADR-0074) and owns one SQLite table, the gate ledger (ADR-0067); it never queries `chunks` or FTS5 directly. Public interface: `configure_llm_client(client)` and `configure_gate_llm_client(client)` (main.py registers the two **Servidor GPU** clients), `select_evidence(...)` and `evaluate(acao_id, process_number, chunks) -> EvaluationResult`.
_Avoid_: scoring module, LLM module, inference layer

**EvaluationResult**: The forensic evaluation artifact produced by the evaluation module for one Ação/Case pair. Carries identity (`acao_id`, `process_number`), reproducibility metadata (`provider`, `model`), evidence supplied (`retrieved_chunks`, `evidence_char_count`), prompt audit trail (`system_prompt`, `user_prompt`), LLM output (`raw_llm_response`, `reasoning`, `proposed_score`), and three orthogonal status flags (`uncertainty_flag`, `parse_failed`, `no_evidence_found`). Defined as a Pydantic `BaseModel` in `src/evaluation/interfaces/contracts.py`.
_Avoid_: scoring result, evaluation DTO, response object, score record

**Servidor GPU**: The project owner's own machine (`189.60.217.20`, RTX 5070 Ti 16 GB) running `llama-server.exe` — the llama.cpp inference server — with `gpt-oss-20b-F16.gguf` on server port 8083, reached only through an SSH tunnel on port 443 (`LLAMACPP_BASE_URL`; port 8080 is never used). It is the ONLY LLM provider wired in production, for both the Relevance Gate and the scorer (ADR-0059); if it is down the run fails loudly, nothing falls back. "llama.cpp" names the software running on this GPU, not an alternative to it.
_Avoid_: "llama.cpp" or "LlamaCppClient" used as if they were a separate or external provider; "the API"; Groq and Ollama as providers (unwired since 2026-09-27; their clients and the ADR-0054 fallback chain were deleted on 2026-11-15).

**LLMClient**: A minimal Protocol defining the evaluation module's sole interface to any LLM provider. Single method: `complete(system: str, user: str, schema: dict | None = None) -> str`. The only implementation is `LlamaCppClient`, the client of the **Servidor GPU** (ADR-0059); `OllamaClient`, `GroqClient` and `FallbackLLMClient` were deleted on 2026-11-15. Instantiated via `configure_llm_client()` / `configure_gate_llm_client()`. `LlamaCppClient` additionally offers `complete_detailed()`, which returns the same content plus the **Gate Reasoning** and usage fields; `complete()` remains the Protocol.
_Avoid_: AI client, model client, LLM wrapper, provider adapter

**Uncertainty flag**: A boolean field in `EvaluationResult` set by the LLM (the `uncertainty_flag` field of the grammar-constrained JSON response, ADR-0053 — the earlier sentinel block is gone) when retrieved evidence is absent, insufficient, or contradictory with respect to the Ação's Expected Products, and forced to True by code when the per-product verdicts do not cover the expected set (ADR-0058). Distinct from `parse_failed` (format compliance failure set by Module 4) and `no_evidence_found` (upstream retrieval state set by Module 4 before any LLM call).
_Avoid_: confidence flag, model confidence, uncertainty score

**Relevance Gate**: The per-chunk, binary (`relevant: true|false`) LLM classification the evaluation module applies to every retrieval candidate of one scored **Expected Product** that survives the **Genre Filter**, before any evidence reaches the scorer; its system prompt is built per product from the **Retrieval Profile** (Evidence Intent, Retrieval Signal Concepts, negative evidence patterns) plus the Ação's identity block and **Sibling Contrast**, and its verdict is one call — never a vote (ADR-0050, ADR-0061, ADR-0064). Judges relevance only: a chunk that attests the item was NOT met is still relevant; fulfilment is the scorer's question (ADR-0066).
_Avoid_: filter, relevance check, "the pre-filter" (that is `_prefilter_near_duplicates`, deterministic and LLM-free), gate (unqualified)

**Sibling Contrast**: The list of the Ação's other scored **Expected Products** injected into every **Relevance Gate** system prompt, with the product id repeated next to the chunk in the user prompt, so the model judges "this product, not its siblings" instead of being told to be strict in general (ADR-0064).
_Avoid_: sibling list (informal), negative products, generic strictness (the rejected alternative)

**Gate Reasoning**: The `reasoning_content` text gpt-oss emits before its grammar-constrained **Relevance Gate** answer, captured per call and persisted — per product on an accepted **RetrievedChunk** (`gate_reasoning`), as one string on a `RejectedChunk` — so the **Auditor** reads why a verdict was given at no cost to the generation. Telemetry, not a schema field the model is asked to fill (free-text output fields were abandoned in ADR-0053).
_Avoid_: justification, explanation field, chain of thought (as a product name)

**Reasoning Effort**: The gpt-oss MODEL setting (`low | medium | high`) that bounds the length of the reasoning channel, passed through the chat template as `chat_template_kwargs={"reasoning_effort": …}`. Production sets `low` on the **Relevance Gate** client only; the scorer keeps the model default (ADR-0065).
_Avoid_: calling it a llama.cpp or server parameter; grouping it with `id_slot` / `cache_prompt` (server internals, not used)

**In Flight (gate)**: The number of **Relevance Gate** calls the evaluation module lets the **Servidor GPU** serve at once — `GATE_MAX_IN_FLIGHT`, 1 since ADR-0065: one call at a time, products in scored order, each product's candidates in RRF rank order. The former thread pool stays behind the knob.
_Avoid_: concurrency (vague), parallel gate, slots (a server concept)

**Gate Source**: Where a chunk's **Relevance Gate** verdict came from: `model` (asked in this run), `ledger` (answered from the **Gate Verdict Ledger**) or `auditor` (an Auditor override recorded in the ledger). Per product on accepted chunks, one value on rejected chunks; absent on failed calls and on rows persisted before 2026-10-03.
_Avoid_: provider (that is the LLM provider label), origin

**Gate Verdict Ledger**: The `gate_verdicts` table, owned by the evaluation module in the shared app DB, that records the first verdict the **Relevance Gate** gives for a (model, **Reasoning Effort**, system prompt, user prompt) tuple under its SHA-256 key and answers every later identical call from the record; the **Auditor** can overturn a row with a mandatory justification. A profile correction changes the prompts — and therefore the keys — of exactly the products it touches. Switched off in the measurement harness, which must measure the engine, not the ledger (ADR-0067).
_Avoid_: cache (it never expires and is a judgement record, not a performance device), verdict memo, gate memory

**Reavaliação**: Replacing the stored evaluation of selected **Ações** from the documents already indexed: the **Relevance Gate** runs again with the **Gate Verdict Ledger** answering every recorded verdict and every **Auditor** override, the scorer runs again, the **Review Outcome** of each re-evaluated Ação is deleted after a confirmation, and the Ações that cite one of them with effect have their **Dependency Cap** recalculated on the stored result (ADR-0078).
_Avoid_: re-run (ambiguous with a forced assessment of the whole Case), reassessment, refresh

**Override Pendente**: An **Auditor** override in the **Gate Verdict Ledger** recorded after the evaluation of its **Ação** was produced, so the stored score does not reflect it until a **Reavaliação** (ADR-0078).

**Score Margin**: The deterministic uncertainty reported beside a **Proposed Score** — how many accepted chunks hold each Expected Product's `evidenced` bit, how far the Ação sits from a different 0/1/3 band, and the resulting score interval. Computed in code from the verdicts and the accepted evidence, so the same input gives the same margin as well as the same score; never sent to the scorer (ADR-0068).
_Avoid_: confidence, confidence score, probability, certainty (all imply a model-sampled quantity — this one is arithmetic)

**Fragile Product**: An Expected Product whose `evidenced` bit is held by exactly one accepted chunk. One is the only count for which losing the support turns the bit off deterministically: with no chunk, the scorer's prompt carries an empty block, which the header instruction defines as NOT evidenced. Measured cause of 8 of the 13 product-bit flips between two independent cold runs.
_Avoid_: weak product, low-confidence product, borderline product (that word belongs to a chunk's gate verdict, not to a product's bit)

**Band Margin**: How many Expected Product verdicts must flip for an Ação to land in a different 0/1/3 band. Counted over the rubric itself, in both directions. A single-product Ação is always 1.
_Avoid_: distance to threshold, slack, headroom

**Score Interval**: The pair `[score_floor, score_ceiling]` reported with a **Proposed Score**. The ceiling is the proposed score — no upward claim is made, since a new accept appearing depends on the scorer. The floor is the score that would result if every **Fragile Product**'s bit turned off at once, and is absent (not 0) when no accepted chunk would remain, because the Ação would then come out `no_evidence_found`.
_Avoid_: score range, min/max score, error bar

**Dependência**: A typed edge from a citing Ação to an Ação its IPMP text names, recorded in `data/ipmp/dependencias.json` with the citing sentence. Only two of the eight types have an effect: `pre` (the cited Ação is an input the citing one builds on) raises the **Dependency Cap**; `artefato` (the citing Ação is the later version of the same document) raises a review signal. `fraco`, `sucessora`, `contraste`, `delega`, `sequencia` and `lacuna` document the reading and do nothing (ADR-0070).
_Avoid_: cross-reference, citation, prerequisite (that is the `pre` type, not the edge in general), link

**Dependency Cap**: The rule that an Ação whose `pre` **Dependência** was found in 0 / `no_evidence_found` in the same run cannot receive 3: a counted 3 becomes 1, with the counted score kept in `score_before_cap`. Arithmetic over the run's own proposed scores, applied after the counted score and never sent to the scorer; a **Review Outcome** on the cited Ação does not propagate (ADR-0070). A **Reavaliação** that changes a cited Ação's score recalculates the cap of every Ação citing it with effect, on the stored result and without the model (ADR-0078).
_Avoid_: penalty, downgrade, cascade, dependency check (the gate does no such check)

**Operational continuity**: The property of the ingestion module that allows the system to start and run even when individual source-of-truth artifacts have non-fatal Pydantic validation failures, provided fatal integrity errors are absent.
_Avoid_: fault tolerance, resilience, degraded mode, graceful degradation

**Retrieval cascade**: The ordered retrieval strategy for a given Ação. Steps A–B are document-focused and deterministic: (A) exact document name match, (B) variant name match. Step C is hybrid: BM25 and dense vector search run unconditionally, once per letter-suffixed Expected Product, and are fused via per-product Reciprocal Rank Fusion (RRF, k=60) — vector is co-equal with BM25, not a fallback (ADR-0049, superseding the earlier "vector only on zero lexical results" model). `rio_hints`, a BM25-only lane, is not in the production cascade (ADR-0050 amendment, 2026-12-19); it survives only in the legacy `retrieve_for_acao`. Regex additive search (the former Step D) was removed from the cascade entirely (ADR-0052), and `search_regex()` itself was deleted on 2026-11-15. All steps belong entirely to the retrieval module; the relevance gate that follows Step C belongs to the evaluation module.
_Avoid_: pipeline, search flow, fallback chain, vector fallback (superseded terminology — see ADR-0049)

**Instrument Text**: Text of a document whose **Genre** is INSTRUMENTO. That covers a contract or minuta, an edital, a termo de referência, and their normative annexes: risk matrix, specification, performance indicators, payment mechanism, forms. It is evidence only for a **Genre-Exempt Product**. For every other Expected Product it is removed before the **Relevance Gate** (ADR-0074), except its **Narrative Sections** (ADR-0077).
_Avoid_: contract text (too narrow), boilerplate, legal text, normative text (ambiguous with the laws themselves)

**Genre**: The class a **Chunk** takes from the **Document Segment** it belongs to: INSTRUMENTO or OUTRO. OUTRO covers studies, the ETP, opinions, notes, reports, justifications and acts. A segment's genre is the type its title names. With no known type, it is the majority of its chunks' own labels; a tie is OUTRO. A chunk's own label is evidence for its segment's genre, never its genre.
_Avoid_: document type (that is the title's finer type: minuta, edital, parecer…), category, kind

**Document Segment**: One document inside an uploaded PDF. It records its page range, how its start was recognised (file start, cover, title, numbering restart), its title type if any, and its **Genre**. A **Document Artifact** bundles one or more Document Segments.
_Avoid_: document (unqualified — ambiguous with the Document Artifact), section, part

**Document Index**: The persisted map of a Case from its **Chunks** to their **Document Segments** and **Genres**. It lives in three retrieval-owned tables: `document_index`, `chunk_genre` and `document_index_state`. It is rebuilt on read whenever the chunks or `GENRE_RULES_VERSION` change, and dropped when a file is new or replaced. The same chunks and rules always give the same index. It is derived from the chunks alone, never from a hand-made page map (ADR-0074).
_Avoid_: page map, genre cache, document map

**Genre Filter**: The deterministic, LLM-free removal of **Instrument Text** before the **Relevance Gate** (ADR-0074). It does two things. For each non-exempt Expected Product, it drops instrument-text candidates from the ranked list, before the near-duplicate prefilter and the `_MAX_EXAMINED` cut (variant A2). For every product, it drops instrument-text neighbours from neighbour expansion. Chunks in a **Narrative Section** pass through it (ADR-0077).
_Avoid_: relevance filter, pre-filter (that is `_prefilter_near_duplicates`), gate

**Narrative Section**: A section of an instrument document whose title is narrative by drafting convention (introdução, contexto, histórico, justificativa, diagnóstico, breve análise, considerações, conclusão; not cronograma), running to the next title of the same level or higher; its chunks are the instrument's own account of the project and read as OUTRO for the **Genre Filter** (ADR-0077).

**Idea of the Document**: What a named document must say (the comparison of alternatives, the risks found, the measures against them), searched as content wherever it is written instead of by the document's name; for 8a, 15a, 15c, 14a, 27a, 27b and 41a the product's `evidence_intent` states it and its lanes are cut after the **Genre Filter** (`genre_filter_before_lane_cut`, ADR-0079).
_Avoid_: alma do documento (the user's phrase, not a field), document type
_Avoid_: preamble, considerandos (a minuta's recitals are not a section)

**Genre-Exempt Product**: An Expected Product whose IPMP criterion is the instrument itself, so its candidates keep their **Instrument Text**. Examples: the contractual structure, the risk matrix as an annex, the edital and minuta, the payment rules, the finalised documents, the signed contract. Each is listed with its IPMP sentence in `data/ipmp/isencoes_genero.json`. There are 16: 22.1, 22.2, 22.2a, 22.2b, 23.1–23.4, 25a–25e, 37, 42d and 46.1 (45 left the list on 2026-10-15: the record of a bidding lives in the acts, not in the contract).
_Avoid_: whitelist, allowed product, instrument product

**Assessment module**: The Python package (`src/assessment/`) responsible for orchestrating the end-to-end assessment workflow for one Case — accepting Document Artifacts via upload, storing them to disk, calling extraction, indexing, retrieval, and evaluation in sequence, and returning an `EvaluationResult`. Owns the application-service layer; FastAPI routes invoke it; a future CLI may invoke it directly. Does not own HTTP concerns, score persistence, or Auditor rendering. Per-document pipeline: Upload → Store → Extract → Index → Retrieve → Evaluate. (The ingestion module loads IPMP/Rio Manual framework data at startup; it is not a per-document step.)
_Avoid_: pipeline runner, orchestration layer, workflow engine, ingestion (that term is taken by Module 1)

**Review Outcome**: The Auditor's validated record for one EvaluationResult. Carries: `acao_id`, `process_number`, `final_score` (in {0, 1, 3}; None only when `not_applicable`), `is_override` (bool), `not_applicable` (bool — **Não Aplicável**, Ações 45 and 46 only), `justification` (str | None — required when `is_override=True` or `not_applicable=True`, must be None otherwise), `evidence_references` (list[int] | None — chunk indices into `retrieved_chunks`; None means the Auditor did not use the field; [] means the Auditor explicitly supplied an empty set), and `created_at`. All original EvaluationResult status flags are preserved unchanged. A Review Outcome where `is_override=True` or where a manual score was assigned on a no_evidence_found/parse_failed result is an Auditor Intervention. `created_at` is set at the application/persistence boundary, not from client input.
_Avoid_: audit record, final evaluation, validated score, auditor response

**Final Score**: The authoritative Maturity Score for an Ação/Case pair after Auditor review — always in {0, 1, 3}. Produced by accepting `proposed_score` or overriding it. A Review Outcome marked **Não Aplicável** has none. The Final Score coexists with `proposed_score` in storage; they may differ.
_Avoid_: confirmed score, definitive score, accepted score

**Auditor Intervention**: A Review Outcome in which the Final Score was produced by the Auditor manually assigning a score rather than accepting the LLM's `proposed_score`. Applies to: any override (is_override=True), and any manual score assignment on a no_evidence_found or parse_failed EvaluationResult.
_Avoid_: manual override, correction, human correction

**Não Aplicável**: The Auditor's record that an Ação concerns a stage the project has demonstrably not reached, admitted only for Ações 45 and 46 (the selection of the winning bidder and the signing of the contract; Guide 4.1): a **Review Outcome** with no **Final Score** and a mandatory motivation, which takes the Ação out of the **Nota iPMP** (ADR-0076). Never inferred from missing evidence, which stays "não atendida" and counts 0.
_Avoid_: N/A score, skipped, excluded, not evaluated

**Histórico**: The root file `HISTORICO.md`, the dated record of every working session (what the user asked, what was measured, decided and left open), newest first; `CLAUDE.md` keeps only the current state, the standing rules and a pointer to it.
_Avoid_: "Where to Resume" for the old session log (that section of `CLAUDE.md` became `HISTORICO.md` on 2026-11-15); session notes kept in `CLAUDE.md`.

---

## Relationships

- An **Ação** belongs to exactly one **Dimensão** and exactly one **Fase**
- A small subset of Ações also carry the **Ponto de Transição** marker, at the boundary between two **Fases**
- An **Ação** has one or more **Expected Products**, each identified by a canonical id
- One **IPMP** source-of-truth artifact defines one **Ação's** rubric, scored examples, and expected products
- One **Rio Manual** source-of-truth artifact provides retrieval context for the same **Ação**
- The **ingestion module** loads source-of-truth artifacts and exposes **canonical domain structures** via three singletons
- The **retrieval module** consumes canonical domain structures and applies **retrieval semantics** to produce **RetrievedChunk** lists as evidence for an Ação
- The **retrieval module** indexes `list[Chunk]` keyed by `process_number`; the indexing write-path attaches `process_number` internally — callers supply it, extraction never knows it
- The **evaluation module** consumes `list[RetrievedChunk]` from the retrieval module and IPMP data from the ingestion module to produce one **EvaluationResult** per Ação/Case pair
- The **evaluation module** calls one **LLMClient** per scorer evaluation and one per **Relevance Gate** decision; in production both are a `LlamaCppClient` pointed at the **Servidor GPU** (ADR-0059), the gate's with **Reasoning Effort** `low` and one call **In Flight** (ADR-0065)
- The **Relevance Gate** judges each candidate **Chunk** for one **Expected Product** at a time; a chunk accepted for two products carries both ids and one **Gate Reasoning** and **Gate Source** entry per product
- A **Gate Verdict Ledger** row answers exactly one gate question; a change to a **Retrieval Profile** re-judges exactly the products whose prompts it changes, and an **Auditor** override applies from the next **Reavaliação** of its **Ação** or assessment of the **Case**
- An **EvaluationResult** carries the proposed **Maturity Score**, full audit trail, and three orthogonal status flags for the **Auditor**
- An **EvaluationResult** also carries one **Score Margin**: one entry per **Expected Product**, the Ação's **Band Margin**, and the **Score Interval** around the proposed score
- A **Fragile Product** is the unit the **Score Interval**'s floor is computed from; an Ação is signalled for optional **Auditor** review only when a Fragile Product's fall would change the band
- An **EvaluationResult** may carry one **Dependency Cap**, derived from the **EvaluationResult**s of the Ações its `pre` and `artefato` **Dependência**s cite, which precede it in the run; an `artefato` dependência found empty while its later version is evidenced only adds to the optional review signal
- The **Auditor** validates the system's proposed **Maturity Score** for each **Ação** before it is accepted
- The **assessment module** orchestrates extraction, retrieval, and evaluation for one Case and returns an **EvaluationResult** per Ação
- The **Auditor** produces one **Review Outcome** per **EvaluationResult**, carrying the **Final Score**
- The **Nota iPMP** of a **Case** counts one **Final Score** or proposed **Maturity Score** per **Ação**; a new **Review Outcome** moves it at once
- A **Review Outcome** either accepts the `proposed_score` (is_override=False) or overrides it (is_override=True) with a mandatory justification
- A **Review Outcome** marked **Não Aplicável** carries no **Final Score** and takes its **Ação** out of the **Nota iPMP**; missing evidence never becomes it
- An **Auditor Intervention** is a **Review Outcome** where the **Final Score** was not derived from the LLM's `proposed_score`
- A **Case** has one `process_number` (required) and zero or one `contract_number` (optional)
- A **Case** contains one or more **Document Artifacts**
- A **Document Artifact** is chunked into one or more **Chunks** during extraction
- A **Chunk** carries provenance: the **Document Artifact** filename and page number it came from
- A **Document Artifact** bundles one or more **Document Segments**; every **Chunk** belongs to exactly one segment and takes its **Genre**
- The **Document Index** of a Case is derived from its **Chunks** alone; the **Genre Filter** reads it before the **Relevance Gate**, and only a **Genre-Exempt Product** keeps **Instrument Text** among its candidates
- The retrieval module searches **Chunks** to find evidence for an **Ação's** Expected Products
- A **Retrieval Profile** synthesises data from one **IPMP** artifact, one **Rio Manual** artifact, the acronym table, and real-document observation for the same **Ação**
- A **Retrieval Profile** contains one **Evidence Ontology** entry per letter-suffixed **Expected Product**
- Each **Evidence Ontology** entry contains one **Evidence Intent** (Layer A), one or more **Retrieval Signal Concepts** (Layer B), one or more **Query Terms** (Layer C), and zero or more **Evidence Logic Patterns** (Layer D)
- The ingestion module exposes **Retrieval Profiles** via `get_retrieval_profile_store()` alongside `get_ipmp_store()` and `get_rio_manual_store()`
- **Profile Maturity** advances from `seed` to `observed` after at least one real PPP case document has been used in a population session (Stage B), or by the user's decision after full-process test cycles on one (the 19 seed profiles, 2026-10-16)
- A Query Term with `synthetic` **Provenance** always starts at `experimental` **Term Status** — it is a hypothesis until promoted, never assembled into the active BM25 query by default
- **CLAUDE.md** points to the **Histórico**; each session adds one entry to it

---

## Example dialogue

> **Dev:** "When I add `acao_17.json` to `data/ipmp/`, will the system pick it up?"
> **Domain expert:** "Yes — the ingestion module auto-discovers all `acao_*.json` files at load time. As long as the JSON is parseable and the structure is valid, it loads. If the Rio Manual artifact for Ação 17 has empty `regex_variants` for a law we haven't identified yet, that's **intentional incompleteness** — the loader logs it and continues. It's not a broken **source-of-truth artifact**."
>
> **Dev:** "Should the ingestion module filter out parent Expected Products (id `'1'`) and only expose the letter-suffixed ones (id `'1a'`, `'1b'`) to avoid retrieval noise?"
> **Domain expert:** "No — those ids are part of the **canonical domain structure**. The ingestion module preserves the full hierarchy exactly as defined in the JSON. Deciding which Expected Products drive BM25 queries is **retrieval semantics** — that decision belongs to the retrieval module, not ingestion. The ingestion module has no knowledge of BM25."
>
> **Dev:** "We're in Phase 1 with only Ação 1 defined. Can the system score a case document for Ação 1 even if `acao_02.json` doesn't exist yet?"
> **Domain expert:** "Yes — that's **progressive enrichment**. The ingestion module loads whatever source-of-truth artifacts exist. Phase 1 naturally loads only Ação 1. Adding Ação 2 later means dropping `acao_02.json` in the right directory — no code change needed."
>
> **Dev:** "Page 3 of the minuta is plain prose, and the classifier labels that chunk OUTRO. Why does the **Genre Filter** still remove it for 1a?"
> **Domain expert:** "Because a chunk's **Genre** is its **Document Segment**'s, not its own label. The page belongs to a minuta, so it is **Instrument Text**. The chunk's label only decides when the segment's title names no known type. It stays in 23.2's pool, though: 23.2 is a **Genre-Exempt Product**, because its criterion is the edital and the minuta themselves."

---

## Flagged ambiguities

- **"Case Document"** was used as the term for a submitted PDF — retired: the system distinguishes between a **Case** (the business process, identified by `process_number`) and a **Document Artifact** (an individual PDF within that Case). "Case Document" was ambiguous between the two.

- **"validation"** was used to mean both Pydantic schema enforcement and business-domain completeness checking — resolved: ingestion performs structural validation only; domain completeness is tracked via `_meta.known_gaps` in source-of-truth artifacts, not by Pydantic.
- **"normalization"** was considered to include query-oriented transformations (sub-item filtering, acronym expansion) — resolved: normalization in the ingestion module means structural normalization only; all retrieval-oriented transformations are retrieval semantics and belong to the retrieval module.
- **"gap"** was used to mean both structural errors and intentionally incomplete domain data — resolved: structural errors are **artifact integrity** failures (fatal); intentionally incomplete data is captured in `_meta.known_gaps` and is a valid document state (non-fatal).
- **"canonical"** was used loosely to refer to both the JSON file and the loaded Python object — resolved: the JSON file is the **source-of-truth artifact**; the loaded, validated Python object is the **canonical domain structure**.
- **"anchor"** was used to mean vocabulary source, phrase encoding mechanism, and FTS5 query term simultaneously — retired: the term is now disambiguated into **Evidence Intent** (Layer A — what to look for), **Retrieval Signal Concept** (Layer B — what concept indicates the evidence), and **Query Term** (Layer C — the actual FTS5 input). "Anchor" should not be used in this system.
- **"document"** was used both for an uploaded PDF and for each of the many documents bundled inside it (edital, minutas, studies, opinions) — resolved: the PDF is the **Document Artifact**; a document inside it is a **Document Segment**.
- **"pre-gate filter"** was ambiguous once there were two deterministic steps before the **Relevance Gate** — resolved: the **Genre Filter** removes **Instrument Text** and runs first; the near-duplicate prefilter (`_prefilter_near_duplicates`) removes near-copies and runs second.
- **"fase"** was used both for the M5D flowchart phases (Ações 1-16, 17-38, 39-46) and for the Guide's chapter-4 blocks (1-20, 21-37, 38-46) — resolved: **Fase** and the `fase` field follow chapter 4; the flowchart phases only frame the **Pontos de Transição**. The first block was stored as "Inicial" until 2026-10-16, when the user had it renamed to the Guide's "Estudo das alternativas" (4.2); the flowchart names are no longer stored.
- **"gate"** was used for both the IPMP phase-boundary approval checkpoint and the LLM relevance classifier — resolved: say **Ponto de Transição** for the former and **Relevance Gate** for the latter; "gate" alone should not be used.
- **"llama.cpp"** was read as a provider distinct from "the GPU" (as if parallel to Groq or Ollama, whose clients no longer exist) — resolved: llama.cpp is the inference software running ON the **Servidor GPU**; every production call and every measurement since ADR-0059 goes to that one server. Say **Servidor GPU** when meaning the provider; say "llama.cpp" only when the software itself (slots, prompt cache, grammar sampling) is the subject.
