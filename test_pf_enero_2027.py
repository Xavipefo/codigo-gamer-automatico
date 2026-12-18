"""PF enero 2027: trazabilidad del calendario sin desbloquear producción sin derechos."""
import json
import unittest
from pathlib import Path

BASE=Path(__file__).resolve().parent

def leer(p):
    return json.loads((BASE/p).read_text(encoding="utf-8"))

class TestPFEnero2027(unittest.TestCase):
    def test_exactitud_23_shorts_y_no_largos(self):
        plan=leer("colas/plan_semana_04_10_enero_2027.json")
        manifiesto=leer("planes/manifest_short_2027_01_04_10.json")
        pf=[s["tema"] for s in manifiesto["slots"] if s["canal"]=="pixel_feroz"]
        slots=plan["slots"]
        self.assertEqual(len(slots),23)
        self.assertEqual([x["titulo"] for x in slots if x["linea_editorial"]=="general"],
                         [x for x in pf if not x.startswith("GTA VI Historia #")])
        self.assertEqual(len([s for s in slots if s["linea_editorial"]=="historia"]),7)
        self.assertEqual(set(x["titulo"] for x in slots),set(pf))
        self.assertTrue(all(x["formato"]=="short" and x["publicacion_automatica"] is False for x in slots))
        self.assertEqual(len({(x["fecha"],x["hora"]) for x in slots}),23)
        self.assertEqual(len({x["tema_id"] for x in slots}),23)
        confirmados={x["id"] for x in leer("temas_verificados.json")}
        reserva=leer("colas/temas_pendientes_enero_2027.json")
        self.assertIs(reserva["producir_automaticamente"],False)
        registro={x["id"]:x for x in reserva["registros"]}
        self.assertEqual(len(registro),23)
        self.assertTrue(all(x["tema_id"] in registro for x in slots))
        promocionados={x["id"] for x in reserva["registros"]
                     if x["estado"]=="promovido_catalogo"}
        self.assertEqual(promocionados,{
            "pf-enero27-general-03","pf-enero27-general-04","pf-enero27-general-05","pf-enero27-general-06",
            "pf-enero27-general-10","pf-enero27-general-11","pf-enero27-general-14","pf-enero27-general-15","pf-enero27-general-16"
        })
        self.assertEqual(promocionados & confirmados,promocionados)
        for x in slots:
            item=registro[x["tema_id"]]
            self.assertEqual(item["titulo"],x["titulo"])
            if x["tema_id"] in promocionados:
                self.assertEqual(item["estado"],"promovido_catalogo")
                self.assertTrue(item["derechos_multimedia_confirmados"])
                self.assertIn(x["tema_id"],confirmados)
            else:
                self.assertEqual(item["estado"],
                                 "pendiente_verificacion_gameplay" if x["linea_editorial"]=="historia"
                                 else "pendiente_banco_multimedia")
                self.assertIs(item["derechos_multimedia_confirmados"],False)
                self.assertNotIn(x["tema_id"],confirmados)
            self.assertIs(item["publicacion_automatica"],False)

    def test_sin_publicacion_y_con_bloqueo_medios(self):
        plan=leer("colas/plan_semana_04_10_enero_2027.json")
        banco=leer("multimedia/plan_bancos_pf_04_10_enero_2027.json")
        self.assertEqual(plan["privacidad"],"private")
        self.assertIs(plan["publicacion_automatica"],False)
        self.assertIs(plan["programacion_automatica"],False)
        self.assertIs(plan["publicidad"],False)
        self.assertIs(plan["afiliacion"],False)
        self.assertIs(plan["produccion_automatica"],False)
        self.assertIs(banco["producir_automaticamente"],False)
        self.assertEqual(len(banco["temas"]),16)
        ready=[x for x in banco["temas"] if x["derechos_confirmados"]]
        self.assertEqual({x["tema_id"] for x in ready},{
            "pf-enero27-general-03","pf-enero27-general-04","pf-enero27-general-05","pf-enero27-general-06",
            "pf-enero27-general-10","pf-enero27-general-11","pf-enero27-general-14","pf-enero27-general-15","pf-enero27-general-16"
        })
        self.assertTrue(all(x["tipo_material"]=="ilustraciones_originales_propias"
                            and x["reutilizacion_autorizada"] is True
                            and x["recursos_aprobados_ya_asignados"] for x in ready))
        self.assertTrue(all(x["recursos_aprobados_ya_asignados"]==[]
                            and x["reutilizacion_autorizada"] is False
                            for x in banco["temas"] if x not in ready))

    def test_gta42_48_reservados_sin_activar(self):
        pendiente=leer("colas/historia_pendiente_04_10_enero_2027.json")
        serie=leer("series/historia_gtavi_92_dias.json")["episodios"]
        cola_activa=leer("colas/historia_shorts.json")
        usados={x["tema_id"] for x in leer("historial_publicados.json")
                if x.get("formato")=="short" and x.get("estado") in ("subido","publicado")}
        self.assertEqual([x["id"] for x in pendiente["episodios"]],
                         ["historia-gtavi-%03d"%n for n in range(42,49)])
        self.assertIs(pendiente["activacion_automatica"],False)
        for e in pendiente["episodios"]:
            original=next(x for x in serie if x["id"]==e["id"])
            self.assertEqual(original["estado"],"pendiente_verificacion_gameplay")
            self.assertTrue(original["licencia_video_requerida"])
            self.assertNotIn(e["id"],cola_activa)
            self.assertNotIn(e["id"],usados)
            self.assertIs(e["puede_producirse"],False)

if __name__=="__main__":
    unittest.main()
