"""PF-148: banco de archivos verificables por noticia, separado de licencias.
Solo URLs de fuentes públicas, sin copiar binarios al repo ni aprobar derechos.
"""
import json,re,html,io,hashlib,urllib.parse,concurrent.futures
from pathlib import Path
from PIL import Image
from adquirir_referencias_pf139 import obtener,Parser
from visuales_autorizados import _validar_url_descarga
from banco_multimedia_pf127 import normalizar_id
BASE=Path(__file__).resolve().parent
APPS=[
(2545710,"Tony Hawk's Pro Skater 3 + 4","psplus-mensuales"),
(454650,"Dragon Ball Xenoverse 2","psplus-mensuales"),
(1944430,"Amnesia: The Bunker","psplus-mensuales"),
(1328670,"Mass Effect Legendary Edition","psplus-catalogo"),
(2384580,"Dynasty Warriors: Origins","psplus-catalogo"),
(3725190,"There Are No Ghosts at the Grand","xbox-gamepass-dic"),
(3164500,"Schedule I","xbox-gamepass-dic"),
(2100280,"World of Tanks: HEAT","xbox-gamepass-dic"),
]
EPIC=[
("https://fortnitecontent-website-prod07.ol.epicgames.com/content/api/pages/fortnite-game","fortnite-crew"),
("https://fortnite-api.com/v2/news","fortnite-infinite"),
("https://fortnite-api.com/v1/map","fortnite-infinite"),
("https://fortnite-api.com/v2/cosmetics/br/character_hoodieblast_meow","fortnite-crew"),
]
PAGES={
"psplus-mensuales":["https://brand.tonyhawkthegame.com/content/atvi/tony-hawk/brand/web/en/home.html","https://en.bandainamcoent.eu/dragon-ball/dragon-ball-xenoverse-2/press","https://amnesiathebunker.com/","https://frictionalgames.com/press-kit/"],
"ps-wrapup":["https://www.playstation.com/en-us/wrap-up/"],
"psplus-catalogo":["https://www.playstation.com/en-us/games/astro-bot/","https://www.ea.com/es-es/games/mass-effect/media"],
"fortnite-infinite":["https://www.fortnite.com/news/fortnite-infinite-victory-is-only-the-beginning","https://fortniteinfinite.app/es/fortnite-infinite-map-barrier-bay","https://fortniteinsider.gg/infinite/","https://unplayed.gg/blog/fortnite-infinite-weapons","https://communities.epicgames.com/thread/v44-00-fortnite-infinite-update-notes/iN80/","https://fortnite.gg/news/5/secure-the-win-with-sprites","https://www.fortnite.com/%40epic/battle-royale"],
"fortnite-crew":["https://www.fortnite.com/news/big-changes-to-fortnite-crew-launching-december-5","https://fortniteinsider.gg/fortnite-crew/"],
"fortnite-guia":["https://www.fortnite.com/news/fortnite-infinite-victory-is-only-the-beginning","https://fortniteinfinite.app/es/fortnite-infinite-map-barrier-bay","https://fortniteinsider.gg/infinite/","https://unplayed.gg/blog/fortnite-infinite-weapons","https://communities.epicgames.com/thread/v44-00-fortnite-infinite-update-notes/iN80/","https://fortnite.gg/news/5/secure-the-win-with-sprites","https://www.fortnite.com/%40epic/battle-royale"],
"xbox-devkit":["https://learn.microsoft.com/en-us/windows/uwp/xbox-apps/devkit-activation","https://learn.microsoft.com/en-us/windows/uwp/xbox-apps/dev-home"],
}
HOSTS={"fortnite.gg","cdn.fortnite.gg","unplayed.gg","cdn.unplayed.gg","communities.epicgames.com","fortniteinsider.gg","www.ea.com","media.contentapi.ea.com","eaassets-a.akamaihd.net","static.bandainamcoent.eu","en.bandainamcoent.eu","brand.tonyhawkthegame.com","www.tonyhawkthegame.com","frictionalgames.com","amnesiathebunker.com","raw.githubusercontent.com","upload.wikimedia.org","learn.microsoft.com","blog.playstation.com","live.staticflickr.com","i0.wp.com","i1.wp.com","i2.wp.com","news.xbox.com","www.playstation.com","gmedia.playstation.com","image.api.playstation.com","cdn2.unrealengine.com","cdn1.epicgames.com","cdn2.epicgames.com","static-assets-prod.epicgames.com","cms-assets.unrealengine.com","images.contentstack.io","fortnite-api.com","media.fortnite-api.com","cdn.fortnite-api.com","fortniteinfinite.app","fortniteinsider.gg","www.minecraft.net","shared.fastly.steamstatic.com","shared.akamai.steamstatic.com","cdn.akamai.steamstatic.com","cdn.fastly.steamstatic.com","steamcdn-a.akamaihd.net","store.akamai.steamstatic.com","store.fastly.steamstatic.com"}
def row(tema,url,fuente,etiqueta,clase="referencia"):
    return {"tema":"pf-nav26-"+tema,"url":url,"fuente":fuente,"etiqueta_fuente":etiqueta[:180],"tipo_declarado":clase,"estado":"pendiente_permiso_y_revision"}
