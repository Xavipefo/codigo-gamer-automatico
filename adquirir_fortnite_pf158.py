"""PF-158: inventario Fortnite desde páginas públicas y CDN de origen.
No descarga vídeos de plataformas ni convierte referencias en licencias.
"""
import concurrent.futures,hashlib,html,io,ipaddress,json,re,socket,urllib.parse,urllib.request
from pathlib import Path
from PIL import Image
from adquirir_referencias_pf139 import Parser
from adquirir_bancos_pf148 import recorrer
from visuales_autorizados import _validar_url_descarga,SinRedirecciones

ROOT=Path(__file__).resolve().parent
CAT=ROOT/"multimedia/banco_referencias_pf148.json"
CDN={"cdn1.unrealengine.com","cdn2.unrealengine.com","cdn1.epicgames.com","cdn2.epicgames.com","static-assets-prod.epicgames.com","cms-assets.unrealengine.com","images.contentstack.io","portals.fortnite.com","fortnite-api.com","media.fortnite-api.com","cdn.fortnite-api.com"}
INFINITE=[
"https://www.fortnite.com/news/fortnite-infinite-victory-is-only-the-beginning?lang=en-US",
"https://www.fortnite.com/news/fortnite-infinite-victory-is-only-the-beginning?lang=es-ES",
"https://www.fortnite.com/news/fortnite-infinite-victory-is-only-the-beginning",
"https://www.fortnite.com/?category=Screenshots&lang=en-US",
"https://portals.fortnite.com/",
"https://store.epicgames.com/en-US/p/fortnite",
"https://communities.epicgames.com/thread/v44-00-fortnite-infinite-update-notes/iN80/",
"https://fortniteinsider.gg/map/",
"https://fninfinite.com/season-1",
"https://www.fortniteking.com/en/seasons/capitulo-8-temporada-1",
"https://80.lv/articles/fortnite-infinite-adds-barrier-bay-map-first-person-mode-more",
"https://hejirapp.com/es/noticias/fortnite-infinite-ya-disponible-mapa-barrier-bay-modo-primera-persona-pase-de-batalla",
"https://sequelarifn.com.br/fortnite/galeria/imagens?idioma=en",
"https://fortnite-api.com/v2/news",
"https://fortnite-api.com/v1/map",
]
CREW=[
"https://www.fortnite.com/news/big-changes-to-fortnite-crew-launching-december-5?lang=en-US",
"https://www.fortnite.com/news/big-changes-to-fortnite-crew-launching-december-5?lang=es-ES",
"https://www.fortnite.com/fortnite-crew-subscription?lang=en-US",
"https://store.epicgames.com/en-US/p/fortnite--crew",
"https://fortniteinsider.gg/fortnite-crew/",
"https://fortnite-api.com/v2/cosmetics/br/character_hoodieblast_meow",
"https://fortnitecontent-website-prod07.ol.epicgames.com/content/api/pages/fortnite-game",
]
PAGES={p:("fortnite-infinite","fortnite-guia") for p in INFINITE}
PAGES.update({p:("fortnite-crew",) for p in CREW})
HOSTS={urllib.parse.urlsplit(p).hostname for p in PAGES}
KEYS=re.compile(r"infinite|barrier|royale|victory|loadout|sprite|rifted|wally|first.person|rewards?|streak|crew|v.bucks|neko|n.e.k.o|progression|br44|fnb|pa[Vv]os",re.I)
NO=re.compile(r"favicon|avatar|placeholder|navigation|footer|spinner|logo|account.secure|chapter.2",re.I)

def validar_pagina(url):
    u=urllib.parse.urlsplit(url)
    if url not in PAGES or u.scheme!="https" or u.hostname not in HOSTS or u.port not in (443,None) or u.username or u.password:
        raise ValueError("PF-158 página no permitida")
    ips=socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)
    if not ips or any(not ipaddress.ip_address(a[4][0]).is_global for a in ips):
        raise ValueError("PF-158 IP no pública")

