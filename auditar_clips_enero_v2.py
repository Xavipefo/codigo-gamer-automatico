"""Auditar clips autorizados antes de narrar y conservar los bytes exactos."""
import json,os,subprocess,tempfile
from pathlib import Path
from video_material import descargar_clips,catalogo_clips
from analizar_seguridad_multimedia import analizar
from seguridad_regeneracion_enero import huella
from auditoria_semantica_pf131 import auditar
from banco_enero_v2 import temas
def preparar(tema):
    from nudenet import NudeDetector
    if tema not in temas():raise ValueError("Tema fuera del lote")
    raiz=Path(os.environ["RUNNER_TEMP"])/"pf_enero_clips"
    raiz.mkdir(exist_ok=True)
    clips=descargar_clips(tema,raiz)
    if not clips:raise RuntimeError("No hay clips autorizados descargados")
    detector=NudeDetector()
    items=[];registros=[]
    with tempfile.TemporaryDirectory() as d:
        for i,x in enumerate(clips):
            p=x["ruta"]
            r=analizar(p,detector)
            if r["hallazgos"] or r["fotogramas_analizados"]<=0:raise RuntimeError("Clip no supera control visual")
            for j,fraccion in enumerate((.1,.5,.9)):
                jpg=Path(d)/f"{i}-{j}.jpg"
                subprocess.run(["ffmpeg","-v","error","-y","-ss",str(x["segundos"]*fraccion),"-i",str(p),"-frames:v","1",str(jpg)],check=True,timeout=30)
                tipo=x.get("tipo_material","clip real del tema exacto")
                if tipo in ("grabacion_pagina_oficial_no_gameplay","montaje_capturas_publicadas_no_gameplay"):
                    from referencias_enero_privado import contexto_visual
                    contexto=contexto_visual(tema,temas()[tema]["documentacion"]["url"],tipo,"Captura documental o montaje explícito de imágenes publicadas del mismo tema, sin tráiler ni audio original")
                else:
                    contexto=temas()[tema]["sujeto"]
                items.append({"id":f"{i}-{j}","juego":temas()[tema]["sujeto"],"tipo":tipo,"contexto":contexto,"ruta":jpg})
            registros.append({**x,"ruta":p.name,"sha256":r["video_sha256"]})
        for item in items:
            auditar([item])
    import hashlib
    declaraciones=hashlib.sha256(json.dumps(catalogo_clips(tema),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    destino=raiz/"manifest.json"
    destino.write_text(json.dumps({"tema":tema,"declaraciones":declaraciones,"clips":registros},ensure_ascii=False))
    with open(os.environ["GITHUB_ENV"],"a") as out:out.write("PF_ENERO_CLIPS_VALIDADOS="+str(destino)+"\n")
    print("Clips autorizados validados:",len(registros),flush=True)
def cargar(tema,archivo):
    import hashlib
    p=Path(archivo);d=json.loads(p.read_text())
    actual=hashlib.sha256(json.dumps(catalogo_clips(tema),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    if d["tema"]!=tema or d["declaraciones"]!=actual:raise RuntimeError("Banco de clips distinto del validado")
    salida=[]
    for x in d["clips"]:
        n=x["ruta"]
        if Path(n).name!=n:raise RuntimeError("Ruta no válida")
        ruta=p.parent/n
        if ruta.is_symlink() or huella(ruta)!=x["sha256"]:raise RuntimeError("Clip modificado")
        salida.append({**x,"ruta":ruta})
    if not salida:raise RuntimeError("Banco vacío")
    return salida
if __name__=="__main__":
    import sys
    preparar(sys.argv[1])
