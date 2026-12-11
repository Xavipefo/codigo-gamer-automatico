import unittest
from banco_autorizado_pf125 import seleccionar

class PF125(unittest.TestCase):
    def config(self):
        f={"derechos_confirmados":True,"origen":"licenciado","uso_comercial":True,
           "juego":"ejemplo","temas_autorizados":["tema-a"],"evidencia_permiso":"https://example.invalid/permiso",
           "url":"https://example.invalid/foto.jpg","credito":"Ejemplo","fuente_publica":"https://example.invalid/origen"}
        return {"__bancos__":{"uno":{"juego":"ejemplo","recursos":{"f1":f}}},
                "__asignaciones__":{"tema-a":{"banco":"uno","recursos":["f1"]}}}
    def test_asignacion_explicita(self):
        d=self.config()
        self.assertEqual(len(seleccionar(d,"tema-a")),1)
        self.assertEqual(seleccionar(d,"tema-b"),[])
    def test_no_derechos_no_mezclar_juegos(self):
        for campo,valor in [("uso_comercial",False),("juego","otro"),("temas_autorizados",[]),("evidencia_permiso",""),("vigente_hasta","2000-01-01")]:
            d=self.config()
            d["__bancos__"]["uno"]["recursos"]["f1"][campo]=valor
            with self.subTest(campo=campo),self.assertRaises(ValueError):
                seleccionar(d,"tema-a")
    def test_historia_sin_cambios_y_formato_anterior(self):
        d=self.config();d["tema-b"]=[{"legacy":True}]
        self.assertEqual(seleccionar(d,"tema-b"),[{"legacy":True}])
        d["historia-gtavi-028"]=[{"legacy":True}]
        self.assertEqual(seleccionar(d,"historia-gtavi-028"),[{"legacy":True}])