def descargar(url,maximo):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; PixelFerozEditorialInventory/1.0)","Accept":"*/*"})
    with urllib.request.build_opener(SinRedirecciones()).open(req,timeout=22) as r:
        data=r.read(maximo+1)
        if len(data)>maximo:raise ValueError("PF-158 tamaño máximo")
        return data

def extraer(raw,pagina):
    raw=html.unescape(raw).replace("\\/","/").replace("\\u002F","/").replace("\\u002f","/").replace("\\u0026","&").replace('\\"','"')
    parser=Parser();parser.feed(raw)
    items=list(parser.items)
    try:items+=list(recorrer(json.loads(raw)))
    except (ValueError,TypeError):pass
    for m in re.finditer(r'(?:(?:https:)?//)[^\s"<>\\]+?\.(?:png|jpe?g|webp)(?:\?[^\s"<>\\]*)?',raw,re.I):
        items.append((m.group(0),re.sub(r"\s+"," ",raw[max(0,m.start()-120):m.end()+120])[:350]))
    exacta="/news/fortnite-infinite-" in pagina or "/news/big-changes-to-fortnite-crew" in pagina
    out={}
    for url,alt in items:
        url=urllib.parse.urljoin(pagina,html.unescape(url).strip().rstrip(");,"))
        u=urllib.parse.urlsplit(url)
        if u.scheme!="https" or u.hostname not in CDN or not u.path.lower().endswith((".png",".jpg",".jpeg",".webp")):continue
        if NO.search(u.path+" "+alt):continue
        if not exacta and not KEYS.search(u.path+" "+alt) and not pagina.endswith("/v1/map"):continue
        k=(u.hostname,u.path)
        if k not in out or len(alt)>len(out[k][1]):
            out[k]=(url,alt[:180])
    return list(out.values())[:60]

def descubrir(pagina):
    try:
        validar_pagina(pagina)
        raw=descargar(pagina,12_000_000).decode("utf-8",errors="replace")
        rows=extraer(raw,pagina)
        print("PF158_PAGINA",pagina,len(rows),flush=True)
        return [(u,pagina,e,PAGES[pagina]) for u,e in rows]
    except (OSError,ValueError) as e:
        print("PF158_PAGINA",pagina,type(e).__name__,flush=True)
        return []

def verificar(item):
    u,p,e,temas=item
    try:
        _validar_url_descarga(u)
        data=descargar(u,8*1024*1024)
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            w,h=im.size
            if min(w,h)<400 or w*h>18000000:return []
        sha=hashlib.sha256(data).hexdigest()
        return [{"tema":"pf-nav26-"+t,"url":u,"fuente":p,"etiqueta_fuente":e,"tipo_declarado":"referencia de CDN, pendiente de auditoría de contenido","estado":"archivo_verificado_pendiente_permiso_y_revision","sha256":sha,"ancho":w,"alto":h,"bytes":len(data),"politica_titular":"https://legal.epicgames.com/epicgames/fan-art-policy"} for t in temas]
    except (OSError,ValueError):return []

def main():
    old=json.loads(CAT.read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        items=[x for group in pool.map(descubrir,PAGES) for x in group]
    # Evitar descargas repetidas por URL pero conservar la asignación por tema.
    unique={}
    for u,p,e,ts in items:
        k=(u,ts)
        if k not in unique:unique[k]=(u,p,e,ts)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        nuevas=[x for group in pool.map(verificar,list(unique.values())[:300]) for x in group]
    registros={(x["tema"],x["sha256"]):x for x in old["recursos"]}
    for x in nuevas:
        k=(x["tema"],x["sha256"])
        if k not in registros:
            print("PF158_ARCHIVO "+json.dumps(x,ensure_ascii=False),flush=True)
            registros[k]=x
    old["recursos"]=list(registros.values())
    old["nota"]="Referencias descargadas verificadas por SHA; la pertenencia exacta y los permisos requieren revisión separada."
    CAT.write_text(json.dumps(old,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for t in ("fortnite-infinite","fortnite-guia","fortnite-crew"):
        filas=[x for x in old["recursos"] if x["tema"]=="pf-nav26-"+t]
        print("PF158_TOTAL",t,len(filas),flush=True)
    print("PF158_NUEVOS",len(registros)-len({(x["tema"],x["sha256"]) for x in old["recursos"] if x not in nuevas}),flush=True)

if __name__=="__main__":main()
