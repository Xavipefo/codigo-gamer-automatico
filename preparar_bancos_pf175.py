"""PF-175: adquirir y comprobar referencias por Short, sin producir ni publicar.
El informe conserva URLs, etiquetas y hashes, no concede licencias.
No se guardan binarios de terceros en el repositorio ni en artefactos públicos.
"""
import argparse, concurrent.futures, hashlib, html, io, ipaddress, json, os, re, socket
import urllib.parse, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

BASE=Path(__file__).resolve().parent
PLAN=BASE/"multimedia/plan_bancos_pf175_navidad.json"
HOSTS=("minecraft.net","nintendo.com","nintendo.net","nintendo-europe.com",
       "rockstargames.com","media-rockstargames-com.akamaized.net",
       "playstation.com","playstation.net","sonyentertainmentnetwork.com",
       "xbox.com","xboxwire.thesourcemediaassets.com","microsoft.com","microsoft.com.edgesuite.net",
       "fortnite.com","epicgames.com","unrealengine.com","contentstack.io",
       "epicgames.dev","steampowered.com","steamstatic.com","steamgames.com",
       "steamcdn-a.akamaihd.net","upload.wikimedia.org","akamaihd.net")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError("redirección no prevista")
def seguro(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (443,None):
        raise ValueError("URL inválida")
    if not any(p.hostname==h or p.hostname.endswith("."+h) for h in HOSTS):
        raise ValueError("host fuera del inventario")
    ips=socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)
    if not ips or any(not ipaddress.ip_address(a[4][0]).is_global for a in ips):
        raise ValueError("IP no pública")
    return p
