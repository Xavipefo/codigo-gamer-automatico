import unittest
from politica_titulares_pf138 import comprobar_produccion_ia

class PF138(unittest.TestCase):
    def test_ddlc_y_revision_bloqueados(self):
        for tema in ("pf-nav26-xbox-gamepass-dic","pf-nav26-xbox-gamepass-dic-pf126-corregido","doki-doki-literature-club","ddlc-noticia"):
            with self.assertRaisesRegex(RuntimeError,"DDLC"):
                comprobar_produccion_ia(tema)
    def test_minecraft_y_fortnite_no_bloqueados_por_ddlc(self):
        for tema in ("pf-nav26-minecraft-hielo","pf-nav26-fortnite-crew"):
            self.assertTrue(comprobar_produccion_ia(tema))
