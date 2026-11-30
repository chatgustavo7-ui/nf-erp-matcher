from nf_matcher import match_all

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
]

for m in match_all(nota, catalog):
    print(f"{m.status:<20} {m.item!r} -> {m.candidate!r}  [{m.reason}]")
