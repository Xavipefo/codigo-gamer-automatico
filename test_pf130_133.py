import json,shutil,subprocess,tempfile,unittest,wave
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw
from auditoria_semantica_pf131 import comprobar_respuesta,auditar
from montaje_multijuego_pf130 import repartir,preparar,renderizar,orden
from auditoria_pf126 import comprobar_mp4
from clips_multijuego_pf132 import elegir

def respuesta(filas):
    return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps({"resultados":filas})}]}}]}

def fila(id,ok=True):
    return {"id":id,"identidad_correcta":ok,"contenido_pertinente":ok,"sin_otra_franquicia":ok,"certeza":"alta"}

class PF130131132133(unittest.TestCase):
    def test_reparto_sin_perder_frames(self):
        for f,maximo in (("short",80),("largo",120)):
            for n in (1,79,80,81,120,121,601):
                a=repartir(n,f)
                self.assertEqual(sum(a),n)
                self.assertLessEqual(max(a),maximo)
                self.assertGreater(min(a),0)
    def test_rechazar_incertidumbre_omision_y_duplicado(self):
        self.assertEqual(comprobar_respuesta(respuesta([fila("a")]),["a"]),[{"id":"a","estado":"apto_modelo"}])
        for filas in ([fila("a",False)],[{**fila("a"),"certeza":"baja"}],[],[fila("a"),fila("a")],[fila("b")]):
            with self.assertRaises(RuntimeError):
                comprobar_respuesta(respuesta(filas),["a"])
    def test_no_enviar_sin_credencial(self):
        with patch.dict("os.environ",{"GEMINI_API_KEY":""}):
            with self.assertRaisesRegex(RuntimeError,"GEMINI_API_KEY"):
                auditar([{"id":"a"}])
    def test_clip_no_relacionado_o_repetido(self):
        clips=[{"segundos":8,"etiquetas":["calcita"]}]
        tema="pf-nav26-minecraft-hielo"
        self.assertEqual(elegir(clips,"ladrillos de calcita",[],3,tema),0)
        self.assertIsNone(elegir(clips,"ladrillos de nieve",[],3,tema))
        self.assertIsNone(elegir(clips,"calcita",[0],3,tema))
        self.assertIsNone(elegir(clips,"calcita",[],8,tema))
    def test_capturas_de_clip_compartido(self):
        from visuales_autorizados import catalogo
        clip={"url":"https://example.org/captura.mp4","derechos_confirmados":True,"origen":"propio","credito":"Autor","fuente_publica":"https://example.org/licencia","licencia_url":"https://example.org/licencia","juego":"minecraft","tipo_material":"captura_real","etiquetas":["minecraft"],"temas":["pf-nav26-minecraft-hielo"],"capturas":[{"segundo":1,"etiquetas":["calcita"]},{"segundo":3,"etiquetas":["nieve"]},{"segundo":6,"etiquetas":["hielo compacto"]}]}
        with patch.dict("os.environ",{"PF127_BANCO_REAL":"1","PF_IMAGENES_JSON":"","PF_CLIPS_JSON":json.dumps({"_banco":[clip]})}),patch("video_material.url_segura"):
            f=catalogo("pf-nav26-minecraft-hielo-pf126-corregido")
            self.assertEqual([x["segundo"] for x in f],[1,3,6])
            self.assertTrue(all(x["derivado_clip"] for x in f))
            self.assertEqual(catalogo("pf-nav26-fortnite-crew"),[])
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg no instalado")
    def test_render_real_con_foto_y_clip_sintetico(self):
        # Fixture técnica, no gameplay ni material de producción.
        from clips_multijuego_pf132 import extraer
        from video_material import overlay_clips
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            foto=base/"foto.png"
            Image.new("RGB",(720,1280),(15,160,40)).save(foto)
            fuente=base/"clip.mp4"
            subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","color=c=red:s=720x1280:r=20","-f","lavfi","-i","sine=frequency=900:sample_rate=48000","-t","2","-c:v","libx264","-c:a","aac",str(fuente)],check=True,timeout=60)
            capa=base/"capa.png"
            overlay_clips({"texto":"Prueba técnica"},"prueba","short",capa,"Fixture")
            ref=base/"ref.png"
            extraer(fuente,.25,ref,"short")
            with Image.open(ref) as a, Image.open(capa) as b:
                Image.alpha_composite(a.convert("RGBA"),b.convert("RGBA")).convert("RGB").save(base/"compuesta.png")
            audio=base/"voz.wav"
            with wave.open(str(audio),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(b"\x00\x00"*48000)
            tomas=[{"pantalla":foto,"medio":"foto","frames":10,"segundo":.25},{"pantalla":base/"compuesta.png","medio":"clip","ruta":fuente,"capa":capa,"frames":10,"segundo":.75}]
            salida=base/"final.mp4"
            cmd=orden(tomas,audio,salida,"short")
            self.assertIn("3:a:0",cmd)
            renderizar(tomas,audio,salida,"short",20,lambda args:subprocess.run(args,check=True,timeout=90))
            self.assertEqual(len(comprobar_mp4(salida,tomas)),2)
