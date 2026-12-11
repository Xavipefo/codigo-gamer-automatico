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

def huella_declaracion(declaradas):
    # No conservar URLs, permisos privados ni credenciales en el manifiesto.
    return hashlib.sha256(json.dumps(declaradas,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def preparar(plan,escenas,destino,descargar,crear,declaradas):
    destino=Path(destino)
    destino.mkdir(parents=True,exist_ok=True)
    recursos=descargar(plan["tema_id"],destino) if declaradas else crear(plan["tema_id"],destino,plan["formato"],max(4,len(escenas)),escenas=escenas)
    registros=[]
    pixeles=set()
    nombres=set()
    for ruta,credito in recursos:
        ruta=Path(ruta)
        if ruta.parent.resolve()!=destino.resolve() or ruta.is_symlink() or ruta.name in nombres:raise RuntimeError("PF-124: ruta de recurso inválida o duplicada")
        nombres.add(ruta.name)
        with Image.open(ruta) as im:
            if min(im.size)<400:raise ValueError("PF-124: recurso pequeño")
            rgb=im.convert("RGB")
            h=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
        if declaradas and h in pixeles:
            # No contar ni montar la misma foto bajo nombres distintos.
            continue
        pixeles.add(h)
        registros.append({"archivo":ruta.name,"sha256":hashlib.sha256(ruta.read_bytes()).hexdigest(),"sha_pixels":h,"credito":credito})
    if len(pixeles)<3:raise RuntimeError("PF-124: menos de tres recursos distintos")
    data={"version":"PF-126","plan_sha":clave(plan),"tema":plan["tema_id"],"originales":not bool(declaradas),"declaracion_sha":huella_declaracion(declaradas),"registros":registros,"distintas":len(pixeles)}
    temporal=destino/"manifest.tmp"
    temporal.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
    os.replace(temporal,destino/"manifest.json")
    return data

def cargar(plan,destino):
    destino=Path(destino)
    data=json.loads((destino/"manifest.json").read_text(encoding="utf-8"))
    if data["plan_sha"]!=clave(plan) or data["tema"]!=plan["tema_id"]:raise RuntimeError("PF-124: guion distinto al validado")
    from visuales_autorizados import catalogo
    declaradas=catalogo(plan["tema_id"])
    if data.get("version")!="PF-126" or bool(declaradas)==data["originales"] or data.get("declaracion_sha")!=huella_declaracion(declaradas):
        raise RuntimeError("PF-126: ha cambiado la declaración de derechos; repetir preflight")
    recursos=[]
    pixeles=set()
    nombres=set()
    for f in data["registros"]:
        n=f["archivo"]
        if Path(n).name!=n or n in nombres:raise RuntimeError("PF-124: nombre no válido o repetido")
        nombres.add(n)
        p=destino/n
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=f["sha256"]:raise RuntimeError("PF-124: recurso modificado tras preflight")
        with Image.open(p) as im:
            if min(im.size)<400:raise RuntimeError("PF-126: recurso pequeño")
            rgb=im.convert("RGB")
            h=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
        if h!=f.get("sha_pixels"):raise RuntimeError("PF-126: píxeles diferentes al manifiesto")
        pixeles.add(h)
        recursos.append((p,f["credito"]))
    if len(pixeles)<3 or data["distintas"]!=len(pixeles):raise RuntimeError("PF-124: banco insuficiente o recuento incoherente")
    return recursos,data["originales"]
