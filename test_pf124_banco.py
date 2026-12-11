import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from banco_preflight_pf124 import preparar,cargar
from visuales_navidad_pf119 import etiqueta_escena
class PF124(unittest.TestCase):
    def test_mismos_archivos_y_guion(self):
        plan={"tema_id":"pf-nav26-prueba","formato":"short","escenas":[]}
        def crear(t,d,f,n,escenas=None):
            rutas=[]
            for i,c in enumerate(("red","green","blue")):
                p=Path(d)/f"{i}.png"
                Image.new("RGB",(500,700),c).save(p)
                rutas.append((p,"Original"))
            return rutas
        with tempfile.TemporaryDirectory() as d,patch("visuales_autorizados.catalogo",return_value=[]):
            preparar(plan,[],d,None,crear,[])
            r,originales=cargar(plan,d)
            self.assertEqual(len(r),3)
            self.assertTrue(originales)
            with self.assertRaises(RuntimeError):cargar({**plan,"formato":"largo"},d)
            Path(r[0][0]).write_bytes(b"alterada")
            with self.assertRaisesRegex(RuntimeError,"modificado"):cargar(plan,d)
    def test_etiqueta_no_ajena(self):
        self.assertEqual(etiqueta_escena({"texto":"Los trofeos de tu cuenta"},("Horas de juego","Trofeos"),"Resumen"),"Trofeos")
        self.assertEqual(etiqueta_escena({"texto":"Suscríbete al canal"},("Horas de juego","Trofeos"),"Resumen"),"Resumen")
