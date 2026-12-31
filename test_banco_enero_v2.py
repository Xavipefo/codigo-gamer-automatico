import unittest
from banco_enero_v2 import temas,recursos
class TestBancoEneroV2(unittest.TestCase):
    def test_fuentes(self):
        self.assertEqual(len(temas()),7)
        self.assertEqual(temas()["pf-enero27-general-01"]["appid"],4439240)
        self.assertIsNone(temas()["pf-enero27-general-07"]["appid"])
    def test_candidatos_no_promovidos(self):
        self.assertEqual(recursos("tema-no-autorizado","clips"),[])
        for ident in temas():
            for tipo in ("imagenes","clips"):
                self.assertTrue(all(x["derechos_confirmados"] is True and x["tema"]==ident for x in recursos(ident,tipo)))
