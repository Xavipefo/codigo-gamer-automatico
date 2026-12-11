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
        from visuales_autorizados import catalogo, descargar_imagenes
        from visuales_navidad_pf119 import crear
        from tempfile import TemporaryDirectory
        from PIL import Image
        import hashlib
        declaradas=catalogo(tema)
        with TemporaryDirectory() as d:
            recursos=descargar_imagenes(tema,d) if declaradas else crear(tema,d,formato,max(4,len(plan.get("escenas",[]))))
            hashes=set()
            for ruta,_ in recursos:
                with Image.open(ruta) as im:
                    if min(im.size)<400:raise ValueError("PF-122: recurso pequeño")
                    hashes.add(hashlib.sha256(im.convert("RGB").tobytes()).hexdigest())
            if len(hashes)<3:
                raise RuntimeError("PF-122: menos de tres imágenes o ilustraciones específicas distintas")
        return {"tema":tema,"estado":"editorial_no_rockstar","imagenes_declaradas":len(declaradas),"ilustraciones_especificas":not bool(declaradas),
                "imagenes_validadas":len(hashes),"nota":"Gráficos originales no son gameplay; material externo exige derechos confirmados y revisión."}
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
