"""The near-duplicate rule of evidence selection, against a frozen reference.

The rule (normalise whitespace and case; a text shorter than
_SEMANTIC_DEDUP_MIN_CHARS is never a duplicate; otherwise a duplicate when
fuzz.ratio against an earlier kept long text reaches the threshold) was written
three times: the pre-gate prefilter (on noise-stripped text, 0.92), the
post-gate _dedup_semantic and _dedup_semantic_per_product (0.70). The
reference functions below are those three copies as they stood before they
moved onto one helper (logging removed), kept verbatim as the oracle: on a
few hundred seeded inputs the module must give exactly what they give.
"""

from __future__ import annotations

import random
import re

import pytest
from rapidfuzz import fuzz

import evaluation.evidence_selection as es
from extraction.noise import strip_extraction_noise
from retrieval.interfaces.contracts import RetrievedChunk

_MIN = 100
_WS = re.compile(r"\s+")


# --- reference: the three copies before the change ---------------------------

def ref_prefilter(ranked, threshold):
    threshold_pct = threshold * 100
    kept, kept_norms = [], []
    for score, chunk in ranked:
        stripped = strip_extraction_noise(chunk.text)
        norm = _WS.sub(" ", stripped).strip().lower()
        if len(norm) < _MIN:
            kept.append((score, chunk))
            kept_norms.append(norm)
            continue
        duplicate = False
        for existing_norm in kept_norms:
            if len(existing_norm) < _MIN:
                continue
            if fuzz.ratio(norm, existing_norm) >= threshold_pct:
                duplicate = True
                break
        if not duplicate:
            kept.append((score, chunk))
            kept_norms.append(norm)
    return kept


def ref_dedup_semantic(chunks, threshold):
    threshold_pct = threshold * 100

    def _norm(text):
        return _WS.sub(" ", text).strip().lower()

    kept, kept_norms = [], []
    for chunk in chunks:
        norm = _norm(chunk.text)
        if len(norm) < _MIN:
            kept.append(chunk)
            kept_norms.append(norm)
            continue
        duplicate = False
        for existing_norm in kept_norms:
            if len(existing_norm) < _MIN:
                continue
            if fuzz.ratio(norm, existing_norm) >= threshold_pct:
                duplicate = True
                break
        if not duplicate:
            kept.append(chunk)
            kept_norms.append(norm)
    return kept


def ref_dedup_per_product(chunks, threshold):
    def _norm(text):
        return _WS.sub(" ", text).strip().lower()

    threshold_pct = threshold * 100
    by_product, unattributed = {}, []
    for chunk in chunks:
        if not chunk.expected_product_ids:
            unattributed.append(chunk)
            continue
        for product_id in chunk.expected_product_ids:
            by_product.setdefault(product_id, []).append(chunk)
    keep = {}
    for product_id in sorted(by_product):
        kept_norms = []
        for chunk in by_product[product_id]:
            norm = _norm(chunk.text)
            if len(norm) >= _MIN and any(
                len(existing) >= _MIN and fuzz.ratio(norm, existing) >= threshold_pct
                for existing in kept_norms
            ):
                continue
            kept_norms.append(norm)
            keep.setdefault((chunk.filename, chunk.page_number, chunk.chunk_index), set()).add(product_id)
    out = ref_dedup_semantic(unattributed, threshold)
    for chunk in chunks:
        if not chunk.expected_product_ids:
            continue
        kept_for = keep.get((chunk.filename, chunk.page_number, chunk.chunk_index))
        if not kept_for:
            continue
        out.append(
            chunk if set(chunk.expected_product_ids) == kept_for
            else chunk.model_copy(update={"expected_product_ids": sorted(kept_for)})
        )
    return out


# --- seeded inputs -----------------------------------------------------------

_WORDS = ("concessão estudo viabilidade econômica tarifa demanda risco matriz "
          "parceria investimento operação manutenção serviço público usuário "
          "valor contrato prazo análise custo benefício alternativa").split()
