"""Extração e comparação de medidas (16MM, 35KV, 750V...)."""

from __future__ import annotations

import re
import unicodedata

# número + unidade; aceita "16MM", "16 mm", "16,5mm"
_SPEC_RE = re.compile(
    r"(?P<value>\d+(?:[.,]\d+)?)\s*(?P<unit>mm2|mm|kva|kv|kw|v|a|w|cm|m|pol|kg|l)(?![a-z])",
    re.IGNORECASE,
)


def _strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )


def extract_specs(text: str) -> dict[str, set[float]]:
    """Devolve {unidade: {valores}} encontrados no texto.

    >>> extract_specs("Cabo flexível 16MM 750V")
    {'mm': {16.0}, 'v': {750.0}}
    """
    specs: dict[str, set[float]] = {}
    for m in _SPEC_RE.finditer(_strip_accents(text)):
        unit = m.group("unit").lower()
        value = float(m.group("value").replace(",", "."))
        specs.setdefault(unit, set()).add(value)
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
