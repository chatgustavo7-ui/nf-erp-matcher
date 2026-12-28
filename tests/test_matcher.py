import unittest

from nf_matcher import extract_specs, match_all, match_item, review_table, specs_compatible, supplier_question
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


class MedidaAusenteTest(unittest.TestCase):
    def test_nao_escolhe_bitola_sozinho(self):
        # Antes devolvia "ok" com o cabo de 10mm: um palpite com cara de certeza.
        m = match_item("Cabo flexivel 750V azul", CATALOG)
        self.assertEqual(m.status, "revisar")
        self.assertIn("mm: 10 ou 16 ou 25", m.reason)
        self.assertEqual(set(m.alternatives), {c for c in CATALOG if c.startswith("Cabo")})

    def test_mostra_os_candidatos_lado_a_lado(self):
        texto = review_table(match_item("Cabo flexivel 750V azul", CATALOG))
        self.assertIn("medida ausente", texto)
        for bitola in ("10", "16", "25"):
            self.assertRegex(texto, rf"(?m)^\d  Cabo .*\s{bitola}\s+750$")

    def test_ordem_do_cadastro_nao_muda_a_decisao(self):
        for catalogo in (CATALOG, CATALOG[::-1]):
            self.assertEqual(match_item("Cabo flexivel 750V azul", catalogo).status, "revisar")

    def test_segue_automatico_quando_so_existe_uma_opcao(self):
        m = match_item("Disjuntor tripolar curva C", CATALOG)
        self.assertEqual((m.status, m.alternatives), ("ok", ()))

    def test_segue_automatico_quando_a_nota_informa_a_medida(self):
        m = match_item("Cabo flexivel 16mm 750V azul", CATALOG)
        self.assertEqual((m.status, m.candidate), ("ok", "Cabo flexivel 16 mm 750 V azul"))

    def test_item_diferente_no_texto_nao_vira_alternativa(self):
        m = match_item("Disjuntor tripolar curva C", CATALOG + ["Disjuntor monopolar 20A curva B residencial"])
        self.assertEqual(m.status, "ok")


class MedidasSemUnidadeTest(unittest.TestCase):
    """Polegada, polos, vias e temperatura de cor também separam itens."""

    def test_nunca_casa_medida_diferente(self):
        for nota, cadastro in [
            ("Eletroduto PVC rosca 3/4", 'Eletroduto PVC rosca 1/2"'),
            ("Eletroduto PVC rosca 3/4", 'Eletroduto PVC rosca 1"'),
            ('Eletroduto PVC rosca 1 1/4"', 'Eletroduto PVC rosca 1/4"'),
            ("Disjuntor bipolar 40A curva C", "Disjuntor tripolar 40A curva C"),
            ("Cabo PP 3x2,5mm 750V", "Cabo PP 2x2,5mm 750V"),
            ("Lampada LED 9W 6500K", "Lampada LED 9W 3000K"),
        ]:
            with self.subTest(nota=nota, cadastro=cadastro):
                self.assertEqual(match_item(nota, [cadastro]).status, "sem_correspondencia")

    def test_mesma_medida_escrita_de_outro_jeito_continua_casando(self):
        for nota, cadastro in [
            ("Eletroduto PVC rosca 3/4", 'Eletroduto PVC rosca 3/4"'),
            ("Eletroduto PVC rosca 1.1/4", 'Eletroduto PVC rosca 1 1/4"'),
            ("Cabo PP 3 x 2,5 mm 750V", "Cabo PP 3x2,5mm 750V"),
        ]:
            with self.subTest(nota=nota, cadastro=cadastro):
                self.assertEqual(match_item(nota, [cadastro]).candidate, cadastro)

    def test_tensao_dupla_nao_e_fracao(self):
        self.assertEqual(extract_specs("Chuveiro 127/220V"), {"v": {220.0}})


class PerguntaAoFornecedorTest(unittest.TestCase):
    def test_pergunta_so_o_que_falta(self):
        m = match_item("Cabo flexivel 750V azul", CATALOG)
        self.assertEqual(supplier_question(m), 'Em "Cabo flexivel 750V azul", qual é a medida em mm: 10, 16 ou 25?')
        self.assertEqual(supplier_question(m, "en"), 'For "Cabo flexivel 750V azul", what is the size in mm: 10, 16 or 25?')
        self.assertIn("perguntar ao fornecedor: Em ", review_table(m))

    def test_ordem_do_cadastro_nao_muda_a_pergunta(self):
        perguntas = {supplier_question(match_item("Cabo flexivel 750V azul", c)) for c in (CATALOG, CATALOG[::-1])}
        self.assertEqual(len(perguntas), 1)

    def test_polegada_sai_como_fracao(self):
        m = match_item("Eletroduto PVC rosca", ['Eletroduto PVC rosca 3/4"', 'Eletroduto PVC rosca 1 1/4"', 'Eletroduto PVC rosca 1"'])
        self.assertEqual(supplier_question(m), 'Em "Eletroduto PVC rosca", qual é a medida em polegadas: 3/4, 1 ou 1 1/4?')

    def test_sem_medida_ausente_nao_ha_pergunta(self):
        for item in ("Cabo flexivel 16mm 750V azul", "Tinta acrilica branca 18L"):
            m = match_item(item, CATALOG)
            self.assertIsNone(supplier_question(m))
            self.assertNotIn("perguntar", review_table(m))

    def test_idioma_desconhecido_e_erro(self):
        with self.assertRaises(ValueError):
            supplier_question(match_item("Cabo flexivel 750V azul", CATALOG), "fr")


if __name__ == "__main__":
    unittest.main()
