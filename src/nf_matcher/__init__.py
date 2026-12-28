"""Casamento de itens de nota fiscal com o cadastro do ERP.

A ideia central: uma trava determinística de medidas roda ANTES da similaridade
de texto. Itens parecidos mas de bitola ou tensão diferente nunca são casados.
"""

from .matcher import Match, match_all, match_item, review_table, supplier_question
from .specs import extract_specs, specs_compatible

__all__ = ["Match", "match_item", "match_all", "review_table", "supplier_question", "extract_specs", "specs_compatible"]
