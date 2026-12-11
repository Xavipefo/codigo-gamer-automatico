import tempfile,unittest
from pathlib import Path
from PIL import Image
from validar_banco_pf121 import inventario
class PF121(unittest.TestCase):
    def test_inventario_regiones_y_similares(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for x in ("a.jpg","b.jpg"):Image.new("RGB",(500,700),"navy").save(p/x)
            r=inventario({"imagenes":[{"archivo":"a.jpg","categoria":"port"},{"archivo":"b.jpg","categoria":"port"}]},p)
            self.assertEqual(r["categorias"],{"port":2})
            self.assertEqual(r["recursos"][1]["similares"],["a.jpg"])
    def test_no_ruta_externa(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                inventario({"imagenes":[{"archivo":"../a.jpg","categoria":"port"}]},d)
