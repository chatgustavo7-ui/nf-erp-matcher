from nf_matcher import match_all, review_table

catalog = [
    "Cabo flexivel 10mm 750V azul",
    "Cabo flexivel 16 mm 750 V azul",
    "Disjuntor tripolar 63A curva C",
    "Eletroduto corrugado 25mm",
]
nota = [
    "CABO FLEX 16MM 750V AZUL",
    "Cabo flexivel 35mm 750V azul",  # não existe no cadastro: a trava barra
    "Disjuntor tripolar 63A",
    "Tinta acrilica branca 18L",
    "Cabo flexivel 750V azul",  # sem bitola: duas opções, a pessoa decide
]

matches = match_all(nota, catalog)
for m in matches:
    print(f"{m.status:<20} {m.item!r} -> {m.candidate!r}  [{m.reason}]")

for m in matches:
    if m.alternatives:
        print("\n" + review_table(m))
