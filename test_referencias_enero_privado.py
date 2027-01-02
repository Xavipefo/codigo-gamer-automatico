"""El modo documental no transforma una referencia en una licencia."""
import os,tempfile,unittest
from unittest.mock import patch
from referencias_enero_privado import permitido,activo,fuente_permitida
class TestReferenciasEneroPrivado(unittest.TestCase):
    def test_fuera_de_scope(self):
        with patch.dict(os.environ,{"PF_ENERO_REVISION_DOCUMENTAL":"0"}):
            self.assertFalse(permitido("pf-enero27-general-01"))
            self.assertFalse(activo("pf-enero27-general-01"))
        with patch.dict(os.environ,{"PF_ENERO_REVISION_DOCUMENTAL":"1"}):
            self.assertFalse(permitido("historia-gtavi-042"))
    def test_steam_no_confunde_app(self):
        x={"fuente":"https://store.steampowered.com/app/4439240/","url":"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/4439240/abc.jpg"}
        self.assertTrue(fuente_permitida("pf-enero27-general-01",x))
        self.assertFalse(fuente_permitida("pf-enero27-general-02",x))
    def test_no_extraer_plataformas(self):
        x={"fuente":"https://www.tombraider.com/products/games/tomb-raider-legacy-of-atlantis","url":"https://www.youtube.com/archivo.jpg"}
        self.assertFalse(fuente_permitida("pf-enero27-general-02",x))

    def test_contexto_conserva_procedencia_y_rechazo(self):
        from referencias_enero_privado import contexto_visual
        s=contexto_visual("pf-enero27-general-01","https://forza.net/news/forza-horizon-6-racers-paradise","captura","Okinawa")
        self.assertIn("Okinawa",s)
        self.assertIn("https://forza.net/",s)
        self.assertIn("rechaza",s)
        self.assertIn("única evidencia visual",s)
