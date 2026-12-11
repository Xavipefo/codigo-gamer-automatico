import tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
from PIL import Image
from franquicias_pf126 import franquicia
from playlists_pf126 import destinos, resolver, asignar
from portadas_gta_neon import elegir_foto
from preflight_visual_pf120 import comprobar
from auditoria_pf126 import diferencia
from experimentos_portadas import titulos_originales

class PF126(unittest.TestCase):
    def test_listas(self):
        self.assertEqual(destinos("historia-gtavi-025","short"),["gta_vi","historia"])
        self.assertEqual(destinos("pf-nav26-minecraft-hielo","short"),["minecraft","gaming"])
        self.assertEqual(destinos("pf-nav26-fortnite-guia","largo"),["fortnite","gaming","largos"])
        self.assertEqual(destinos("pf-nav26-epic-free-juego","short"),["epic","gaming"])
        self.assertEqual(franquicia("pf110-documental-lucia-caminos"),"gta_vi")
    def test_no_duplicar_listas(self):
        api=MagicMock()
        with patch("playlists_pf126.resolver",return_value={"minecraft":"PLx"}),patch("playlists_pf126.contiene",return_value=True):
            self.assertEqual(asignar(api,"pf-nav26-minecraft-hielo","short","abc"),["minecraft"])
            api.playlistItems().insert.assert_not_called()
        with patch("playlists_pf126.resolver",return_value={"minecraft":"PLx"}),patch("playlists_pf126.contiene",side_effect=[False,True]):
            self.assertEqual(asignar(api,"pf-nav26-minecraft-hielo","short","abc"),["minecraft"])
            api.playlistItems().insert.assert_called_once()
    def test_bloquear_foto_rockstar(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            (base/"catalogo.json").write_text('{"origen":"https://www.rockstargames.com/VI/media/screenshots","imagenes":[{"archivo":"jason.jpg","categoria":"duo"}]}')
            Image.new("RGB",(500,700),"red").save(base/"jason.jpg")
            self.assertIsNone(elegir_foto({"tema_id":"pf-nav26-minecraft-hielo"},base))
    def test_no_cargar_voz_sin_capturas(self):
        with patch("visuales_autorizados.catalogo",return_value=[]):
            with self.assertRaisesRegex(RuntimeError,"capturas reales"):
                comprobar({"tema_id":"pf-nav26-minecraft-hielo","formato":"short"},persistir=True)
    def test_titulos_ab_sin_gta(self):
        p={"tema_id":"pf-nav26-minecraft-guia-deep-freeze","titulo_propuesto":"Minecraft: nueva guía"}
        t={"texto_miniatura":"CUEVAS HELADAS","gancho":"Descubre las novedades de Minecraft"}
        self.assertTrue(all("GTA" not in x for x in titulos_originales(p,t)))
    def test_diferencia_visual(self):
        a=Image.new("RGB",(500,700),"white")
        self.assertLess(diferencia(a,a),.01)
        self.assertGreater(diferencia(a,Image.new("RGB",(500,700),"black")),.18)
