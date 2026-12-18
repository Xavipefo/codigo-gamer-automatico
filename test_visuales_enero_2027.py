"""Validación audiovisual de conceptos técnicos PF enero, sin producir ni subir."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from visuales_enero_2027 import TEMAS, crear
from visuales_navidad_pf119 import crear as crear_por_preflight


class TestBancoEnero(unittest.TestCase):
    def test_tres_bancos_originales_relevantes_y_distintos(self):
        self.assertEqual(set(TEMAS),{
            "pf-enero27-general-03","pf-enero27-general-04","pf-enero27-general-10","pf-enero27-general-11",
            "pf-enero27-general-05","pf-enero27-general-06","pf-enero27-general-14","pf-enero27-general-15","pf-enero27-general-16"
        })
        for tema in TEMAS:
            with self.subTest(tema=tema), tempfile.TemporaryDirectory() as d:
                fichas=crear_por_preflight(tema,Path(d),"short",7,escenas=[])
                self.assertEqual(len(fichas),7)
                huellas=set()
                for fichero,credito in fichas:
                    self.assertIn("Ilustración original propia",credito)
                    with Image.open(fichero) as im:
                        self.assertEqual(im.size,(720,1280))
                        self.assertEqual(im.mode,"RGB")
                        huellas.add(hashlib.sha256(im.tobytes()).hexdigest())
                self.assertEqual(len(huellas),7)

    def test_sin_uso_falso_de_gameplay_ni_documentales(self):
        for tema in TEMAS:
            with self.subTest(tema=tema), tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):
                    crear(tema,Path(d),"largo",4)
        self.assertEqual(crear("historia-gtavi-042",Path("."),"short",4),[])

if __name__=="__main__":
    unittest.main()
