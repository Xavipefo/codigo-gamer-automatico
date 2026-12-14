"""PF-174: ampliar el banco de Mass Effect con imágenes de fuentes primarias.
Sólo borradores privados; no confiere derechos ni valida el contenido semántico.
"""
import json,re,urllib.parse
from adquirir_referencias_pf139 import obtener,Parser
APP="1328670"
STORE="https://store.steampowered.com/app/"+APP+"/"
API="https://store.steampowered.com/api/appdetails?appids="+APP+"&filters=screenshots"
PAGES=(
 "https://blog.playstation.com/2021/04/06/mass-effect-legendary-edition-rebalancing-tuning--mechanical-improvements/",
 "https://blog.playstation.com/2021/04/13/mass-effect-legendary-edition-a-detailed-look-at-visual-enhancements-to-the-celebrated-trilogy/",
 "https://news.xbox.com/en-us/2021/05/14/mass-effect-legendary-edition-now-available/",
 "https://news.xbox.com/en-us/2021/05/13/mass-effect-legendary-edition-is-now-available-for-xbox-one-and-xbox-series-xs/",
)
STEAM={"shared.fastly.steamstatic.com","shared.akamai.steamstatic.com","shared.cloudflare.steamstatic.com","cdn.akamai.steamstatic.com","cdn.fastly.steamstatic.com","steamcdn-a.akamaihd.net"}
def ficha(url,source):
    return {"url":url,"source":source,"tags":["mass effect"],"type":"imagen promocional de Mass Effect Legendary Edition; no gameplay propio","credit":"EA/BioWare; material promocional, permisos pendientes","prioridad":1}
def ampliar(recursos):
    out=list(recursos)
    try:
        data=json.loads(obtener(API,4_000_000))
        for x in data[APP]["data"]["screenshots"]:
            u=x["path_full"];p=urllib.parse.urlsplit(u)
            if p.scheme=="https" and p.hostname in STEAM and "/"+APP+"/" in p.path and "/ss_" in p.path:
                out.append(ficha(u,STORE))
    except (OSError,ValueError,KeyError,TypeError) as e:
        print("PF174_STEAM",type(e).__name__)
    for page in PAGES:
        try:
            raw=obtener(page,8_000_000).decode("utf-8",errors="replace")
            parser=Parser();parser.feed(raw)
            for url,alt in parser.items:
                u=urllib.parse.urljoin(page,url);p=urllib.parse.urlsplit(u)
                if p.scheme!="https" or p.hostname not in {"blog.playstation.com","xboxwire.thesourcemediaassets.com"}:continue
                if not re.search(r"mass[ _%+-]*effect|\bmele\b|\bme[123][_-]",urllib.parse.unquote(p.path+" "+alt),re.I):continue
                if re.search(r"logo|avatar|author|icon|rating|banner|store-card",p.path,re.I):continue
                if not p.path.lower().endswith((".jpg",".jpeg",".png",".webp")):continue
                out.append(ficha(u,page))
        except (OSError,ValueError,TypeError) as e:
            print("PF174_PAGINA",page,type(e).__name__)
    unique={}
    for x in out:
        p=urllib.parse.urlsplit(x["url"])
        key=(p.hostname,p.path)
        if key not in unique:unique[key]=x
    print("PF174_CANDIDATOS",len(unique),flush=True)
    return list(unique.values())[:80]
