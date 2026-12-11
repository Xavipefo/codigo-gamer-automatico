import unittest
from preparar_contenido import validar_tema,preparar
from editorial import cargar_elegibles,preparar_plan
from preflight_visual_pf120 import comprobar
class PF125Temas(unittest.TestCase):
    def test_nuevas_guias(self):
        catalogo={t["id"]:t for t in cargar_elegibles()}
        for ident in ["pf-nav26-steam-familias","pf-nav26-nintendo-prestamo","pf-nav26-ps-remote-pc","pf-nav26-xbox-play-anywhere","pf-nav26-minecraft-modos"]:
            with self.subTest(tema=ident):
                t=validar_tema(catalogo[ident])
                self.assertFalse(t["publicacion_automatica"])
                self.assertLessEqual(len(preparar(t)[0].split()),88)
                _,_,plan=preparar_plan(t,"short")
                self.assertGreaterEqual(comprobar(plan)["imagenes_validadas"],3)
