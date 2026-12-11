import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from banco_preflight_pf124 import preparar,cargar
from visuales_navidad_pf119 import TEMAS,crear

class PF126(unittest.TestCase):
    def fotos(self,tema,destino):
        salida=[]
        for i,c in enumerate(("red","green","blue")):
            p=Path(destino)/f"{i}.png"
            Image.new("RGB",(500,700),c).save(p)
            salida.append((p,"Titular"))
        return salida
    def test_cambio_permiso_aunque_siga_habiendo_recursos(self):
        plan={"tema_id":"pf-prueba","formato":"short","escenas":[]}
        d1=[{"credito":"Titular","derechos_confirmados":True}]
        d2=[{"credito":"Otro titular","derechos_confirmados":True}]
        with tempfile.TemporaryDirectory() as d:
            preparar(plan,[],d,self.fotos,None,d1)
            with patch("visuales_autorizados.catalogo",return_value=d1):
                self.assertEqual(len(cargar(plan,d)[0]),3)
            with patch("visuales_autorizados.catalogo",return_value=d2):
                with self.assertRaisesRegex(RuntimeError,"declaración"):cargar(plan,d)
    def test_recuento_manipulado(self):
        plan={"tema_id":"pf-prueba","formato":"short","escenas":[]}
        d1=[{"credito":"Titular"}]
        with tempfile.TemporaryDirectory() as d,patch("visuales_autorizados.catalogo",return_value=d1):
            preparar(plan,[],d,self.fotos,None,d1)
            p=Path(d)/"manifest.json";r=json.loads(p.read_text())
            r["distintas"]=99;p.write_text(json.dumps(r))
            with self.assertRaisesRegex(RuntimeError,"recuento"):cargar(plan,d)
    def test_crew_sin_cifras_intermedias(self):
        self.assertNotIn("1.200"," ".join(TEMAS["fortnite-crew"][1]))
        self.assertNotIn("1.400"," ".join(TEMAS["fortnite-crew"][1]))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(crear("pf-nav26-fortnite-crew",d,"short",4)),4)
