"""PF-158: inventario Fortnite desde páginas públicas y CDN de origen.
No descarga vídeos de plataformas ni convierte referencias en licencias.
"""
import concurrent.futures,hashlib,html,io,ipaddress,json,re,socket,urllib.parse,urllib.request
from pathlib import Path
from PIL import Image
from adquirir_referencias_pf139 import Parser, obtener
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
CMS="https://fortnitecontent-website-prod07.ol.epicgames.com/content/api/pages/fortnite-game"
PAGES[CMS]=("fortnite-infinite","fortnite-guia","fortnite-crew")
for seccion,temas in (("battleroyalenews",("fortnite-infinite","fortnite-guia")),("playlistinformation",("fortnite-infinite","fortnite-guia")),("dynamicbackgrounds",("fortnite-infinite","fortnite-guia")),("crewscreendata",("fortnite-crew",))):
    PAGES[CMS+"/"+seccion]=temas
PAGES["https://fortnite-api.com/v2/news/br"]=("fortnite-infinite","fortnite-guia")
for page in [
"https://fortniteinsider.gg/infinite/",
"https://fortniteinfinite.wiki/wiki/infinite-royale-v44-weapons-loot",
"https://fortniteinfinite.app/es/fortnite-infinite-map-barrier-bay",
"https://www.psxnetwork.com/news/fortnite-infinite-season-1-is-live-on-ps5-new-map-infinite-runs-and-battle-pass/",
"https://www.madinfinite.com/news/fortnite-infinity-changes-the-victories-and-debuts-a-first-person-mode/",
"https://gamerstogether.cz/en/fortnite-infinite-barrier-bay-launch/",
"https://www.theverge.com/games/1050746/fortnite-infinite-battle-royale-first-person",
"https://www.gamesradar.com/games/fortnite/fortnite-infinite-makes-major-changes-with-first-person-battle-royale-mode-and-endless-run-system-that-rewards-consecutive-wins/",
]:
    PAGES[page]=("fortnite-infinite","fortnite-guia")
EDITORIALES={
"fortniteinsider.gg":{"fortniteinsider.gg"},
"fortniteking.com":{"fortniteking.com","www.fortniteking.com"},
"fninfinite.com":{"fninfinite.com"},
"fortniteinfinite.wiki":{"fortniteinfinite.wiki"},
"fortniteinfinite.app":{"fortniteinfinite.app"},
"80.lv":{"80.lv","cdn.80.lv","cdn.80level.com","cdn.80level.com"},
"www.psxnetwork.com":{"www.psxnetwork.com","psxnetwork.com"},
"www.madinfinite.com":{"www.madinfinite.com","madinfinite.com"},
"gamerstogether.cz":{"gamerstogether.cz"},
"www.theverge.com":{"cdn.vox-cdn.com","platform.theverge.com","www.theverge.com"},
"www.gamesradar.com":{"cdn.mos.cms.futurecdn.net","www.gamesradar.com"},
"hejirapp.com":{"hejirapp.com"},
}
EDITORIALES["www.fortniteking.com"]=EDITORIALES["fortniteking.com"]
def procedencia(url,pagina):
    h=urllib.parse.urlsplit(url).hostname
    f=urllib.parse.urlsplit(pagina).hostname
    if h in CDN:return "cdn_original_o_api"
    if h in EDITORIALES.get(f,set()):return "imagen_de_medio_derechos_pendientes"
    return None

ACTUAL=re.compile(r"\b(?:br44|fnbr[-_]?44|v44|44[-_]00|infinite(?:[ _-](?:royale|rarity|run|season|weapon|hours|level))?|barrier[ _-]bay|spritedeck|first[ _-]person|rifted relics|neko|n\.e\.k\.o|hoodieblast|crewbackground|crewbenefit|4400[ _-]crew)\b",re.I)
OBSOLETO=re.compile(r"community.creation|deathrun|prop.hunt|chapter.2|season[_ /-](?:[1-7]|[1-3][0-9])(?:[/_-]|$)|(?:^|[/_-])(?:0[1-9]|[12][0-9]|3[0-9])br[-_/]|(?:^|[/_-])br(?:0[1-9]|[12][0-9]|3[0-9])[-_/]|tracy|cranelaugh|chalked",re.I)

