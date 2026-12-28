<img src=".github/assets/capa.png" alt="GVC Match: Casa itens de nota fiscal sem confundir medidas." width="100%">

# GVC Match

Casa as linhas de uma nota fiscal com o cadastro de itens do ERP, **sem confundir itens parecidos de medida diferente**.

> 🇬🇧 *Matches invoice lines to an ERP item catalog. A deterministic spec guard (e.g. `16MM`, `35KV`, `750V`) runs before text similarity, so near-identical items with a different gauge or voltage are never merged. Zero dependencies; embeddings are an optional plug-in. When the invoice omits the measurement that tells candidates apart, nothing is picked automatically: it returns `revisar` (review) with the reason, the candidates side by side and the exact question to take back to the supplier.*

## O problema

Em orçamentos e notas de material elétrico, "Cabo flexível 16mm" e "Cabo flexível 10mm" são **quase o mesmo texto** e produtos totalmente diferentes. Casar só por similaridade (inclusive por embeddings) erra justamente nos casos caros: o modelo acha parecido o que não pode ser trocado.

## A solução

1. **Trava determinística de medidas.** Extrai número + unidade (`16MM`, `16 mm`, `2,5mm`, `750V`, `63A`...). Se as duas descrições trazem a mesma unidade com valores diferentes, o candidato é **descartado**, não importa quão parecido o texto seja.
2. **Similaridade de texto** só entre os candidatos que sobreviveram. O padrão é cosseno de trigramas de caracteres (somente biblioteca padrão); dá para plugar embeddings sem mexer na trava.
3. **Medida ausente não vira palpite.** Se a nota não traz a bitola e o cadastro tem o mesmo cabo em 10 mm e 16 mm, o resultado é `revisar`, com o motivo, os candidatos lado a lado e a pergunta exata para levar ao fornecedor. Só segue sozinho quando o restante da descrição já aponta um único item.
4. **Três saídas:** `ok` (score alto), `revisar` (um humano confirma) e `sem_correspondencia`. Na dúvida, o sistema pergunta em vez de chutar.

```text
$ PYTHONPATH=src python examples/demo.py
revisar              'CABO FLEX 16MM 750V AZUL' -> 'Cabo flexivel 16 mm 750 V azul'  [similaridade 0.68, confirmar (2 barrado(s) por medida)]
sem_correspondencia  'Cabo flexivel 35mm 750V azul' -> None  [melhor similaridade 0.00 (3 barrado(s) por medida)]
ok                   'Disjuntor tripolar 63A' -> 'Disjuntor tripolar 63A curva C'  [similaridade 0.83]
sem_correspondencia  'Tinta acrilica branca 18L' -> None  [melhor similaridade 0.00]
revisar              'Cabo flexivel 750V azul' -> 'Cabo flexivel 10mm 750V azul'  [medida ausente na nota (mm: 10 ou 16), 2 candidatos]

nota: Cabo flexivel 750V azul
motivo: medida ausente na nota (mm: 10 ou 16), 2 candidatos
#  candidato                       mm  v
1  Cabo flexivel 10mm 750V azul    10  750
2  Cabo flexivel 16 mm 750 V azul  16  750
perguntar ao fornecedor: Em "Cabo flexivel 750V azul", qual é a medida em mm: 10 ou 16?
```

## Uso

```python
from nf_matcher import match_item, review_table, supplier_question

m = match_item("Cabo flexivel 750V azul", catalogo)
m.status, m.candidate, m.reason
m.alternatives          # candidatos que só a medida ausente separa
print(review_table(m))  # os mesmos, lado a lado
supplier_question(m)    # 'Em "Cabo flexivel 750V azul", qual é a medida em mm: 10 ou 16?' (lang="en" para inglês)
```

Para embeddings: veja [`examples/embeddings_adapter.py`](examples/embeddings_adapter.py).

## Testes

```bash
PYTHONPATH=src python -m unittest discover -s tests -v   # 19 testes, sem dependências
```

## Sobre este repositório

É uma **demonstração mínima e original** da técnica que uso em um sistema privado de validação de notas fiscais contra ERP (o código desse sistema é de cliente e não é público). Aqui só há dados fictícios. Construído por [Gustavo Vitória de Camargo](https://github.com/chatgustavo7-ui), criador da [KRYPTA](https://krypta.online).

Licença: MIT.
