import unittest
from unittest.mock import patch
from banco_multimedia_pf127 import recursos,cobertura,exigir_cobertura,elegir_indice,Extraer
from preflight_visual_pf120 import comprobar
from visuales_autorizados import catalogo,creditos_para_descripcion

class PF127(unittest.TestCase):
    def test_banco_real_por_tema(self):
        xbox=recursos("pf-nav26-xbox-devkit")
        self.assertEqual(len(xbox),6)
        self.assertEqual(recursos("pf-nav26-xbox-devkit-pf126-corregido"),xbox)
        self.assertEqual(recursos("pf-nav26-minecraft-hielo"),[])
        self.assertEqual(sum(x["url"].startswith("https://upload.wikimedia.org/") for x in xbox),3)
        self.assertEqual(sum(x.get("proveedor")=="documentacion_abierta" for x in xbox),3)
        self.assertTrue(exigir_cobertura("pf-nav26-xbox-devkit",xbox))

    def test_hardware_no_prueba_dev_mode(self):
        fichas=[x for x in recursos("pf-nav26-xbox-devkit") if x["tipo_material"]=="foto_real"]
        faltan=cobertura("pf-nav26-xbox-devkit",fichas)
        self.assertIn(["modo de desarrollo","dev mode"],faltan)
        self.assertIn(["sombreadores","shaders"],faltan)
        with self.assertRaises(RuntimeError):
            exigir_cobertura("pf-nav26-xbox-devkit",fichas)

    def test_cobertura_y_escenas_concretas(self):
        fichas=[{"etiquetas":["hielo compacto"]},{"etiquetas":["ladrillos de nieve"]},{"etiquetas":["calcita"]}]
        tema="pf-nav26-minecraft-hielo"
        self.assertTrue(exigir_cobertura(tema,fichas))
        self.assertEqual(elegir_indice(fichas,"Los ladrillos de calcita",[0],tema),2)
        self.assertEqual(elegir_indice(fichas,"La nieve permite construir",[2],tema),1)
        with self.assertRaises(RuntimeError):
            elegir_indice(fichas[:2],"La calcita permite construir",[],tema)

    def test_produccion_bloqueada_sin_recursos(self):
        with patch.dict("os.environ",{"PF127_BANCO_REAL":"1","PF_IMAGENES_JSON":""}):
            with self.assertRaisesRegex(RuntimeError,"recursos reales"):
                comprobar({"tema_id":"pf-nav26-minecraft-hielo","formato":"short"},persistir=True)

    def test_creditos_con_licencia(self):
        with patch.dict("os.environ",{"PF127_BANCO_REAL":"1","PF_IMAGENES_JSON":""}),patch("visuales_autorizados._validar_url_descarga"):
            self.assertEqual(len(catalogo("pf-nav26-xbox-devkit")),6)
            creditos=creditos_para_descripcion("pf-nav26-xbox-devkit")
            self.assertEqual(sum("creativecommons.org/licenses/by/" in x for x in creditos),5)
            self.assertTrue(any("MIT License" in x and "Microsoft Corporation" in x for x in creditos))

    def test_candidatos_no_se_autorizan(self):
        p=Extraer()
        p.feed('<img src="https://example.org/captura.jpg" alt="Frostbite">')
        p.feed('<img src="https://example.org/otra.jpg" alt><meta property="og:image" content>')
        self.assertEqual(p.items,[("https://example.org/captura.jpg","Frostbite"),("https://example.org/otra.jpg","")])
        self.assertEqual(recursos("pf-nav26-minecraft-frostbite"),[])
