"""Direct tests for extraction.noise.strip_extraction_noise (ADR-0050, ADR-0074).

The function is deterministic and decides what text reaches the gate, so each
noise family is pinned on its own, plus the cases that must NOT be stripped.
"""

from __future__ import annotations

import pytest

from extraction.noise import strip_extraction_noise

PROSE = "O projeto prevê a construção de uma escola com 12 salas de aula."

HEADER = (
    "PREFEITURA DA CIDADE DO RIO DE JANEIRO\n"
    "Secretaria Municipal de Coordenação Governamental\n"
    "R. Afonso Cavalcanti, 455 – Cidade Nova\n"
    "Rio de Janeiro - RJ - CEP 20211-110\n"
)


def test_clean_text_is_unchanged():
    assert strip_extraction_noise(PROSE) == PROSE


def test_empty_and_whitespace_only():
    assert strip_extraction_noise("") == ""
    assert strip_extraction_noise("  \n\t ") == ""


def test_is_idempotent():
    text = HEADER + PROSE + "\nSMGPRO1V2\n"
    once = strip_extraction_noise(text)
    assert strip_extraction_noise(once) == once


def test_repeated_header_block_is_removed():
    assert strip_extraction_noise(HEADER + PROSE) == PROSE


@pytest.mark.parametrize("glyph", ["ti", "Ɵ", "琀椀"])
def test_header_survives_ligature_mangling(glyph):
    header = HEADER.replace("Cavalcanti", f"Cavalcan{glyph}")
    assert strip_extraction_noise(header + PROSE) == PROSE


def test_header_in_the_middle_of_text_is_removed():
    out = strip_extraction_noise(PROSE + "\n" + HEADER + "Segundo parágrafo.")
    assert "PREFEITURA" not in out
    assert PROSE in out and "Segundo parágrafo." in out


@pytest.mark.parametrize(
    "stamp",
    [
        "Assinado com senha por FULANO DE TAL - 12/03/2024 às 14:05:33.",
        "Autenticado digitalmente por FULANO DE TAL - 12/03/2024 às 14:05:33.\n"
        "Documento Nº: 6220934 - consulta à autenticidade em\n"
        "https://acesso.processo.rio/sigaex/public/app/autenticar?n=6220934-6610",
        "Assinado digitalmente por FULANO DE TAL - 24 de Maio de 2024 10:00",
    ],
)
def test_signature_stamp_is_removed(stamp):
    out = strip_extraction_noise(PROSE + "\n" + stamp + "\n")
    assert out == PROSE


def test_clause_about_signing_is_not_a_stamp():
    clause = "O contrato deverá ser assinado digitalmente por seu representante legal."
    assert strip_extraction_noise(clause) == clause


def test_lowercase_assinado_without_date_is_not_a_stamp():
    text = "assinado com senha por qualquer pessoa autorizada, conforme o edital."
    assert strip_extraction_noise(text) == text


def test_stamp_cut_before_its_date_is_removed_at_end_of_chunk():
    out = strip_extraction_noise(PROSE + "\nAutenticado digitalmente por VALMIR DE")
    assert out == PROSE


def test_stamp_tail_opening_the_next_chunk_is_removed():
    tail = "consulta à autenticidade em https://acesso.processo.rio/sigaex/public/app/autenticar?n=62\n"
    assert strip_extraction_noise(tail + PROSE) == PROSE


def test_validation_url_line_alone_is_removed():
    out = strip_extraction_noise(PROSE + "\nhttps://acesso.processo.rio/sigaex/public/app/autenticar?n=6220934 SIGA\n")
    assert out == PROSE


def test_bare_version_tag_is_removed():
    assert strip_extraction_noise("SMGPRO12V3\nMINUTA\n" + PROSE) == PROSE
    assert strip_extraction_noise("SMGPRO12V3\n" + PROSE) == PROSE


def test_version_tag_not_at_line_start_is_kept():
    text = "Ver o documento SMGPRO12V3 anexo."
    assert strip_extraction_noise(text) == text


def test_rotated_watermark_run_is_removed():
    watermark = "\n".join("processo.rio Secretaria"[:12]) + "\n"  # 12 single-glyph lines
    out = strip_extraction_noise(PROSE + "\n" + watermark + "SMG040\n")
    assert out == PROSE


def test_short_run_of_single_character_lines_is_kept():
    text = PROSE + "\na\nb\nc\n" + "Fim."
    assert strip_extraction_noise(text) == text


def test_result_is_stripped_of_outer_whitespace():
    assert strip_extraction_noise("\n\n  " + PROSE + "  \n\n") == PROSE
