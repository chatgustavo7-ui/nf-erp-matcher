<img src=".github/assets/capa.png" alt="nf-matcher: Casa itens de nota fiscal sem confundir medidas." width="100%">

# nf-matcher

Casa as linhas de uma nota fiscal com o cadastro de itens do ERP, **sem confundir itens parecidos de medida diferente**.

> 🇬🇧 *Matches invoice lines to an ERP item catalog. A deterministic spec guard (e.g. `16MM`, `35KV`, `750V`) runs before text similarity, so near-identical items with a different gauge or voltage are never merged. Zero dependencies; embeddings are an optional plug-in.*

## O problema

Em orçamentos e notas de material elétrico, "Cabo flexível 16mm" e "Cabo flexível 10mm" são **quase o mesmo texto** e produtos totalmente diferentes. Casar só por similaridade (inclusive por embeddings) erra justamente nos casos caros: o modelo acha parecido o que não pode ser trocado.

## A solução

1. **Trava determinística de medidas.** Extrai número + unidade (`16MM`, `16 mm`, `2,5mm`, `750V`, `63A`...). Se as duas descrições trazem a mesma unidade com valores diferentes, o candidato é **descartado**, não importa quão parecido o texto seja.
2. **Similaridade de texto** só entre os candidatos que sobreviveram. O padrão é cosseno de trigramas de caracteres (somente biblioteca padrão); dá para plugar embeddings sem mexer na trava.
3. **Três saídas:** `ok` (score alto), `revisar` (um humano confirma) e `sem_correspondencia`. Na dúvida, o sistema pergunta em vez de chutar.

```text
$ PYTHONPATH=src python examples/demo.py
revisar              'CABO FLEX 16MM 750V AZUL'    -> 'Cabo flexivel 16 mm 750 V azul'  [similaridade 0.68, confirmar (2 barrado(s) por medida)]
sem_correspondencia  'Cabo flexivel 35mm 750V azul' -> None                              [melhor similaridade 0.00 (3 barrado(s) por medida)]
ok                   'Disjuntor tripolar 63A'      -> 'Disjuntor tripolar 63A curva C'  [similaridade 0.83]
sem_correspondencia  'Tinta acrilica branca 18L'   -> None                              [melhor similaridade 0.00]
```

## Uso

```python
from nf_matcher import match_item

m = match_item("CABO FLEXIVEL 16MM 750V", catalogo)
m.status, m.candidate, m.reason
```

Para embeddings: veja [`examples/embeddings_adapter.py`](examples/embeddings_adapter.py).

## Testes

```bash
PYTHONPATH=src python -m unittest discover -s tests -v   # 8 testes, sem dependências
```

## Sobre este repositório

É uma **demonstração mínima e original** da técnica que uso em um sistema privado de validação de notas fiscais contra ERP (o código desse sistema é de cliente e não é público). Aqui só há dados fictícios. Construído por [Gustavo Vitória de Camargo](https://github.com/chatgustavo7-ui), criador da [KRYPTA](https://krypta.online).

Licença: MIT.
