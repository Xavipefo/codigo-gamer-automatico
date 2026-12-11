"""PF-120: misma cobertura y mismas escenas que el render, sin voz ni subida."""
import argparse
import json
import os
from pathlib import Path
from politica_visual_pf import modo_rockstar

def comprobar(plan, selector=None, adaptar=None):
    formato=plan["formato"]
    tema=plan["tema_id"]
    # No cambiar la serie histórica: conserva las comprobaciones del render.
    if tema.startswith("historia-gtavi-"):
        return {"tema":tema,"estado":"historia_sin_cambios"}
    if not modo_rockstar(tema,os.environ.get("PF_ROCKSTAR_MEDIA","1")):
        from visuales_autorizados import catalogo
        autorizadas=catalogo(tema)
        from visuales_navidad_pf119 import TEMAS
        tiene_ilustraciones=tema.startswith("pf-nav26-") and tema.removeprefix("pf-nav26-") in TEMAS
        return {"tema":tema,"estado":"editorial_no_rockstar","imagenes_declaradas":len(autorizadas),"ilustraciones_especificas":tiene_ilustraciones,
                "nota":"Los recursos externos se validan en el motor, no se presume permiso de gameplay."}
    if adaptar is None:
        from motor_video import adaptar_escenas as adaptar
    if selector is None:
        from rockstar_media import elegir_imagenes as selector
    from ritmo_shorts_rockstar import contextos_visuales
    escenas=adaptar(plan)
    if not escenas:
        raise ValueError("PF-120: no hay escenas para evaluar")
    contextos=contextos_visuales(escenas) if formato=="short" else [s for s in escenas for _ in range(12)]
    fotos=selector(plan,contextos)
    if len(fotos)<len(escenas):
        raise RuntimeError("PF-120: cobertura insuficiente para las escenas")
    return {"tema":tema,"estado":"cobertura_rockstar_validada","contextos":len(contextos),"fotos_distintas":len({str(f[0]) for f in fotos}),"revision_humana_pendiente":True}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--plan",required=True,type=Path)
    a=p.parse_args()
    informe=comprobar(json.loads(a.plan.read_text(encoding="utf-8")))
    print(json.dumps(informe,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
