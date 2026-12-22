import unittest

from nf_matcher import extract_specs, match_all, match_item, specs_compatible
from nf_matcher.matcher import trigram_cosine

CATALOG = [
    "Cabo flexivel 10mm 750V azul",
    "Cabo flexivel 16 mm 750 V azul",
    "Cabo flexivel 25mm 750V azul",
    "Disjuntor tripolar 63A curva C",
    "Eletroduto corrugado 25mm",
]


class SpecsTest(unittest.TestCase):
    def test_extrai_medidas_com_e_sem_espaco(self):
        self.assertEqual(extract_specs("Cabo 16MM 750V"), {"mm": {16.0}, "v": {750.0}})
        self.assertEqual(extract_specs("Cabo 16 mm 750 V"), {"mm": {16.0}, "v": {750.0}})

    def test_virgula_decimal(self):
        self.assertEqual(extract_specs("Fio 2,5mm"), {"mm": {2.5}})

    def test_nao_confunde_palavra_com_unidade(self):
        # "10 metros" e "5 azul" não são medidas de mm / v / a
        self.assertEqual(extract_specs("Fita 10 metros azul"), {})

    def test_conflito_so_quando_mesma_unidade_difere(self):
        self.assertFalse(specs_compatible({"mm": {16.0}}, {"mm": {10.0}}))
        self.assertTrue(specs_compatible({"mm": {16.0}}, {"v": {750.0}}))
        self.assertTrue(specs_compatible({}, {"mm": {10.0}}))


class MatchTest(unittest.TestCase):
    def test_escolhe_a_bitola_certa(self):
        m = match_item("CABO FLEXIVEL 16MM 750V AZUL", CATALOG)
        self.assertEqual(m.candidate, "Cabo flexivel 16 mm 750 V azul")
        self.assertEqual(m.status, "ok")

    def test_trava_impede_casar_bitola_diferente_mesmo_muito_parecido(self):
        sem_16 = [c for c in CATALOG if "16" not in c]
        m = match_item("Cabo flexivel 16mm 750V azul", sem_16)
        # o texto é quase idêntico ao de 10mm e 25mm, mas a medida conflita
        self.assertIsNone(m.candidate)
        self.assertEqual(m.status, "sem_correspondencia")
        self.assertIn("barrado", m.reason)

    def test_sem_medida_casa_pelo_texto(self):
        m = match_item("Disjuntor tripolar", CATALOG)
        self.assertEqual(m.candidate, "Disjuntor tripolar 63A curva C")
        self.assertIn(m.status, {"ok", "revisar"})

    def test_item_sem_relacao(self):
        m = match_item("Tinta acrilica branca 18L", CATALOG)
        self.assertEqual(m.status, "sem_correspondencia")

    def test_texto_vazio_ou_so_stopwords_nao_casa(self):
        self.assertEqual(trigram_cosine("", ""), 0.0)
        self.assertEqual(trigram_cosine("de da", "para"), 0.0)
        m = match_item("", ["", "Cabo flexivel 16 mm 750 V azul"])
        self.assertIsNone(m.candidate)
        self.assertEqual(m.status, "sem_correspondencia")

    def test_match_all_aceita_iterador_como_catalogo(self):
        items = ["CABO FLEXIVEL 16MM 750V AZUL", "Disjuntor tripolar 63A"]
        matches = match_all(items, (c for c in CATALOG))
        self.assertEqual(matches[0].candidate, "Cabo flexivel 16 mm 750 V azul")
        self.assertEqual(matches[1].candidate, "Disjuntor tripolar 63A curva C")


if __name__ == "__main__":
    unittest.main()