def obtener(url,limite):
    seguro(url)
    req=urllib.request.Request(url,headers={"User-Agent":"PixelFerozEditorialInventory/1.0"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=18) as res:
        data=res.read(limite+1)
        if len(data)>limite:raise ValueError("tamaño")
        return data
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        alt=" ".join(a.get(k) or "" for k in ("alt","title","aria-label","data-alt"))
        for k in ("src","data-src","data-lazy-src","data-original","srcset","data-srcset"):
            if tag not in ("img","source"):continue
            val=a.get(k) or ""
            for u in val.split(",") if "srcset" in k else [val]:
                if u.strip():self.items.append((u.strip().split()[0],alt))
        if tag=="meta" and a.get("property") in ("og:image","og:image:url","og:image:secure_url"):
            self.items.append((a.get("content") or "","imagen principal; contexto editorial"))
def ficha(url,source,tag,desc,kind="referencia editorial"):
    return {"url":url,"fuente":source,"etiquetas":[tag],"descripcion_fuente":desc[:400],"tipo_material":kind,
            "derechos_confirmados":False,"estado_visual":"pendiente_revision_humana"}
def pagina(p):
    raw=obtener(p["url"],8_000_000).decode("utf-8",errors="replace")
    parser=Parser();parser.feed(raw)
    # Algunos portales incluyen URLs de imágenes en JSON de hidratación.
    clean=html.unescape(raw).replace(r"\/","/")
    extra=re.findall(r'https://[^"\s<>\\]+?\.(?:jpg|jpeg|png|webp)(?:\?[^"\s<>\\]*)?',clean,re.I)
    items=parser.items+[(u,"") for u in extra]
    out={}
    for u,alt in items:
        try:
            u=urllib.parse.urljoin(p["url"],u);q=seguro_sin_dns(u)
            subject=urllib.parse.unquote(q.path+" "+alt)
            if not re.search(p["match"],subject,re.I):continue
            if re.search(r"logo|favicon|avatar|author|tracking|sprite|rating|esrb|pegi|navigation|icon",q.path,re.I):continue
            if not (re.search(r"\.(jpg|jpeg|png|webp)$",q.path,re.I) or "image" in q.path.lower()):continue
            out.setdefault((q.hostname,q.path),ficha(u,p["url"],p["tag"],alt or q.path))
        except (ValueError,TypeError):continue
    return list(out.values())[:32]
def seguro_sin_dns(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (443,None):raise ValueError("URL")
    if not any(p.hostname==h or p.hostname.endswith("."+h) for h in HOSTS):raise ValueError("host")
    return p
def steam(s):
    app=s["app"]; url="https://store.steampowered.com/api/appdetails?appids="+app+"&filters=screenshots"
    j=json.loads(obtener(url,4_000_000))[app]["data"]["screenshots"]
    out=[]
    for f in j:
        u=f["path_full"];p=seguro_sin_dns(u)
        if "/"+app+"/" in p.path and "ss_" in p.path:
            out.append(ficha(u,"https://store.steampowered.com/app/"+app+"/",s["tag"],"captura de la ficha oficial del juego","captura promocional"))
    return out[:10]
def descargar(f):
    try:
        data=obtener(f["url"],8*1024*1024)
        with Image.open(io.BytesIO(data)) as im:
            if min(im.size)<400 or im.width*im.height>24_000_000:return None
            w,h=im.size;im.verify()
        with Image.open(io.BytesIO(data)) as im: mini=im.convert("RGB").resize((64,64))
        return {**f,"sha256":hashlib.sha256(data).hexdigest(),"ancho":w,"alto":h,"bytes":len(data)},mini
    except (OSError,ValueError,TypeError,KeyError) as e:
        print("PF175_DESCARGA",f["url"][:180],type(e).__name__,flush=True)
        return None
def historia(t,usadas):
    from rockstar_media import BASE as rb,cargar_banco
    data=cargar_banco()
    cats=set("port" if c=="port_gellhorn" else c for c in t["categorias"])
    fotos=[f for f in data["imagenes"] if f["categoria"] in cats]
    fotos.sort(key=lambda f:(f["archivo"] in usadas,hashlib.sha256((t["id"]+f["archivo"]).encode()).hexdigest()))
    out=[]
    for f in fotos:
        path=rb/f["archivo"]
        with Image.open(path) as im: w,h=im.size;im.verify()
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        if sha in {x["sha256"] for x in out}:continue
        out.append({"archivo_cache":f["archivo"],"fuente":data["origen"],"categoria":f["categoria"],"sha256":sha,
                    "ancho":w,"alto":h,"tipo_material":"captura oficial ilustrativa; no gameplay de misión",
                    "derechos_confirmados":False,"estado_visual":"pendiente_revision_humana"})
        usadas.add(f["archivo"])
        if len(out)>=t["objetivo"]:break
    return {"id":t["id"],"titulo":t["title"],"referencias":out,"cantidad":len(out),"minimo":t["minimo"],
            "estado":"banco_ilustrativo_preparado" if len(out)>=t["minimo"] else "incompleto",
            "bloqueos":["verificar hechos y cronología de la misión","permiso y revisión visual; gameplay específico no disponible"]}
def preparar(t,prev):
    candidatos=[];errors=[]
    for p in t["pages"]:
        try:candidatos.extend(pagina(p))
        except (OSError,ValueError,TypeError,KeyError) as e:errors.append({"fuente":p["url"],"error":type(e).__name__})
    for s in t.get("steam_apps",[]):
        try:candidatos.extend(steam(s))
        except (OSError,ValueError,TypeError,KeyError) as e:errors.append({"juego":s["tag"],"error":type(e).__name__})
    if t.get("reutilizar_minecraft"):
        for x in prev:
            if x["tema"].startswith("pf-nav26-minecraft") and re.search(r"nieve|calcita|hielo_compacto|construcci",x.get("etiqueta_fuente",""),re.I):
                candidatos.append(ficha(x["url"],x["fuente"],"construccion nieve",x["etiqueta_fuente"],"referencia oficial de bloques"))
    if t.get("reutilizar_hardware"):
        for x in prev:
            if x["tema"]=="pf-nav26-xbox-devkit" and re.search(r"hardware|consola",x.get("etiqueta_fuente",""),re.I):
                candidatos.append(ficha(x["url"],x["fuente"],"xbox",x["etiqueta_fuente"],"referencia de hardware; no interfaz de configuración"))
    unique={}
    for f in candidatos:
        p=urllib.parse.urlsplit(f["url"]); key=(p.hostname,p.path,tuple(f["etiquetas"]))
        unique.setdefault(key,f)
    out=[];minis=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for result in pool.map(descargar,list(unique.values())[:150]):
            if result is None:continue
            f,mini=result
            if any(f["sha256"]==x["sha256"] for x in out):continue
            if any(sum(ImageStat.Stat(ImageChops.difference(mini,v)).mean)/765<.025 for v in minis):continue
            out.append(f);minis.append(mini)
    # Selección equilibrada por juego o sujeto, no por orden de descarga.
    selected=[]
    for tag in t["groups"]:
        selected.extend([f for f in out if tag in f["etiquetas"]][:3])
    for f in out:
        if len(selected)>=t["objetivo"]:break
        if f not in selected:selected.append(f)
    coverage={tag:sum(tag in f["etiquetas"] for f in selected) for tag in t["groups"]}
    missing=[tag for tag,n in coverage.items() if n<2]
    complete=len(selected)>=t["minimo"] and not missing
    return {"id":t["id"],"titulo":t["title"],"cantidad":len(selected),"minimo":t["minimo"],"cobertura":coverage,
            "estado":"referencias_tecnicas_preparadas" if complete else "incompleto",
            "bloqueos":missing+t.get("planos_pendientes",[])+["validación semántica y permisos antes de publicar"],
            "errores_fuentes":errors,"referencias":selected}
def main():
    a=argparse.ArgumentParser();a.add_argument("--informe",type=Path,required=True);args=a.parse_args()
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    prev=json.loads((BASE/"multimedia/banco_referencias_pf148.json").read_text())["recursos"]
    assert len(plan["temas"])==17 and not plan["produccion_automatica"]
    results=[];usadas=set()
    for t in plan["temas"]:
        try:r=historia(t,usadas) if t.get("tipo")=="rockstar_historia" else preparar(t,prev)
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as e:
            r={"id":t["id"],"titulo":t["title"],"estado":"incompleto","cantidad":0,"minimo":t["minimo"],"bloqueos":[str(e)[:200]],"referencias":[]}
        results.append(r);print("PF175_RESULTADO",r["id"],r["estado"],r["cantidad"],flush=True)
        args.informe.parent.mkdir(parents=True,exist_ok=True)
        args.informe.write_text(json.dumps({"modo":"solo_inventario","resultados":results},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PF175_COMPLETADOS",sum(r["estado"]!="incompleto" for r in results),"/17; revisar informe antes de generar",flush=True)
if __name__=="__main__":main()
