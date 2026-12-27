"""Extração e comparação de medidas (16MM, 35KV, 750V...)."""

from __future__ import annotations

import re
import unicodedata

# número + unidade; aceita "16MM", "16 mm", "16,5mm"
_SPEC_RE = re.compile(
    r"(?P<value>\d+(?:[.,]\d+)?)\s*(?P<unit>mm2|mm|kva|kv|kw|k|v|a|w|cm|m|pol|kg|l)(?![a-z])",
    re.IGNORECASE,
)

# Medidas que não vêm como número + unidade.
# 3/4, 1 1/4, 1.1/2 (só denominador de polegada: 127/220V não é fração)
_FRACAO_RE = re.compile(
    r"(?<![\d/])(?:(?P<inteiro>\d+)[ .\-])?(?P<num>\d{1,2})/(?P<den>2|4|8|16|32|64)(?!\d)"
)
_POLEGADA_RE = re.compile(r"(?<![\d/.,])(?P<value>\d+(?:[.,]\d+)?)\s*(?:\"|''|”)")
# 3x2,5mm: três vias
_VIAS_RE = re.compile(r"(?<!\d)(?P<value>\d+)\s*x\s*(?=\d+(?:[.,]\d+)?\s*mm)", re.IGNORECASE)
_POLOS_RE = re.compile(r"\b(?P<prefixo>mono|uni|bi|tri|tetra)polar(?:es)?\b", re.IGNORECASE)
_POLOS = {"mono": 1.0, "uni": 1.0, "bi": 2.0, "tri": 3.0, "tetra": 4.0}


def _strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )


def extract_specs(text: str) -> dict[str, set[float]]:
    """Devolve {unidade: {valores}} encontrados no texto.

    >>> extract_specs("Cabo flexível 16MM 750V")
    {'mm': {16.0}, 'v': {750.0}}
    >>> extract_specs('Disjuntor bipolar, eletroduto 3/4"')
    {'pol': {0.75}, 'polos': {2.0}}
    """
    text = _strip_accents(text)
    specs: dict[str, set[float]] = {}

    def add(unit: str, value: float) -> None:
        specs.setdefault(unit, set()).add(value)

    for m in _SPEC_RE.finditer(text):
        add(m.group("unit").lower(), float(m.group("value").replace(",", ".")))
    for m in _FRACAO_RE.finditer(text):
        num, den = int(m.group("num")), int(m.group("den"))
        if num < den:
            add("pol", int(m.group("inteiro") or 0) + num / den)
    for m in _POLEGADA_RE.finditer(text):
        add("pol", float(m.group("value").replace(",", ".")))
    for m in _VIAS_RE.finditer(text):
        add("vias", float(m.group("value")))
    for m in _POLOS_RE.finditer(text):
        add("polos", _POLOS[m.group("prefixo").lower()])
    return specs


def specs_compatible(a: dict[str, set[float]], b: dict[str, set[float]]) -> bool:
    """False se as duas descrições trazem a MESMA unidade com valores diferentes.

    Se só um lado informa a medida, não há conflito comprovado: a decisão fica
    para a similaridade de texto (e para a revisão humana, se o score for baixo).
    """
    for unit in a.keys() & b.keys():
        if a[unit].isdisjoint(b[unit]):
            return False
    return True


def missing_specs(
    wanted: dict[str, set[float]], candidates: list[dict[str, set[float]]]
) -> dict[str, set[float]]:
    """Medidas que a nota não informa e em que os candidatos divergem.

    >>> missing_specs({"v": {750.0}}, [{"mm": {10.0}}, {"mm": {16.0}}])
    {'mm': {16.0, 10.0}}
    """
    found: dict[str, list[set[float]]] = {}
    for specs in candidates:
        for unit, values in specs.items():
            if unit not in wanted:
                found.setdefault(unit, []).append(values)
    return {
        unit: set().union(*groups)
        for unit, groups in found.items()
        if any(groups[0].isdisjoint(g) for g in groups[1:])
    }
