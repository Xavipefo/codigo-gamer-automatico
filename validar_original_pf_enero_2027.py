"""PF enero: gate de seguridad para producir solo tres Shorts con banco propio."""
import argparse
import json
import os
from pathlib import Path

BASE=Path(__file__).resolve().parent
APROBADOS={"pf-enero27-general-03","pf-enero27-general-04","pf-enero27-general-05","pf-enero27-general-06","pf-enero27-general-10","pf-enero27-general-11","pf-enero27-general-14","pf-enero27-general-15","pf-enero27-general-16"}

def leer(p):
    return json.loads((BASE/p).read_text(encoding="utf-8"))

def validar(tema):
    if tema not in APROBADOS:
        raise ValueError("PF-ENERO: tema no autorizado o todavia pendiente")
    plan=leer("colas/plan_semana_04_10_enero_2027.json")
    config=leer("config.json")
    bancos=leer("multimedia/plan_bancos_pf_04_10_enero_2027.json")
    temas=leer("temas_verificados.json")
    historia=leer("historial_publicados.json")
    if (plan.get("privacidad")!="private" or plan.get("publicacion_automatica") is not False
        or plan.get("programacion_automatica") is not False
        or plan.get("publicidad") is not False or plan.get("afiliacion") is not False
        or plan.get("produccion_automatica") is not False):
        raise RuntimeError("PF-ENERO: condiciones del plan no permiten produccion privada")
    if (config.get("youtube_privacidad")!="private" or
        config.get("subir_privado_por_defecto") is not True or
        config.get("publicacion_publica_automatica") is not False or
        config.get("frecuencia_programada")!="desactivada"):
        raise RuntimeError("PF-ENERO: configuracion de canal insegura")
    item=next((x for x in temas if x.get("id")==tema),None)
    slot=next((x for x in plan["slots"] if x.get("tema_id")==tema),None)
    banco=next((x for x in bancos["temas"] if x.get("tema_id")==tema),None)
    if not item or not slot or not banco:
        raise RuntimeError("PF-ENERO: falta tema, slot o banco")
    if (item.get("estado")!="confirmado" or item.get("titulo")!=slot.get("titulo")
        or item.get("formatos")!=["short"] or slot.get("formato")!="short"
        or slot.get("linea_editorial")!="general" or
        item.get("publicacion_automatica") is not False
        or item.get("derechos_multimedia_confirmados") is not True
        or item.get("banco_original")!="visuales_enero_2027.py"):
        raise RuntimeError("PF-ENERO: catalogo editorial no coincide con los recursos")
    if (banco.get("derechos_confirmados") is not True or banco.get("reutilizacion_autorizada") is not True
        or banco.get("tipo_material")!="ilustraciones_originales_propias"
        or banco.get("recursos_aprobados_ya_asignados")!=["visuales_enero_2027.py:"+tema]):
        raise RuntimeError("PF-ENERO: banco multimedia no verificado")
    from preparar_contenido import validar_tema
    validar_tema(item)
    from visuales_enero_2027 import TEMAS
    if tema not in TEMAS or len(TEMAS[tema]["etiquetas"])<6:
        raise RuntimeError("PF-ENERO: plantilla original inexistente o incompleta")
    if any(x.get("tema_id")==tema and x.get("formato")=="short"
           and x.get("estado") in ("subido","publicado") for x in historia):
        raise RuntimeError("PF-ENERO: el Short ya consta subido; no producir duplicados")
    from visuales_autorizados import catalogo as imagenes
    from video_material import catalogo_clips
    if imagenes(tema) or catalogo_clips(tema):
        raise RuntimeError("PF-ENERO: recursos externos detectados; solo ilustraciones originales")
    descripcion=(BASE/"descripcion_general.txt").read_text(encoding="utf-8").lower()
    if any(t in descripcion for t in ("#ad", "patrocinado", "ref=", "utm_campaign=", "afiliado", "enlace de afiliacion")):
        raise RuntimeError("PF-ENERO: descripcion contiene comercializacion")
    print("PF-ENERO: tema exacto y hechos verificados, banco original, sin recursos externos; privado, sin duplicado ni afiliacion",tema,flush=True)
    return True

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tema",required=True)
    args=p.parse_args()
    validar(args.tema)
