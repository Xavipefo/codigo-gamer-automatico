"""PF-124: conservar los recursos comprobados para el mismo guion.
Solo almacenamiento temporal del runner. No exportar imágenes privadas ni
URL firmadas. La política Rockstar/historia no se modifica.
"""
import hashlib,json,os
from pathlib import Path
from PIL import Image

def raiz():
    return Path(os.environ["RUNNER_TEMP"])/"pf124_visual"

def clave(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def huella_declaraciones(fichas):
    # No publicar URLs secretas: solo una huella de las declaraciones.
    return hashlib.sha256(json.dumps(fichas,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def preparar(plan,escenas,destino,descargar,crear,declaradas):
    destino=Path(destino)
    destino.mkdir(parents=True,exist_ok=True)
    recursos=descargar(plan["tema_id"],destino) if declaradas else crear(plan["tema_id"],destino,plan["formato"],max(4,len(escenas)),escenas=escenas)
    registros=[]
    pixeles=set()
    for ruta,credito in recursos:
        ruta=Path(ruta)
        if ruta.parent.resolve()!=destino.resolve() or ruta.is_symlink():raise RuntimeError("PF-124: ruta de recurso inválida")
        with Image.open(ruta) as im:
            if min(im.size)<400:raise ValueError("PF-124: recurso pequeño")
            rgb=im.convert("RGB")
            h=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
        pixeles.add(h)
        registros.append({"archivo":ruta.name,"sha256":hashlib.sha256(ruta.read_bytes()).hexdigest(),"credito":credito})
    if len(pixeles)<3:raise RuntimeError("PF-124: menos de tres recursos distintos")
    if declaradas and len(registros)!=len(declaradas):
        raise RuntimeError("PF-127: recursos descargados no coinciden con declaraciones")
    data={"plan_sha":clave(plan),"tema":plan["tema_id"],"originales":not bool(declaradas),"registros":registros,"distintas":len(pixeles),"declaraciones_sha":huella_declaraciones(declaradas)}
    (destino/"manifest.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
    return data

def cargar(plan,destino):
    destino=Path(destino)
    data=json.loads((destino/"manifest.json").read_text(encoding="utf-8"))
    if data["plan_sha"]!=clave(plan) or data["tema"]!=plan["tema_id"]:raise RuntimeError("PF-124: guion distinto al validado")
    from visuales_autorizados import catalogo
    declaradas=catalogo(plan["tema_id"])
    if bool(declaradas)==data["originales"] or data.get("declaraciones_sha")!=huella_declaraciones(declaradas):raise RuntimeError("PF-124: ha cambiado la declaración de derechos")
    recursos=[]
    for f in data["registros"]:
        n=f["archivo"]
        if Path(n).name!=n:raise RuntimeError("PF-124: nombre no válido")
        p=destino/n
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=f["sha256"]:raise RuntimeError("PF-124: recurso modificado tras preflight")
        recursos.append((p,f["credito"]))
    if data["distintas"]<3:raise RuntimeError("PF-124: banco insuficiente")
    return recursos,data["originales"]
