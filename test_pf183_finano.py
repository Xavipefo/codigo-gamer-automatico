import json,unittest,os
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from preparar_contenido import validar_tema
from preparar_navidad_pf179 import config,ids
from revision_privada_pf147 import es_piloto
def leer(path):return json.loads(Path(path).read_text(encoding="utf-8"))
class FinAnoPF183(unittest.TestCase):
    def test_plan(self):
        plan=leer("colas/plan_semana_28_03_2026.json")
        slots=plan["slots"]
        self.assertFalse(plan["publicacion_automatica"])
        self.assertEqual(len(slots),26)
        self.assertEqual(Counter(s["formato"] for s in slots),{"short":23,"largo":3})
        self.assertEqual(len({s["tema_id"] for s in slots}),26)
        self.assertEqual(sum(s["reutilizar"] for s in slots),1)
        cat={t["id"]:t for t in leer("temas_verificados.json")}
        with patch.dict(os.environ,{"PF183_FINANO":"1"}):
            c=config()
            self.assertEqual(len(c),17)
            for s in slots:
                t=validar_tema(cat[s["tema_id"]])
                self.assertIn(s["formato"],t["formatos"])
                self.assertEqual(s["fecha"],s["fecha_editorial"])
                if s["tema_id"].startswith("pf-nav26-pf183-"):
                    self.assertTrue(es_piloto(s["tema_id"]))
                    self.assertEqual(c[s["tema_id"]]["formato"],s["formato"])
                    # PF-186: excepción aprobada para este Short privado únicamente.
                    if s["tema_id"] == "pf-nav26-pf183-reddead2":
                        self.assertEqual(s["formato"], "short")
                        self.assertEqual(c[s["tema_id"]]["minimo"], 5)
                        self.assertGreaterEqual(c[s["tema_id"]]["objetivo"], 10)
                    else:
                        self.assertGreaterEqual(c[s["tema_id"]]["minimo"],6)
        for i,d in enumerate(["2026-12-28","2026-12-29","2026-12-30","2026-12-31","2027-01-01","2027-01-02","2027-01-03"]):
            ss=[s for s in slots if s["fecha"]==d and s["formato"]=="short"]
            self.assertEqual([s["hora"] for s in ss],["00:00","16:15","17:00","21:00"] if i in (4,5) else ["00:00","16:15","21:00"])
            self.assertEqual(ss[1]["tema_id"],f"historia-gtavi-{35+i:03d}")
        largos=[s for s in slots if s["formato"]=="largo"]
        self.assertEqual([(s["fecha"],s["hora"]) for s in largos],[(d,"22:00") for d in ("2026-12-28","2027-01-01","2027-01-03")])
        r=cat[largos[-1]["tema_id"]]
        self.assertEqual(r["capitulos_recopilados"],[f"historia-gtavi-{i:03d}" for i in range(35,42)])
        self.assertGreaterEqual(len(" ".join(r["escenas_largas"]).split()),650)
