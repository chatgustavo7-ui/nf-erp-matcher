"""Similaridade de texto + escolha do melhor item do cadastro."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable, Iterable

from .specs import extract_specs, missing_specs, specs_compatible

Similarity = Callable[[str, str], float]

# Como perguntar cada medida ao fornecedor: (português, inglês)
_MEDIDAS = {
    "mm": ("a medida em mm", "the size in mm"), "mm2": ("a seção em mm²", "the cross-section in mm²"),
    "cm": ("a medida em cm", "the size in cm"), "m": ("o comprimento em m", "the length in m"),
    "pol": ("a medida em polegadas", "the size in inches"), "v": ("a tensão em V", "the voltage in V"),
    "kv": ("a tensão em kV", "the voltage in kV"), "a": ("a corrente em A", "the current in A"),
    "w": ("a potência em W", "the power in W"), "kw": ("a potência em kW", "the power in kW"),
    "kva": ("a potência em kVA", "the power in kVA"), "k": ("a temperatura de cor em K", "the colour temperature in K"),
    "kg": ("o peso em kg", "the weight in kg"), "l": ("o volume em litros", "the volume in litres"),
    "polos": ("o número de polos", "the number of poles"), "vias": ("o número de vias", "the number of cores"),
}
_STOPWORDS = {"de", "da", "do", "com", "para", "e", "a", "o", "em", "un", "und"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    tokens = [t for t in re.findall(r"[a-z0-9]+", text) if t not in _STOPWORDS]
    return " ".join(tokens)


def _trigrams(text: str) -> Counter:
    if not text:
        return Counter()
    padded = f"  {text} "
    return Counter(padded[i : i + 3] for i in range(len(padded) - 2))


def trigram_cosine(a: str, b: str) -> float:
    """Similaridade padrão: cosseno de trigramas de caracteres, só stdlib.

    É plugável: passe `similarity=` com um adaptador de embeddings
    (veja examples/embeddings_adapter.py) sem mudar a trava de medidas.
    """
    ta, tb = _trigrams(normalize(a)), _trigrams(normalize(b))
    dot = sum(ta[k] * tb[k] for k in ta.keys() & tb.keys())
    norm = math.sqrt(sum(v * v for v in ta.values())) * math.sqrt(
        sum(v * v for v in tb.values())
    )
    return dot / norm if norm else 0.0


@dataclass(frozen=True)
class Match:
    item: str
    candidate: str | None
    score: float
    status: str  # "ok" | "revisar" | "sem_correspondencia"
    reason: str
    # Candidatos que só a medida ausente separa, do mais para o menos parecido.
    alternatives: tuple[str, ...] = ()


def match_item(
    item: str,
    catalog: Iterable[str],
    *,
    similarity: Similarity = trigram_cosine,
    accept: float = 0.75,
    review: float = 0.45,
    margin: float = 0.15,
) -> Match:
    """Escolhe o melhor item do cadastro para uma linha da nota.

    1. Trava determinística: descarta candidatos com medida conflitante.
    2. Similaridade de texto entre os que sobraram.
    3. Medida ausente: se a nota não informa uma medida e candidatos parecidos
       (até `margin` do melhor score) divergem justamente nela, nada é escolhido
       sozinho. Vai para "revisar", com todos em `alternatives`.
    4. Score alto = "ok"; médio = "revisar" (humano decide); baixo = sem match.
    """
    wanted = extract_specs(item)
    blocked = 0
    scored: list[tuple[float, str]] = []
    for candidate in catalog:
        if not specs_compatible(wanted, extract_specs(candidate)):
            blocked += 1
            continue
        scored.append((similarity(item, candidate), candidate))

    if not scored:
        why = (
            f"{blocked} candidato(s) barrado(s) pela trava de medidas"
            if blocked
            else "cadastro vazio"
        )
        return Match(item, None, 0.0, "sem_correspondencia", why)

    scored.sort(key=lambda pair: pair[0], reverse=True)  # estável: empate mantém a ordem do cadastro
    score, candidate = scored[0]
    note = f" ({blocked} barrado(s) por medida)" if blocked else ""
    if score >= review:
        close = [c for s, c in scored if s >= max(review, score - margin)]
        missing = missing_specs(wanted, [extract_specs(c) for c in close])
        if missing:
            options = tuple(c for c in close if missing.keys() & extract_specs(c).keys())
            what = "; ".join(
                f"{unit}: {' ou '.join(f'{v:g}' for v in sorted(values))}"
                for unit, values in sorted(missing.items())
            )
            why = f"medida ausente na nota ({what}), {len(options)} candidatos{note}"
            return Match(item, options[0], score, "revisar", why, options)
    if score >= accept:
        return Match(item, candidate, score, "ok", f"similaridade {score:.2f}{note}")
    if score >= review:
        return Match(
            item, candidate, score, "revisar", f"similaridade {score:.2f}, confirmar{note}"
        )
    return Match(
        item, None, score, "sem_correspondencia", f"melhor similaridade {score:.2f}{note}"
    )


def match_all(items: Iterable[str], catalog: Iterable[str], **kwargs) -> list[Match]:
    catalog_list = list(catalog)
    return [match_item(i, catalog_list, **kwargs) for i in items]


def review_table(match: Match) -> str:
    """Candidatos lado a lado, com as medidas de cada um, para a pessoa decidir."""
    options = match.alternatives or ((match.candidate,) if match.candidate else ())
    specs = [extract_specs(o) for o in options]
    units = sorted({u for s in specs for u in s})
    rows = [["#", "candidato", *units]]
    for n, (option, spec) in enumerate(zip(options, specs), 1):
        rows.append([str(n), option, *(" / ".join(f"{v:g}" for v in sorted(spec.get(u, ()))) or "-" for u in units)])
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    lines = ["  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
    question = supplier_question(match)
    ask = [f"perguntar ao fornecedor: {question}"] if question else []
    return "\n".join([f"nota: {match.item}", f"motivo: {match.reason}", *lines, *ask])


def _valor(unit: str, value: float) -> str:
    """0.75 polegada vira 3/4 e 1.25 vira 1 1/4, como o fornecedor escreve."""
    frac = Fraction(value).limit_denominator(64)
    if unit != "pol" or frac.denominator == 1:
        return f"{value:g}"
    whole, rest = divmod(frac.numerator, frac.denominator)
    return f"{whole} {rest}/{frac.denominator}" if whole else str(frac)


def supplier_question(match: Match, lang: str = "pt") -> str | None:
    """A pergunta exata para levar ao fornecedor. None quando não falta medida.

    >>> supplier_question(match_item("Cabo 750V", ["Cabo 10mm 750V", "Cabo 16mm 750V"]))
    'Em "Cabo 750V", qual é a medida em mm: 10 ou 16?'
    """
    if lang not in ("pt", "en"):
        raise ValueError(f"idioma não suportado: {lang!r}")
    missing = missing_specs(extract_specs(match.item), [extract_specs(a) for a in match.alternatives])
    if not missing:
        return None
    pt = lang == "pt"
    parts = []
    for unit, values in sorted(missing.items()):
        name = _MEDIDAS.get(unit, (f"a medida em {unit}", f"the size in {unit}"))[0 if pt else 1]
        *first, last = (_valor(unit, v) for v in sorted(values))
        parts.append(f"{name}: {', '.join(first)} {'ou' if pt else 'or'} {last}")
    asked = "; ".join(parts)
    return f'Em "{match.item}", qual é {asked}?' if pt else f'For "{match.item}", what is {asked}?'
