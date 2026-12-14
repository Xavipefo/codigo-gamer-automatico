"""PF-179: validar el plan semanal, los bancos y la separación de fases."""
import json,unittest
from pathlib import Path
from preparar_contenido import validar_tema
from preparar_navidad_pf179 import config,ids
from revision_privada_pf147 import es_piloto
from collections import Counter

def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))

class NavidadPF179(unittest.TestCase):
    def test_plan_y_catalogo(self):
        plan=leer("colas/plan_semana_21_27_diciembre_2026.json")
        slots=plan["slots"]
        self.assertEqual(len(slots),26)
        self.assertFalse(plan["publicacion_automatica"])
        self.assertEqual(len({s["tema_id"] for s in slots}),26)
        self.assertEqual(Counter(s["formato"] for s in slots),{"short":23,"largo":3})
        cat={t["id"]:t for t in leer("temas_verificados.json")}
        for s in slots:
            t=validar_tema(cat[s["tema_id"]])
            self.assertIn(s["formato"],t["formatos"])
            self.assertFalse(s["publicacion_automatica"])
            if s["tema_id"] in ids():
                self.assertTrue(es_piloto(s["tema_id"]))
                self.assertEqual(config()[s["tema_id"]]["formato"],s["formato"])
        for i in range(7):
            dia="2026-12-"+str(21+i)
            ds=[s for s in slots if s["fecha_editorial"]==dia and s["formato"]=="short"]
            self.assertEqual(ds[0]["hora"],"16:15")
            self.assertEqual(ds[0]["tema_id"],f"historia-gtavi-{28+i:03d}")
            self.assertEqual(len(ds),4 if i in (4,5) else 3)
            self.assertEqual(ds[-1]["hora"],"00:00")
            self.assertEqual(ds[-1]["fecha"],"2026-12-"+str(22+i))
        largos=[s for s in slots if s["formato"]=="largo"]
        self.assertEqual([(s["fecha"],s["hora"]) for s in largos],[(f"2026-12-{i}","22:00") for i in (21,25,27)])
        self.assertEqual(cat[largos[-1]["tema_id"]]["capitulos_recopilados"],[f"historia-gtavi-{i:03d}" for i in range(28,35)])
        self.assertGreaterEqual(len(" ".join(cat[largos[-1]["tema_id"]]["escenas_largas"]).split()),650)
    def test_bancos(self):
        c=config()
        self.assertEqual(len(c),13)
        self.assertTrue(all(x["minimo"]>=6 and x["grupos"] for x in c.values()))
