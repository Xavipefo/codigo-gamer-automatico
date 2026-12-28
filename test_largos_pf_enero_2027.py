"""PF enero: validar dos documentales originales y bloquear recopilación GTA."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from preparar_contenido import validar_tema
from visuales_navidad_pf119 import crear

BASE=Path(__file__).parent
IDs=("pf-enero27-largo-evolucion-graficos","pf-enero27-largo-evolucion-sonido")

def leer(path):
    return json.loads((BASE/path).read_text(encoding="utf-8"))

class TestPFLargosEnero2027(unittest.TestCase):
    def test_fuentes_catalogo_privacidad(self):
        plan=leer("colas/plan_largos_04_10_enero_2027.json")
        self.assertEqual(len(plan["slots"]),3)
        self.assertEqual(plan["subida"],"private")
        self.assertIs(plan["publicacion_publica_automatica"],False)
        self.assertIs(plan["programacion_automatica"],False)
        self.assertIs(plan["publicidad"],False)
        self.assertIs(plan["afiliacion"],False)
        catalogo=leer("temas_verificados.json")
        historia=leer("historial_publicados.json")
        for tema_id in IDs:
            with self.subTest(id=tema_id):
                t=next(x for x in catalogo if x["id"]==tema_id)
                validar_tema(t)
                self.assertEqual(t["formatos"],["largo"])
                self.assertEqual(t["estado"],"confirmado")
                self.assertIs(t["derechos_multimedia_confirmados"],True)
                self.assertEqual(t["banco_original"],"visuales_enero_2027.py")
                self.assertTrue(len(t["hechos"])>=7)
                # El historial es mutable: una producción correcta no debe romper CI.
                registros=[x for x in historia if x.get("tema_id")==tema_id
                           and x.get("formato")=="largo" and x.get("estado") in ("subido","publicado")]
                self.assertLessEqual(len(registros),1, "Documental duplicado")
        blocked=plan["slots"][-1]
        self.assertEqual(blocked["tema_id"],"gta6-historia-recopilacion-042-048")
        self.assertIs(blocked["puede_producirse"],False)
        self.assertFalse(any(x["id"]==blocked["tema_id"] for x in catalogo))

    def test_bancos_horizontales_distintos_sin_gameplay(self):
        for tema_id in IDs:
            with self.subTest(tema=tema_id), tempfile.TemporaryDirectory() as d:
                fotos=crear(tema_id,Path(d),"largo",10,escenas=[])
                self.assertEqual(len(fotos),10)
                hashes=set()
                for path,cred in fotos:
                    self.assertIn("original propia",cred)
                    with Image.open(path) as im:
                        self.assertEqual(im.size,(1280,720))
                        hashes.add(hashlib.sha256(im.tobytes()).hexdigest())
                self.assertEqual(len(hashes),10)
                with self.assertRaises(ValueError):
                    crear(tema_id,Path(d),"short",4)

if __name__=="__main__":
    unittest.main()
