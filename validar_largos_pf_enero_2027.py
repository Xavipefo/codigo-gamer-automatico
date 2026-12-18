"""Gate previo a dos documentales PF del 4 al 10 enero 2027."""
import argparse
import json
from pathlib import Path
from preparar_contenido import validar_tema
from visuales_enero_2027 import LARGOS
from visuales_autorizados import catalogo as fotos_externas
from video_material import catalogo_clips

BASE=Path(__file__).parent
IDs=("pf-enero27-largo-evolucion-graficos","pf-enero27-largo-evolucion-sonido")

def validar(ident):
    if ident not in IDs:
        raise RuntimeError("PF-LARGOS-ENERO: tema no autorizado o recopilacion GTA bloqueada")
    config=json.loads((BASE/"config.json").read_text(encoding="utf-8"))
    plan=json.loads((BASE/"colas/plan_largos_04_10_enero_2027.json").read_text(encoding="utf-8"))
    cat=json.loads((BASE/"temas_verificados.json").read_text(encoding="utf-8"))
    history=json.loads((BASE/"historial_publicados.json").read_text(encoding="utf-8"))
    if (config.get("youtube_privacidad")!="private" or config.get("subir_privado_por_defecto") is not True
        or config.get("publicacion_publica_automatica") is not False
        or config.get("frecuencia_programada")!="desactivada"
        or plan.get("subida")!="private"
        or plan.get("programacion_automatica") is not False
        or plan.get("publicidad") is not False or plan.get("afiliacion") is not False):
        raise RuntimeError("PF-LARGOS-ENERO: privacidad o monetizacion inseguras")
    slot=next((x for x in plan["slots"] if x.get("tema_id")==ident),None)
    tema=next((x for x in cat if x.get("id")==ident),None)
    if not slot or not tema or slot.get("estado")!="aprobado_diagramas_originales":
        raise RuntimeError("PF-LARGOS-ENERO: tema fuera de plan")
    validar_tema(tema)
    if (tema["titulo"]!=slot["titulo"] or tema["formatos"]!=["largo"]
        or tema.get("banco_original")!="visuales_enero_2027.py"
        or tema.get("derechos_multimedia_confirmados") is not True
        or len(tema.get("hechos",[]))<7 or ident not in LARGOS):
        raise RuntimeError("PF-LARGOS-ENERO: falta fuente, banco o revision editorial")
    if any(x.get("tema_id")==ident and x.get("formato")=="largo"
           and x.get("estado") in ("subido","publicado") for x in history):
        raise RuntimeError("PF-LARGOS-ENERO: subida privada ya registrada; no duplicar")
    if fotos_externas(ident) or catalogo_clips(ident):
        raise RuntimeError("PF-LARGOS-ENERO: solo se permiten diagramas propios, no clips ajenos")
    print("PF-LARGOS-ENERO: aprobado",ident,"formato largo privado",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tema",required=True)
    args=p.parse_args()
    validar(args.tema)
