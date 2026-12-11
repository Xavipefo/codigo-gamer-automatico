import unittest
from unittest.mock import patch
from revision_privada_pf147 import referencias,es_piloto
from visuales_autorizados import catalogo
from banco_multimedia_pf127 import exigir_cobertura

class PF147(unittest.TestCase):
    def test_pilotos_aislados(self):
        for tema in ("pf-nav26-minecraft-hielo-pf147-piloto","pf-nav26-minecraft-frostbite-pf147-piloto"):
            with patch.dict("os.environ",{"PF147_REVISION_PRIVADA":"0"}):
                with self.assertRaises(RuntimeError):catalogo(tema)
            with patch.dict("os.environ",{"PF147_REVISION_PRIVADA":"1"}),patch("visuales_autorizados._validar_url_descarga"):
                fichas=catalogo(tema)
                self.assertEqual(len(fichas),3)
                self.assertTrue(all(x["derechos_confirmados"] is False and x["origen"]=="referencia_editorial" for x in fichas))
                self.assertTrue(exigir_cobertura(tema,fichas))
                self.assertFalse(es_piloto(tema.removesuffix("-pf147-piloto")))
    def test_no_promover_referencias(self):
        with patch.dict("os.environ",{"PF147_REVISION_PRIVADA":"1","PF127_BANCO_REAL":"1","PF_IMAGENES_JSON":"","PF_CLIPS_JSON":""}):
            self.assertEqual(catalogo("pf-nav26-minecraft-frostbite"),[])
