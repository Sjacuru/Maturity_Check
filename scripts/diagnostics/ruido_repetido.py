"""O ruído que sobra: linhas repetidas em muitas páginas de um arquivo, depois da limpeza.

Pedido do usuário (2026-12-19, candidato 3 da revisão do Módulo 2): as regras de
extraction.noise passaram a ter famílias com nome ("organisation", "system", "cut",
"layout"), e este diagnóstico mostra como achar o timbre de um órgão novo. Um
cabeçalho, um rodapé ou um carimbo que nenhuma regra conhece aparece como linha
repetida em boa parte das páginas do arquivo; dígitos viram "#", para que "Página 3
de 40" e "Página 4 de 40" contem como a mesma linha.

Também conta, no texto cru de cada arquivo, as ocorrências de cada regra (contagem
independente, regra a regra; a limpeza as aplica em sequência). Uma família
"organisation" com zero ocorrências num arquivo de outro órgão é o sinal de que o
timbre dele ainda não tem regra.

Uso (só leitura; nada é gravado):
    python scripts/diagnostics/ruido_repetido.py --db data/app.db --processo 040_101607_2024
    python scripts/diagnostics/ruido_repetido.py --pdf caminho/do/arquivo.pdf

O que este diagnóstico encontrar não vira regra sozinho: a regra nova é uma decisão
do usuário, e muda NOISE_RULES_VERSION e GENRE_RULES_VERSION (ADR-0080).
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path
from typing import Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

_DIGITOS = re.compile(r"\d+")
_LETRAS = re.compile(r"[^\W\d_]")


def _normaliza(linha: str) -> str:
    return _DIGITOS.sub("#", " ".join(linha.split()))


def linhas_repetidas(
    paginas: Iterable[tuple[int, str]], fracao: float = 0.1, minimo: int = 3,
) -> tuple[int, list[tuple[str, int]]]:
    """Linhas que sobram após strip_extraction_noise em pelo menos max(minimo,
    fracao × páginas) páginas distintas. `paginas` são pares (número da página,
    texto); a mesma página pode vir em mais de um par (um por chunk). Devolve o
    total de páginas e as linhas normalizadas com o número de páginas em que
    aparecem, da mais frequente para a menos. Linhas com menos de três letras ficam
    de fora (números de página soltos, marcadores de lista)."""
    from extraction.noise import strip_extraction_noise

    por_linha: dict[str, set[int]] = defaultdict(set)
    vistas: set[int] = set()
    for numero, texto in paginas:
        vistas.add(numero)
        for linha in strip_extraction_noise(texto or "").splitlines():
            norm = _normaliza(linha)
            if len(_LETRAS.findall(norm)) >= 3:
                por_linha[norm].add(numero)
    corte = max(minimo, fracao * len(vistas))
    achadas = [(l, len(p)) for l, p in por_linha.items() if len(p) >= corte]
    return len(vistas), sorted(achadas, key=lambda x: (-x[1], x[0]))


def ocorrencias_por_regra(textos: Iterable[str]) -> dict[str, int]:
    """Ocorrências de cada regra no texto cru, por "família/nome", na ordem de NOISE_RULES."""
    from extraction.noise import NOISE_RULES

    textos = list(textos)
    return {f"{r.family}/{r.name}": sum(sum(1 for _ in r.pattern.finditer(t or "")) for t in textos)
            for r in NOISE_RULES}


def _do_banco(db: Path, processo: str) -> dict[str, list[tuple[int, str]]]:
    con = sqlite3.connect(f"file:{db.resolve().as_posix()}?mode=ro", uri=True)
    try:
        linhas = con.execute(
            "SELECT filename, page_number, text FROM chunks WHERE process_number = ? "
            "ORDER BY filename, page_number, chunk_index", (processo,)).fetchall()
    finally:
        con.close()
    arquivos: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for arquivo, pagina, texto in linhas:
        arquivos[arquivo].append((pagina, texto))
    return arquivos


def _do_pdf(pdf: Path) -> dict[str, list[tuple[int, str]]]:
    from extraction import extract_document

    return {pdf.name: [(c.page_number, c.text) for c in extract_document(pdf)]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    fonte = ap.add_mutually_exclusive_group(required=True)
    fonte.add_argument("--pdf", type=Path, help="extrai este PDF (nada é gravado)")
    fonte.add_argument("--db", type=Path, help="lê os chunks deste banco, só leitura")
    ap.add_argument("--processo", help="process_number, com --db")
    ap.add_argument("--fracao", type=float, default=0.1, help="fração mínima de páginas (0.1)")
    ap.add_argument("--minimo", type=int, default=3, help="número mínimo de páginas (3)")
    ap.add_argument("--mostrar", type=int, default=30, help="linhas mostradas por arquivo (30)")
    args = ap.parse_args()
    if args.db and not args.processo:
        ap.error("--db pede --processo")

    arquivos = _do_pdf(args.pdf) if args.pdf else _do_banco(args.db, args.processo)
    if not arquivos:
        print("nenhum chunk encontrado")
        return
    for arquivo, paginas in arquivos.items():
        total, achadas = linhas_repetidas(paginas, args.fracao, args.minimo)
        print(f"\n== {arquivo}: {total} páginas, {len(paginas)} chunks")
        print("   ocorrências por regra no texto cru:")
        for regra, n in ocorrencias_por_regra(t for _, t in paginas).items():
            print(f"     {regra:34s} {n}")
        print(f"   linhas que sobram em ≥ {max(args.minimo, args.fracao * total):.0f} páginas: {len(achadas)}")
        for linha, n in achadas[: args.mostrar]:
            print(f"     {n:5d}  {linha[:110]}")


if __name__ == "__main__":
    main()
