import unittest
from editorial import cargar_elegibles,preparar_plan
from preflight_visual_pf120 import comprobar
class PF122(unittest.TestCase):
    def test_cuatro_sustitutos_reales(self):
        temas={t["id"]:t for t in cargar_elegibles()}
        for ident in ["pf-nav26-ps-wrapup","pf-nav26-xbox-gamepass-dic","pf-nav26-minecraft-frostbite","pf-nav26-xbox-devkit"]:
            _,_,plan=preparar_plan(temas[ident],"short")
            r=comprobar(plan)
            self.assertGreaterEqual(r["imagenes_validadas"],3)
            self.assertTrue(r["ilustraciones_especificas"])
    def test_sin_recursos_no_aprueba(self):
        with self.assertRaises(RuntimeError):
            comprobar({"tema_id":"pf-sin-recursos","formato":"short","escenas":[]})
