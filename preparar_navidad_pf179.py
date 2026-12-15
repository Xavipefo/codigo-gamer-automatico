"""PF-179: reutilización del inventario de Navidad PF-178 en borradores privados.
Las descargas se revalidan y se congelan localmente; no se publican binarios.
"""
import hashlib,io,json,os,tempfile
from pathlib import Path
from PIL import Image,ImageOps,ImageChops,ImageStat
BASE=Path(__file__).resolve().parent
PREFIX="pf-nav26-pf179-"
LONG=PREFIX+"navidad-largo"
LONG_IDS=("pf175-minecraft-aldea","pf175-minecraft-decorar","pf175-animal-decoracion","pf175-animal-juguetes","pf175-gta-online-fiestas","pf175-reddead-navidad")

def planes():
    return {t["id"]:t for t in json.loads((BASE/"multimedia/plan_bancos_pf175_navidad.json").read_text(encoding="utf-8"))["temas"] if t.get("tipo")!="rockstar_historia"}

def planes_finano():
    p=BASE/"multimedia/plan_bancos_pf183_finano.json"
    return {t["id"]:t for t in json.loads(p.read_text(encoding="utf-8"))["temas"]}

def ids():
    return frozenset(PREFIX+x.removeprefix("pf175-") for x in planes())|{LONG}|frozenset(t["tema_id"] for t in planes_finano().values())

def config():
    if os.getenv("PF183_FINANO")=="1":
        return {t["tema_id"]:{"formato":t["formato"],"minimo":t["minimo"],"objetivo":t["objetivo"],"grupos":[[g] for g in t["groups"]],"recursos":[]} for t in planes_finano().values()}
    p=planes()
    c={PREFIX+x.removeprefix("pf175-"):{"formato":"short","minimo":t["minimo"],"objetivo":t["objetivo"],"grupos":[[g] for g in t["groups"]],"recursos":[]} for x,t in p.items()}
    c[LONG]={"formato":"largo","minimo":12,"objetivo":24,"grupos":[["construccion nieve"],["decoracion","toy day"],["gta online navidad"],["red dead navidad"]],"recursos":[]}
    return c

def congelar(data):
    raiz=os.getenv("PF179_INVENTARIO_DIR")
    if raiz:
        p=Path(raiz)/hashlib.sha256(data).hexdigest()
        if p.is_symlink():raise ValueError("PF179: ruta inválida")
        p.write_bytes(data)

def preparar(tema):
    from preparar_lote_pf169 import activo,cache_dir
    from revision_multimedia_pf154 import ruta
    from preparar_bancos_pf175 import preparar as inventariar
    from banco_multimedia_pf127 import cubre,exigir_cobertura
    from franquicias_pf126 import franquicia
    if not activo(tema) or tema not in ids() or os.getenv("PF179_NAVIDAD")!="1":
        raise RuntimeError("PF179: requiere revisión privada explícita")
    c=config()[tema]
    if os.getenv("PF183_FINANO")=="1":
        p=planes_finano()
        seleccion=(next(k for k,t in p.items() if t["tema_id"]==tema),)
    else:
        p=planes()
        seleccion=LONG_IDS if tema==LONG else ("pf175-"+tema.removeprefix(PREFIX),)
    prev=json.loads((BASE/"multimedia/banco_referencias_pf148.json").read_text(encoding="utf-8"))["recursos"]
    dir=cache_dir(tema);dir.mkdir(parents=True,exist_ok=True)
    fichas=[];vistas=[]
    with tempfile.TemporaryDirectory(prefix="pf179-inventario-") as tmp:
        anterior=os.environ.get("PF179_INVENTARIO_DIR")
        os.environ["PF179_INVENTARIO_DIR"]=tmp
        try:
            for ident in seleccion:
                intentos=min(3,max(1,int(p[ident].get("reintentos_adquisicion",1))))
                for intento in range(1,intentos+1):
                    r=inventariar(p[ident],prev)
                    print("PF180_ADQUISICION",ident,intento,r["cantidad"],"/",r["minimo"],flush=True)
                    if r["estado"]!="incompleto":break
                    if intento<intentos:
                        import time
                        time.sleep(5*intento)
                if r["estado"]=="incompleto":
                    raise RuntimeError("PF179: banco incompleto "+ident+" "+str(r["cantidad"])+"/"+str(r["minimo"])+" "+str(r["bloqueos"])+" fuentes "+str(r.get("errores_fuentes",[])))
                for f in r["referencias"]:
                    original=(Path(tmp)/f["sha256"]).read_bytes()
                    if hashlib.sha256(original).hexdigest()!=f["sha256"]:raise RuntimeError("PF179: referencia alterada")
                    with Image.open(io.BytesIO(original)) as im:
                        im=ImageOps.exif_transpose(im).convert("RGB")
                        if min(im.size)<400:continue
                        mini=im.resize((64,64))
                        if any(sum(ImageStat.Stat(ImageChops.difference(mini,v)).mean)/765<.025 for v in vistas):continue
                        im.thumbnail((1800,1200));buf=io.BytesIO();im.save(buf,"PNG",optimize=True);data=buf.getvalue()
                    if len(data)>8*1024*1024:continue
                    sha=hashlib.sha256(data).hexdigest()
                    destino=dir/(sha+".png")
                    if destino.is_symlink():raise ValueError("PF179: ruta inválida")
                    destino.write_bytes(data)
                    fichas.append({"url":f["url"],"sha256":sha,"sha256_fuente":f["sha256"],"fuente_publica":f["fuente"],"temas":[tema],"etiquetas":f["etiquetas"],"estado":"referencia_privada_pendiente_permiso","derechos_confirmados":False,"origen":"referencia_editorial","credito":"Referencia editorial; titular y permisos pendientes","licencia_url":"","juego":franquicia(tema),"tipo_material":f["tipo_material"],"revision_manual_pf169":True,"estado_visual":"pendiente_revision_humana"})
                    vistas.append(mini)
        finally:
            if anterior is None:os.environ.pop("PF179_INVENTARIO_DIR",None)
            else:os.environ["PF179_INVENTARIO_DIR"]=anterior
    elegidas=[]
    for g in c["grupos"]:
        xs=[f for f in fichas if cubre(f,g)]
        if len(xs)<2:raise RuntimeError("PF179: falta variedad en "+str(g))
        for f in xs[:3 if c["formato"]=="largo" else 2]:
            if f not in elegidas:elegidas.append(f)
    for f in fichas:
        if len(elegidas)>=c["objetivo"]:break
        if f not in elegidas:elegidas.append(f)
    exigir_cobertura(tema,elegidas)
    ruta(tema).write_text(json.dumps(elegidas,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PF179_LISTO",tema,len(elegidas),"referencias congeladas; permisos y revisión visual pendientes",flush=True)
    return {"tema":tema,"imagenes":len(elegidas),"minimo":c["minimo"],"grupos":c["grupos"]}
