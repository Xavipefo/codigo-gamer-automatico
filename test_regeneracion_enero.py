import unittest
from preparar_regeneracion_enero import temas,version_id
from preparar_contenido import validar_tema
class TestRegeneracionEnero(unittest.TestCase):
    def test_lote(self):
        datos=temas()
        self.assertEqual(len(datos),15)
        self.assertEqual(sum(t["formatos"]==["short"] for t in datos.values()),14)
        self.assertTrue(all(t["publicacion_automatica"] is False for t in datos.values()))
        for ident,t in datos.items():
            validar_tema(t)
            self.assertEqual(version_id(ident),ident+"-v2")
        with self.assertRaises(ValueError):version_id("tema-ajeno")
    def test_largo(self):
        t=temas()["gta6-historia-recopilacion-042-048"]
        self.assertEqual(t["capitulos_recopilados"],[f"historia-gtavi-{n:03d}" for n in range(42,49)])
        self.assertGreaterEqual(sum(len(s.split()) for s in t["escenas_largas"]),650)
