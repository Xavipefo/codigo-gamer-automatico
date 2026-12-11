import tempfile,unittest
from pathlib import Path
from checkpoint_pf127 import firma,coincide,guardar
class PF127(unittest.TestCase):
    def test_no_reutiliza_audio_o_imagen_distintos(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);im=p/"im.png";audio=p/"a.wav";clip=p/"c.mp4"
            im.write_bytes(b"imagen");audio.write_bytes(b"audio");clip.write_bytes(b"video")
            def clave():return firma({"tema_id":"pf-demo"},{"texto":"Hola"},0,"short",30,90,im,audio)
            a=clave();guardar(clip,a)
            self.assertTrue(coincide(clip,a))
            audio.write_bytes(b"otro audio")
            self.assertFalse(coincide(clip,clave()))
            audio.write_bytes(b"audio");im.write_bytes(b"otra imagen")
            self.assertFalse(coincide(clip,clave()))
            clip.write_bytes(b"otro mp4")
            self.assertFalse(coincide(clip,a))
