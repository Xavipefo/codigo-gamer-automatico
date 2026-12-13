"""PF-120: misma cobertura y mismas escenas que el render, sin voz ni subida."""
import argparse
import json
import os
from pathlib import Path
from politica_visual_pf import modo_rockstar

def comprobar(plan, selector=None, adaptar=None, persistir=False):
    formato=plan["formato"]
    tema=plan["tema_id"]
    # No cambiar la serie histórica: conserva las comprobaciones del render.
    if tema.startswith("historia-gtavi-"):
        return {"tema":tema,"estado":"historia_sin_cambios"}
    if not modo_rockstar(tema,os.environ.get("PF_ROCKSTAR_MEDIA","1")):
        from visuales_autorizados import catalogo, descargar_imagenes
        from visuales_navidad_pf119 import crear
        from tempfile import TemporaryDirectory
        from banco_preflight_pf124 import preparar, raiz
        from motor_video import adaptar_escenas
        declaradas=catalogo(tema)
        if os.getenv("PF127_BANCO_REAL")=="1" and tema.startswith("pf-nav26-"):
            from banco_multimedia_pf127 import exigir_cobertura
            exigir_cobertura(tema,declaradas)
        from franquicias_pf126 import exige_capturas
        if persistir and exige_capturas(tema) and len(declaradas)<3:
            raise RuntimeError("PF-126: faltan tres capturas reales distintas y autorizadas del juego; no usar ilustraciones ni cargar TTS")
        escenas=adaptar_escenas(plan) if plan.get("escenas") else []
        if persistir:
            r=preparar(plan,escenas,raiz(),descargar_imagenes,crear,declaradas)
        else:
            with TemporaryDirectory() as d:
                r=preparar(plan,escenas,d,descargar_imagenes,crear,declaradas)
        from editorial_pf157 import activo as editorial_activo
        if persistir and os.getenv("PF131_AUDITORIA")=="1" and tema.startswith("pf-nav26-") and not editorial_activo(tema):
            from banco_preflight_pf124 import cargar
            from auditoria_semantica_pf131 import banco
            recursos,originales=cargar(plan,raiz())
            if originales:
                raise RuntimeError("PF-131: se necesitan recursos reales")
            banco(plan,recursos,declaradas)
        if persistir and os.getenv("PF127_BANCO_REAL")=="1" and tema.startswith("pf-nav26-"):
            from clips_multijuego_pf132 import preparar as preparar_clips
            preparar_clips(plan,raiz()/"clips",auditar=os.getenv("PF131_AUDITORIA")=="1")
        return {"tema":tema,"estado":"editorial_no_rockstar","imagenes_declaradas":len(declaradas),"ilustraciones_especificas":r["originales"],
                "imagenes_validadas":r["distintas"],"recursos_preservados":persistir,"nota":"Gráficos originales no son gameplay; revisión humana pendiente."}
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
    p.add_argument("--persistir",action="store_true")
    a=p.parse_args()
    informe=comprobar(json.loads(a.plan.read_text(encoding="utf-8")),persistir=a.persistir)
    print(json.dumps(informe,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
