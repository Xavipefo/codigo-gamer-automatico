import unittest
from unittest.mock import patch
from preflight_visual_pf120 import comprobar

class PF120(unittest.TestCase):
    def test_historia_intacta(self):
        def no(*args):
            raise AssertionError("No debe alterar historia")
        self.assertEqual(comprobar({"tema_id":"historia-gtavi-028","formato":"short"},no,no)["estado"],"historia_sin_cambios")
    def test_manual_bloqueado_antes_tts(self):
        p={"tema_id":"gta6-prueba","formato":"short"}
        def sin_fotos(*args):
            raise RuntimeError("No hay suficientes fotografías")
        with patch.dict("os.environ",{"PF_ROCKSTAR_MEDIA":"1"}):
            with self.assertRaisesRegex(RuntimeError,"No hay suficientes"):
                comprobar(p,sin_fotos,lambda p:[{"texto":"Una región concreta","tipo":"gancho"}])
    def test_mismos_contextos(self):
        p={"tema_id":"gta6-prueba","formato":"short"}
        def selector(plan,contextos):
            self.assertEqual(len(contextos),6)
            return [("foto.jpg","crédito","título")]*6
        with patch.dict("os.environ",{"PF_ROCKSTAR_MEDIA":"1"}):
            self.assertEqual(comprobar(p,selector,lambda p:[{"texto":"Una región concreta","tipo":"gancho"}])["fotos_distintas"],1)