def safe_json(url):
    return json.loads(obtener(url,12_000_000))
def steam():
    rows=[]
    for app,nombre,tema in APPS:
        page=f"https://store.steampowered.com/app/{app}/"
        try:
            d=safe_json(f"https://store.steampowered.com/api/appdetails?appids={app}&l=english&cc=us")[str(app)]
            if not d.get("success"):raise ValueError("app no disponible")
            datos=d["data"]
            for x in datos.get("screenshots",[])[:5]:
                rows.append(row(tema,x["path_full"],page,nombre,"captura_de_ficha_editorial"))
            print("PF148_STEAM",nombre,len(datos.get("screenshots",[])),flush=True)
        except Exception as e:print("PF148_STEAM",nombre,type(e).__name__,flush=True)
    return rows
def recorrer(obj,contexto=""):
    if isinstance(obj,dict):
        # conservar nombre y título cercanos, sin utilizar textos como instrucciones
        contexto=(" ".join(str(obj[k])[:150] for k in ("title","name","heading","body","description") if isinstance(obj.get(k),str))+" "+contexto)[:500]
        for k,v in obj.items():
            yield from recorrer(v,(k+" "+contexto)[:500])
    elif isinstance(obj,list):
        for v in obj:yield from recorrer(v,contexto)
    elif isinstance(obj,str) and obj.startswith("https://") and re.search(r"\.(png|jpe?g|webp)(?:[?#]|$)",obj,re.I):
        yield obj,contexto
def epic():
    rows=[]
    for url,tema in EPIC:
        try:
            d=safe_json(url)
            if "prod07" in url:
                d={k:v for k,v in d.items() if re.search(r"crew|news|battle|motd",k,re.I)}
            n=0
            for u,ctx in recorrer(d):
                if "v1/map" not in url and "character_hoodie" not in url and not re.search(r"crew|infinite|barrier|royale|v.bucks|neko|n.e.k.o|spritedeck|loadout",ctx+" "+u,re.I):continue
                rows.append(row(tema,u,url,ctx or "Mapa de la temporada","recurso_de_interfaz_o_mapa"))
                n+=1
                if n>=24:break
            print("PF148_EPIC",url,n,flush=True)
        except Exception as e:print("PF148_EPIC",url,type(e).__name__,flush=True)
    return rows
def paginas():
    rows=[]
    temas=json.loads((BASE/"temas_verificados.json").read_text())
    for t in temas:
        ident=t["id"]
        if not ident.startswith("pf-nav26-") or normalizar_id(ident)!=ident or "minecraft" in ident:continue
        clave=ident.removeprefix("pf-nav26-")
        for page in list(dict.fromkeys([h["fuente"] for h in t.get("hechos",[])]+PAGES.get(clave,[]))):
            try:
                raw=obtener(page,10_000_000).decode("utf-8",errors="replace")
                p=Parser();p.feed(raw)
                raw=html.unescape(raw).replace("\\/","/")
                for u in re.findall(r'https://[^"\s<>\\]+?\.(?:png|jpe?g|webp)(?:\?[^"\s<>\\]*)?',raw,re.I):
                    p.items.append((u,""))
                n=0;seen=set()
                for u,alt in p.items:
                    u=urllib.parse.urljoin(page,u);q=urllib.parse.urlsplit(u)
                    if q.hostname not in HOSTS or not q.path.lower().endswith((".jpg",".jpeg",".png",".webp")):continue
                    if q.path in seen:continue
                    if re.search(r"logo|privacy|avatar|favicon|icon|navigation|social|footer|badge|spinner|placeholder|/themes/",q.path+" "+alt,re.I):continue
                    if "playstation.com" in q.hostname and not ("2026/" in q.path or "astro" in (q.path+" "+alt).lower() or q.hostname in ("gmedia.playstation.com","image.api.playstation.com")):continue
                    if "xbox.com" in q.hostname and not re.search(r"/uploads/|2026/",q.path):continue
                    if clave.startswith("fortnite") and not re.search(r"fortnite|infinite|crew|barrier|royale|v.bucks|neko|sprite",q.path+" "+alt,re.I):continue
                    seen.add(q.path)
                    # No duplicar tamaños del mismo fichero, mantener versión accesible.
                    rows.append(row(clave,u,page,alt or q.path.rsplit("/",1)[-1]))
                    n+=1
                    if n>=14:break
                print("PF148_PAGINA",clave,n,flush=True)
            except Exception as e:print("PF148_PAGINA",clave,type(e).__name__,flush=True)
    return rows
