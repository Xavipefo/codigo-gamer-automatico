"""PF-132: clips preservados tras preflight, sin audio de origen ni URLs en informes."""
import hashlib,json,subprocess
from pathlib import Path
from banco_preflight_pf124 import clave,huella_declaraciones
from video_material import catalogo_clips,descargar_clips

def sha(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()

def extraer(ruta,segundo,destino,formato=None):
    cmd=["ffmpeg","-v","error","-nostdin","-y","-ss",f"{segundo:.4f}","-i",str(ruta),"-frames:v","1"]
    if formato:
        w,h=(720,1280) if formato=="short" else (1280,720)
        cmd+=["-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"]
    subprocess.run(cmd+[str(destino)],check=True,timeout=45)
    if not Path(destino).is_file():
        raise RuntimeError("PF-132: no se pudo extraer fotograma")

def preparar(plan,destino,auditar=False):
    base=Path(destino)
    base.mkdir(parents=True,exist_ok=True)
    fichas=catalogo_clips(plan["tema_id"])
    clips=descargar_clips(plan["tema_id"],base)
    if len(clips)!=len(fichas):
        raise RuntimeError("PF-132: banco de clips inconsistente")
    registros=[]
    items=[]
    for i,(r,f) in enumerate(zip(clips,fichas)):
        p=Path(r["ruta"])
        registros.append({"archivo":p.name,"sha256":sha(p),"segundos":r["segundos"]})
        if auditar:
            for j,fraccion in enumerate((.1,.5,.9)):
                captura=base/f"revision-{i}-{j}.png"
                extraer(p,r["segundos"]*fraccion,captura)
                items.append({"id":f"clip-{i}-{j}","juego":f["juego"],"tipo":f["tipo_material"],"contexto":", ".join(f["etiquetas"]),"ruta":captura})
    if items:
        from auditoria_semantica_pf131 import auditar as revisar
        revisar(items)
    (base/"clips_manifest.json").write_text(json.dumps({"plan_sha":clave(plan),"declaraciones_sha":huella_declaraciones(fichas),"registros":registros}),encoding="utf-8")
    return len(registros)

def cargar(plan,destino):
    base=Path(destino)
    data=json.loads((base/"clips_manifest.json").read_text())
    fichas=catalogo_clips(plan["tema_id"])
    if data["plan_sha"]!=clave(plan) or data["declaraciones_sha"]!=huella_declaraciones(fichas) or len(data["registros"])!=len(fichas):
        raise RuntimeError("PF-132: banco de clips distinto del preflight")
    resultado=[]
    for r,f in zip(data["registros"],fichas):
        if Path(r["archivo"]).name!=r["archivo"]:
            raise ValueError("PF-132: archivo no válido")
        p=base/r["archivo"]
        if p.is_symlink() or sha(p)!=r["sha256"]:
            raise RuntimeError("PF-132: clip modificado")
        resultado.append({"ruta":p,"segundos":r["segundos"],"credito":f["credito"],"etiquetas":f["etiquetas"],"tipo_material":f["tipo_material"]})
    return resultado

def elegir(clips,texto,usados,duracion,tema_id):
    from banco_multimedia_pf127 import tokens,grupos,cubre
    consulta=tokens(texto)
    exactos=[g for g in grupos(tema_id) if any(tokens(x)<=consulta for x in g)]
    # Si el fragmento no identifica un sujeto concreto, conservar foto.
    if not exactos:
        return None
    for i,c in enumerate(clips):
        if i not in usados and c["segundos"]>=duracion+.1 and any(cubre(c,g) for g in exactos):
            return i
    return None