def recorrer_preciso(obj,contexto=""):
    if isinstance(obj,dict):
        local=" ".join(str(obj.get(k,""))[:260] for k in ("title","name","heading","body","description","display_name","playlist_name","_title","_type"))
        local=(local+" "+contexto)[:550]
        for k,v in obj.items():
            yield from recorrer_preciso(v,(k+" "+local)[:600])
    elif isinstance(obj,list):
        for v in obj:yield from recorrer_preciso(v,contexto)
    elif isinstance(obj,str) and obj.startswith("https://") and re.search(r"\.(png|jpe?g|webp)(?:[?#]|$)",obj,re.I):
        yield obj,contexto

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
    try:
        datos=json.loads(raw)
        items=list(recorrer_preciso(datos))
        es_json=True
    except (ValueError,TypeError):es_json=False
    for m in ([] if es_json else re.finditer(r'(?:(?:https:)?//)[^\s"<>\\]+?\.(?:png|jpe?g|webp)(?:\?[^\s"<>\\]*)?',raw,re.I)):
        items.append((m.group(0),re.sub(r"\s+"," ",raw[max(0,m.start()-120):m.end()+120])[:350]))
    exacta="/news/fortnite-infinite-" in pagina or "/news/big-changes-to-fortnite-crew" in pagina
    out={}
    for url,alt in items:
        url=urllib.parse.urljoin(pagina,html.unescape(url).strip().rstrip(");,"))
        u=urllib.parse.urlsplit(url)
        if u.scheme!="https" or not procedencia(url,pagina) or not u.path.lower().endswith((".png",".jpg",".jpeg",".webp")):continue
        if NO.search(u.path+" "+alt):continue
        if OBSOLETO.search(u.path+" "+alt):continue
        es_medio=procedencia(url,pagina)=="imagen_de_medio_derechos_pendientes"
        es_cms=pagina.startswith(CMS)
        if es_cms and not ACTUAL.search(u.path+" "+alt):continue
        if not exacta and not es_medio and not KEYS.search(u.path+" "+alt) and not pagina.endswith("/v1/map"):continue
        if es_medio and re.search(r"banner|widget|advert|author|profile|newsletter|related",u.path,re.I):continue
        k=(u.hostname,u.path)
        if k not in out or (ACTUAL.search(alt) and not ACTUAL.search(out[k][1])):
            out[k]=(url,alt[:180])
    return sorted(out.values(),key=lambda z:(not bool(ACTUAL.search(z[0]+" "+z[1])),not bool(KEYS.search(z[0]+" "+z[1]))))[:75]

def descubrir(pagina):
    try:
        validar_pagina(pagina)
        raw=descargar(pagina,12_000_000).decode("utf-8",errors="replace")
        rows=extraer(raw,pagina)
        print("PF158_PAGINA",pagina,len(rows),flush=True)
        salida=[]
        for u,e in rows:
            temas=PAGES[pagina]
            if pagina==CMS:
                txt=u+" "+e
                temas=("fortnite-crew",) if re.search(r"crew|hoodieblast|n.e.k.o",txt,re.I) else ("fortnite-infinite","fortnite-guia")
            salida.append((u,pagina,e,temas))
        return salida
    except (OSError,ValueError) as e:
        print("PF158_PAGINA",pagina,type(e).__name__,flush=True)
        return []

def verificar(item):
    u,p,e,temas=item
    try:
        _validar_url_descarga(u)
        data=obtener(u,8*1024*1024)
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            w,h=im.size
            if min(w,h)<400 or w*h>18000000:return []
        sha=hashlib.sha256(data).hexdigest()
        return [{"tema":"pf-nav26-"+t,"url":u,"fuente":p,"etiqueta_fuente":e,"tipo_declarado":procedencia(u,p)+"; pendiente de auditoría de contenido","estado":"archivo_verificado_pendiente_permiso_y_revision","sha256":sha,"ancho":w,"alto":h,"bytes":len(data),"politica_titular":"https://legal.epicgames.com/epicgames/fan-art-policy"} for t in temas]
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
    # Retirar únicamente candidatos del lote PF-158 identificados como antiguos.
    conservados=[x for x in old["recursos"] if not (x.get("politica_titular") and x["tema"]=="pf-nav26-fortnite-crew" and x["fuente"]==CMS and (not ACTUAL.search(x["url"]+" "+x["etiqueta_fuente"]) or OBSOLETO.search(x["url"]+" "+x["etiqueta_fuente"])))]
    registros={(x["tema"],x["sha256"]):x for x in conservados}
    for x in nuevas:
        k=(x["tema"],x["sha256"])
        if k not in registros:
            print("PF158_ARCHIVO "+json.dumps(x,ensure_ascii=False),flush=True)
            registros[k]=x
    numero_nuevos=len(registros)-len(conservados)
    old["recursos"]=list(registros.values())
    old["nota"]="Referencias descargadas verificadas por SHA; la pertenencia exacta y los permisos requieren revisión separada."
    CAT.write_text(json.dumps(old,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for t in ("fortnite-infinite","fortnite-guia","fortnite-crew"):
        filas=[x for x in old["recursos"] if x["tema"]=="pf-nav26-"+t]
        print("PF158_TOTAL",t,len(filas),flush=True)
    print("PF158_NUEVOS",numero_nuevos,flush=True)

if __name__=="__main__":main()