_STAMP = ("\nAssinado com senha por FULANO DE TAL - 12/03/2024 às 14:05:33.\n"
          "Documento Nº: 6220934 - consulta à autenticidade em\n"
          "https://acesso.processo.rio/sigaex/public/app/autenticar?n=6220934-6610")


def _texts(rng: random.Random, n: int) -> list[str]:
    bases = [" ".join(rng.choice(_WORDS) for _ in range(rng.randint(18, 40))) for _ in range(3)]
    out = []
    for _ in range(n):
        kind = rng.random()
        if kind < 0.15:  # short: never compared
            out.append(" ".join(rng.choice(_WORDS) for _ in range(rng.randint(1, 9))))
            continue
        words = rng.choice(bases).split()
        for _ in range(rng.choice((0, 0, 1, 2, 4, 8, 16))):  # mutations, around both thresholds
            words[rng.randrange(len(words))] = rng.choice(_WORDS)
        text = " ".join(words)
        if rng.random() < 0.3:
            text = text.upper() if rng.random() < 0.5 else text.replace(" ", "  \n ")
        if rng.random() < 0.2:
            text += _STAMP  # noise the prefilter strips and the post-gate copies do not
        out.append(text)
    return out


def _chunks(rng: random.Random, n: int) -> list[RetrievedChunk]:
    products = ["1a", "1b", "1c"]
    out = []
    for i, text in enumerate(_texts(rng, n)):
        r = rng.random()
        ids = [] if r < 0.2 else sorted(rng.sample(products, 1 if r < 0.7 else 2))
        out.append(RetrievedChunk(
            process_number="P", filename=f"d{i % 3}.pdf", page_number=i, chunk_index=0, char_offset=0,
            page_total=99, ocr_used=False, source_type="pdf", text=text, cascade_step="bm25",
            bm25_score=1.0, rank=i, expected_product_ids=ids,
        ))
    return out


def _shape(chunks):
    return [(c.filename, c.page_number, tuple(c.expected_product_ids), c.text) for c in chunks]


SEEDS = range(150)


@pytest.mark.parametrize("seed", SEEDS)
def test_prefilter_matches_reference(seed):
    rng = random.Random(seed)
    ranked = [(1.0 / (i + 1), c) for i, c in enumerate(_chunks(rng, rng.randint(0, 25)))]
    got = es._prefilter_near_duplicates(ranked, threshold=0.92)
    want = ref_prefilter(ranked, 0.92)
    assert [(s, *_shape([c])[0]) for s, c in got] == [(s, *_shape([c])[0]) for s, c in want]


@pytest.mark.parametrize("seed", SEEDS)
def test_post_gate_dedup_matches_reference(seed):
    rng = random.Random(10_000 + seed)
    chunks = _chunks(rng, rng.randint(0, 25))
    assert _shape(es._dedup_semantic(chunks, 0.7)) == _shape(ref_dedup_semantic(chunks, 0.7))
    assert _shape(es._dedup_semantic_per_product(chunks, 0.7)) == _shape(ref_dedup_per_product(chunks, 0.7))


def test_the_seeded_inputs_exercise_the_rule():
    """Guard on the oracle: the inputs must make every branch fire, or matching proves little."""
    dropped_pre = dropped_post = short = narrowed = 0
    for seed in SEEDS:
        rng = random.Random(seed)
        ranked = [(1.0, c) for c in _chunks(rng, rng.randint(0, 25))]
        dropped_pre += len(ranked) - len(ref_prefilter(ranked, 0.92))
        chunks = [c for _, c in ranked]
        dropped_post += len(chunks) - len(ref_dedup_semantic(chunks, 0.7))
        short += sum(len(_WS.sub(" ", c.text).strip()) < _MIN for c in chunks)
        narrowed += sum(1 for c in ref_dedup_per_product(chunks, 0.7)
                        if c.expected_product_ids and len(c.expected_product_ids) == 1
                        and any(o.page_number == c.page_number and len(o.expected_product_ids) == 2
                                for o in chunks))
    assert dropped_pre > 50 and dropped_post > 50 and short > 50 and narrowed > 5
