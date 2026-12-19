"""The noise rules in named families (2026-12-19) and the repeated-noise diagnostic.

The byte-for-byte equivalence with the rules before the families was proved once,
against the stored case and the IPMP chunks (HISTORICO.md, 99th pass); the
behaviour itself is pinned by test_extraction_noise.py and test_evidence_selection.py.
"""

import importlib.util
from pathlib import Path

from extraction.noise import FAMILIES, NOISE_RULES

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "diagnostics" / "ruido_repetido.py"


def test_rules_are_named_by_family_and_applied_in_the_old_order():
    assert [(r.name, r.family) for r in NOISE_RULES] == [
        ("letterhead", "organisation"),
        ("signature_stamp", "system"),
        ("stamp_tail", "cut"),
        ("validation_url_line", "system"),
        ("version_tag", "organisation"),
        ("vertical_watermark", "layout"),
        ("stamp_cut_at_end", "cut"),
    ]
    assert {r.family for r in NOISE_RULES} == set(FAMILIES)
    # The rule anchored at the end of the text runs after the trim, as it always did.
    assert [r.name for r in NOISE_RULES if r.on_trimmed_text] == ["stamp_cut_at_end"]


def test_diagnostic_finds_an_unknown_letterhead_repeated_across_pages():
    spec = importlib.util.spec_from_file_location("ruido_repetido", _SCRIPT)
    diag = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diag)

    timbre = "ESTADO DE OUTRO LUGAR\nSecretaria de Obras, página {n} de 20\n"
    paginas = [(n, timbre.format(n=n) + f"Parágrafo {chr(64 + n) * 3}, só desta página.")
               for n in range(1, 21)]
    paginas.append((5, "Segundo chunk da página 5.\nESTADO DE OUTRO LUGAR"))
    total, achadas = diag.linhas_repetidas(paginas, fracao=0.5, minimo=3)

    assert total == 20
    # Digits collapse, so the page counter is one line; each page counts once.
    assert achadas == [("ESTADO DE OUTRO LUGAR", 20), ("Secretaria de Obras, página # de #", 20)]
    contagem = diag.ocorrencias_por_regra(t for _, t in paginas)
    assert list(contagem) == [f"{r.family}/{r.name}" for r in NOISE_RULES]
    assert contagem["organisation/letterhead"] == 0
