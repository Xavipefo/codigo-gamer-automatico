"""Pruebas de recuperación local de referencias en revisión privada."""
import hashlib,io,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import recuperar_fortnite_pf165 as rec

class RecuperacionPF166(unittest.TestCase):
    def test_ocho_archivos_actualizados_se_conservan_y_verifican(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"RUNNER_TEMP":d,"PF165_REVISION_MANUAL":"1","PF147_REVISION_PRIVADA":"1"}):
            filas=[]; archivos={}
            for i,(h,color) in enumerate(zip(sorted(rec.ESPERADAS),[(0,0,0),(255,255,255),(255,0,0),(0,255,0),(0,0,255),(255,255,0),(255,0,255),(0,255,255)])):
                url=f"https://static.beebom.com/prueba-{i}.png"
                b=io.BytesIO()
                Image.new("RGB",(500,500),color).save(b,"PNG")
                archivos[url]=b.getvalue()
                filas.append({"url":url,"sha256":h+"0"*52,"fuente_publica":"https://beebom.com/prueba/","temas":[rec.VARIEDAD],"derechos_confirmados":False,"origen":"referencia_editorial","etiquetas":[["equipamiento","armas infinite","camaras infinite"][i%3]]})
            origen=Path(d)/"origen.json"
            origen.write_text(json.dumps(filas),encoding="utf-8")
            with patch.object(rec,"descargar",side_effect=lambda u:archivos[u]) as descarga:
                rec.recuperar(origen)
                self.assertEqual(descarga.call_count,8)
                nuevas=json.loads(rec.ruta(rec.VARIEDAD).read_text())
                self.assertEqual(len({f["sha256"] for f in nuevas}),8)
                for f in nuevas:
                    self.assertIn(f["sha256_pf164"][:12],rec.ESPERADAS)
                    self.assertEqual(rec.leer_congelada(rec.VARIEDAD,f),archivos[f["url"]])
                    self.assertFalse(f["derechos_confirmados"])
                self.assertEqual(descarga.call_count,8)
                fichero=rec.cache_dir()/(nuevas[0]["sha256"]+".bin")
                fichero.write_bytes(b"modificado")
                with self.assertRaises(ValueError):
                    rec.leer_congelada(rec.VARIEDAD,nuevas[0])
                with patch.dict(os.environ,{"PF165_REVISION_MANUAL":"0"}):
                    with self.assertRaises(ValueError):
                        rec.leer_congelada(rec.VARIEDAD,nuevas[1])

if __name__=="__main__":
    unittest.main()
