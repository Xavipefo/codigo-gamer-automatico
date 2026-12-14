"""PF-167: pruebas de selección de pantallas y conservación local."""
import hashlib,io,os,tempfile,unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import preparar_wrapup_pf167 as w
from banco_multimedia_pf127 import exigir_cobertura

class WrapupPF167(unittest.TestCase):
    def test_paneles_independientes_sin_duplicar(self):
        im=Image.new("RGB",(1900,470),"black")
        d=ImageDraw.Draw(im)
        d.rectangle((0,0,949,469),fill="red")
        d.rectangle((950,0,1899,469),fill="blue")
        paneles=[
          {"caja":[0,0,1000,500],"etiquetas":["wrap-up","trofeos"],"certeza":"alta"},
          {"caja":[0,500,1000,1000],"etiquetas":["wrap-up","horas de juego"],"certeza":"alta"},
          {"caja":[0,0,1000,1000],"etiquetas":["wrap-up"],"certeza":"alta"},
          {"caja":[0,0,1000,500],"etiquetas":["wrap-up"],"certeza":"baja"},
        ]
        fotos=list(w.recortes(im,paneles,True))
        self.assertEqual(len(fotos),2)
        self.assertEqual(fotos[0][0].getpixel((0,0)),(255,0,0))
        self.assertEqual(fotos[1][0].getpixel((0,0)),(0,0,255))
    def test_minimo_y_cache(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"RUNNER_TEMP":d,"PF147_REVISION_PRIVADA":"1","PF167_WRAPUP_MANUAL":"1"}):
            with self.assertRaises(RuntimeError):
                exigir_cobertura(w.TEMA,[{"etiquetas":["wrap-up","trofeos","horas de juego"]}]*5)
            b=io.BytesIO();Image.new("RGB",(500,500),"red").save(b,"PNG")
            data=b.getvalue();h=hashlib.sha256(data).hexdigest()
            w.cache_dir().mkdir()
            (w.cache_dir()/(h+".png")).write_bytes(data)
            f={"sha256":h,"revision_manual_pf167":True}
            self.assertEqual(w.leer_congelada(w.TEMA,f),data)
            with patch.dict(os.environ,{"PF167_WRAPUP_MANUAL":"0"}):
                with self.assertRaises(ValueError):
                    w.leer_congelada(w.TEMA,f)

if __name__=="__main__":
    unittest.main()