def verificar(x):
    try:
        _validar_url_descarga(x["url"])
        if urllib.parse.urlsplit(x["url"]).hostname not in HOSTS:return None
        data=obtener(x["url"],8*1024*1024)
        with Image.open(io.BytesIO(data)) as im:im.verify()
        with Image.open(io.BytesIO(data)) as im:
            if min(im.size)<400 or im.width*im.height>18000000:return None
            x.update({"ancho":im.width,"alto":im.height,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"estado":"archivo_verificado_pendiente_permiso_y_revision"})
        return x
    except Exception:return None
def main():
    rows=steam()+epic()+paginas()
    # Incorporar fichas licenciadas ya verificadas como referencias, sin modificar sus permisos.
    from banco_multimedia_pf127 import recursos
    for tema in ("xbox-devkit","psportal"):
        for f in recursos("pf-nav26-"+tema):
            rows.append(row(tema,f["url"],f["fuente_publica"]," ".join(f["etiquetas"]),"documentacion_o_foto_licenciada"))
    # Compartir solamente candidatos pertinentes entre artículos relacionados; su revisión sigue pendiente.
    for x in list(rows):
        if x["tema"]=="pf-nav26-fortnite-infinite":
            rows.append({**x,"tema":"pf-nav26-fortnite-guia"})
        if x["tema"] in ("pf-nav26-psplus-mensuales","pf-nav26-psplus-catalogo","pf-nav26-psportal"):
            rows.append({**x,"tema":"pf-nav26-suscripciones-guia"})
    # incorporar archivos de Minecraft ya localizados, incluidos los seis de pilotos
    for f in ("referencias_deep_freeze_pf139.json","referencias_pf140141.json"):
        for x in json.loads((BASE/"multimedia"/f).read_text())["recursos"]:
            if x.get("juego","minecraft")!="minecraft":continue
            for t in ("minecraft-hielo","minecraft-frostbite","minecraft-guia-deep-freeze"):
                rows.append(row(t,x["url"],x["fuente"]," ".join(x.get("sujetos_candidatos",[])) or x.get("descripcion","")))
    for x in json.loads((BASE/"multimedia/piloto_editorial_pf147.json").read_text())["recursos"]:
        for t in x["temas"]:
            rows.append(row(normalizar_id(t).removeprefix("pf-nav26-"),x["url"],x["fuente_publica"],", ".join(x["etiquetas"])))
    unicos={}
    for x in rows:unicos.setdefault((x["tema"],urllib.parse.urlsplit(x["url"]).hostname,urllib.parse.urlsplit(x["url"]).path),x)
    salida=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for x in pool.map(verificar,unicos.values()):
            if x:salida.append(x)
    huellas=set();final=[]
    for x in salida:
        key=(x["tema"],x["sha256"])
        if key in huellas:continue
        huellas.add(key);final.append(x)
        print("PF148_ARCHIVO "+json.dumps(x,ensure_ascii=False),flush=True)
    Path("salida").mkdir(exist_ok=True)
    Path("salida/banco_referencias_pf148.json").write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PF148_TOTAL",len(final), "asignaciones verificadas,",len({x["sha256"] for x in final}),"archivos distintos",flush=True)
if __name__=="__main__":main()
