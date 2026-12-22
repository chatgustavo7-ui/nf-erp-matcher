"""Similaridade de texto + escolha do melhor item do cadastro."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Iterable

from .specs import extract_specs, specs_compatible

Similarity = Callable[[str, str], float]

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


def match_item(
    item: str,
    catalog: Iterable[str],
    *,
    similarity: Similarity = trigram_cosine,
    accept: float = 0.75,
    review: float = 0.45,
) -> Match:
    """Escolhe o melhor item do cadastro para uma linha da nota.

    1. Trava determinística: descarta candidatos com medida conflitante.
    2. Similaridade de texto entre os que sobraram.
    3. Score alto = "ok"; médio = "revisar" (humano decide); baixo = sem match.
    """
    wanted = extract_specs(item)
    blocked = 0
    best: tuple[float, str] | None = None
    for candidate in catalog:
        if not specs_compatible(wanted, extract_specs(candidate)):
            blocked += 1
            continue
        score = similarity(item, candidate)
        if best is None or score > best[0]:
            best = (score, candidate)

    if best is None:
        why = (
            f"{blocked} candidato(s) barrado(s) pela trava de medidas"
            if blocked
            else "cadastro vazio"
        )
        return Match(item, None, 0.0, "sem_correspondencia", why)

    score, candidate = best
    note = f" ({blocked} barrado(s) por medida)" if blocked else ""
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
