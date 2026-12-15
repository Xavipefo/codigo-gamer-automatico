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
       "steamcdn-a.akamaihd.net","upload.wikimedia.org","akamaihd.net",
       "steampowered.com","gamerguides.com","images.nintendolife.com",
       "i.blogs.es","images.p-nintendo.com","images2.minutemediacdn.com",
       "nookipedia.com","dodo.ac","fortnite.gg","ireddead.com")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        seguro(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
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
            self.items.append((a.get("content") or "","og:image imagen principal; contexto editorial"))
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
            if not re.search(p["match"],subject,re.I) and not (p.get("meta_oficial_isla") and "og:image" in alt) and not (p.get("code") and q.hostname.endswith(".qstv.on.epicgames.com")):continue
            if re.search(r"logo|favicon|avatar|author|tracking|sprite|rating|esrb|pegi|navigation|icon",q.path,re.I):continue
            if not (re.search(r"\.(jpg|jpeg|png|webp)$",q.path,re.I) or "image" in q.path.lower() or "/media/" in q.path.lower() or "og:image" in alt):continue
            if p.get("code") and not q.hostname.endswith(".qstv.on.epicgames.com"):continue
            f=ficha(u,p["url"],p["tag"],alt or q.path)
            if p.get("code"):f.update({"codigo_isla":p["code"],"descripcion_fuente":"Miniatura promocional de "+p["nombre_isla"]+"; permisos del creador pendientes"})
            if p.get("temporada"):
                f["temporada"]=p["temporada"]
                if p["temporada"]!=2026:f["tipo_material"]="referencia histórica ilustrativa; no metraje del evento 2026"
            out.setdefault((q.hostname,q.path),f)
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
def rockstar_publico(p):
    """Recuperar imágenes del anuncio exacto, si la página pública las muestra.
    No reutilizar imágenes de otras noticias ni saltar controles de acceso.
    """
    from playwright.sync_api import sync_playwright
    q=seguro(p["url"])
    m=re.search(r"/article/([a-z0-9]+)/",q.path)
    if not m:return []
    post=m.group(1)
    out={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        page=browser.new_page(viewport={"width":1440,"height":960})
        try:
            response=page.goto(p["url"],wait_until="domcontentloaded",timeout=35000)
            if response is None or response.status>=400:return []
            page.wait_for_timeout(2000)
            # Las imágenes interiores pueden cargarse sólo al llegar a ellas.
            for i in range(1,9):
                page.evaluate("(i)=>window.scrollTo(0, i*window.innerHeight)",i)
                page.wait_for_timeout(350)
            raw=html.unescape(page.content()).replace(r"\/","/").replace(r"\u002F","/")
            urls=re.findall(r'https://[^"\s<>\\]+?\.(?:jpg|jpeg|png|webp)(?:\?[^"\s<>\\]*)?',raw,re.I)
            urls+=page.locator("img").evaluate_all("(imgs)=>imgs.map(i=>i.currentSrc || i.src).filter(Boolean)")
            for u in urls:
                try:v=seguro_sin_dns(u)
                except ValueError:continue
                if v.hostname!="media-rockstargames-com.akamaized.net":continue
                if "/posts/"+post+"/" not in v.path:continue
                out.setdefault(v.path,ficha(u,p["url"],p["tag"],"imagen del anuncio exacto de Rockstar; revisar sujeto","referencia promocional oficial"))
        except Exception as e:
            print("PF177_ROCKSTAR",post,type(e).__name__,flush=True)
        finally:
            browser.close()
    return list(out.values())[:24]

def noticias_steam(s):
    # Consultar el anuncio de editor exacto, no una colección de noticias antiguas.
    from datetime import datetime,timezone
    end=int(datetime.fromisoformat(s["date"]+"T23:59:59+00:00").timestamp())
    url="https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid="+s["app"]+"&count=20&maxlength=0&enddate="+str(end)
    j=json.loads(obtener(url,8_000_000))
    out=[]
    for n in j["appnews"]["newsitems"]:
        if n.get("title","").strip().casefold()!=s["title"].casefold():continue
        if datetime.fromtimestamp(n["date"],timezone.utc).date().isoformat()!=s["date"]:continue
        body=html.unescape(n.get("contents","")).replace(r"\/","/")
        body=body.replace("{STEAM_CLAN_IMAGE}","https://clan.cloudflare.steamstatic.com/images")
        for u in re.findall(r'https://[^"\s<>\[\]\\]+?\.(?:jpg|jpeg|png|webp)(?:\?[^"\s<>\[\]\\]*)?',body,re.I):
            try:seguro_sin_dns(u)
            except ValueError:continue
            f=ficha(u,n.get("url") or url,s["tag"],"imagen del anuncio exacto de editor "+s["date"],"referencia del anuncio oficial")
            if s.get("temporada"):
                f["temporada"]=s["temporada"]
                if s["temporada"]!=2026:f["tipo_material"]="referencia histórica ilustrativa; no metraje del evento 2026"
            out.append(f)
    return out
def capturas_web(t):
    # Capturas de páginas públicas, sin login, compras ni datos de usuario.
    # No se presentan como capturas del evento futuro o de la interfaz del juego.
    out=[]
    if not t.get("capturas_web"):return out
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        for i,s in enumerate(t["capturas_web"]):
            try:
                seguro(s["url"])
                page=browser.new_page(viewport={"width":1440,"height":960},locale="es-ES")
                page.goto(s["url"],wait_until="domcontentloaded",timeout=35000)
                page.wait_for_timeout(1500)
                body=page.locator("body").inner_text()[:30000]
                if not body.strip() or "Access Denied" in page.title():raise ValueError("página vacía")
                if s.get("esperado") and s["esperado"].casefold() not in body.casefold():raise ValueError("contenido no confirmado")
                for offset in (0,720) if i==2 else (0,):
                    page.evaluate("(y)=>window.scrollTo(0,y)",offset)
                    page.wait_for_timeout(400)
                    data=page.screenshot(type="png")
                    if os.getenv("PF179_INVENTARIO_DIR"):
                        from preparar_navidad_pf179 import congelar
                        congelar(data)
                    with Image.open(io.BytesIO(data)) as im:
                        w,h=im.size;mini=im.convert("RGB").resize((64,64))
                    f=ficha(s["url"],s["url"],s.get("tag","steam"),s["descripcion"],"captura de web pública; no gameplay")
                    f.update({"sha256":hashlib.sha256(data).hexdigest(),"ancho":w,"alto":h,"bytes":len(data),"captura_scroll_y":offset})
                    out.append((f,mini))
                page.close()
            except Exception as e:
                print("PF176_CAPTURA_WEB",s["url"],type(e).__name__,flush=True)
        browser.close()
    return out

def descargar(f):
    try:
        data=obtener(f["url"],8*1024*1024)
        with Image.open(io.BytesIO(data)) as im:
            if min(im.size)<400 or im.width*im.height>24_000_000:return None
            w,h=im.size;im.verify()
        with Image.open(io.BytesIO(data)) as im: mini=im.convert("RGB").resize((64,64))
        if os.getenv("PF179_INVENTARIO_DIR"):
            from preparar_navidad_pf179 import congelar
            congelar(data)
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
        try:candidatos.extend(pagina({**p,"meta_oficial_isla":t.get("paginas_islas_meta") and p["tag"]=="isla navidena"}))
        except (OSError,ValueError,TypeError,KeyError) as e:errors.append({"fuente":p["url"],"error":type(e).__name__})
    if t["id"] in ("pf175-gta-online-fiestas","pf175-reddead-navidad","pf183-reddead2"):
        oficiales=[p for p in t["pages"] if "rockstargames.com" in urllib.parse.urlsplit(p["url"]).hostname and "/article/" in p["url"]]
        for p in {urllib.parse.urlsplit(x["url"]).path.split("/article/")[-1].split("/")[0]:x for x in oficiales}.values():
            try:
                rows=rockstar_publico(p)
                for f in rows:
                    if t["id"]!="pf183-reddead2":
                        f["temporada"]=p.get("temporada",2026)
                        if f["temporada"]!=2026:f["tipo_material"]="referencia histórica ilustrativa; no metraje del evento 2026"
                candidatos.extend(rows)
            except (OSError,ValueError,TypeError) as e:errors.append({"fuente":p["url"],"error":type(e).__name__})
    for s in t.get("steam_apps",[]):
        try:candidatos.extend(steam(s))
        except (OSError,ValueError,TypeError,KeyError) as e:errors.append({"juego":s["tag"],"error":type(e).__name__})
    for f in t.get("referencias_directas",[]):
        registro=ficha(f["url"],f["fuente"],f["tag"],f["descripcion"],"referencia específica; permisos pendientes")
        if f.get("temporada"):
            registro["temporada"]=f["temporada"]
            if f["temporada"]!=2026:registro["tipo_material"]="referencia histórica ilustrativa; no metraje del evento 2026"
        candidatos.append(registro)
    if t.get("steam_news"):
        try:candidatos.extend(noticias_steam(t["steam_news"]))
        except (OSError,ValueError,TypeError,KeyError) as e:errors.append({"fuente":"Steam noticias del editor","error":type(e).__name__})
    for s in t.get("steam_news_alternativos",[]):
        try:candidatos.extend(noticias_steam(s))
        except (OSError,ValueError,TypeError,KeyError) as e:errors.append({"fuente":"Steam noticias alternativas","error":type(e).__name__})
    if t.get("reutilizar_minecraft"):
        for x in prev:
            if x["tema"].startswith("pf-nav26-minecraft") and re.search(r"nieve|calcita|hielo_compacto|construcci",x.get("etiqueta_fuente",""),re.I):
                candidatos.append(ficha(x["url"],x["fuente"],"construccion nieve",x["etiqueta_fuente"],"referencia oficial de bloques"))
    if t.get("reutilizar_hardware"):
        for x in prev:
            if x["tema"]=="pf-nav26-xbox-devkit" and re.search(r"hardware|consola",x.get("etiqueta_fuente",""),re.I):
                candidatos.append(ficha(x["url"],x["fuente"],"xbox",x["etiqueta_fuente"],"referencia de hardware; no interfaz de configuración"))
    if t["id"]=="pf175-reddead-navidad":
        candidatos.sort(key=lambda f:f.get("temporada",2026),reverse=True)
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
    # PF-183: material oficial ya inventariado de GTA VI, sin reetiquetar
    # fotogramas como gameplay ni conceder permisos comerciales.
    if t.get("rockstar_gallery"):
        from rockstar_media import BASE as BANCO, preparar_banco, cargar_banco
        from preparar_navidad_pf179 import congelar
        preparar_banco()
        catalogo=cargar_banco()
        n=0
        for item in catalogo["imagenes"]:
            ruta=(BANCO/item["archivo"]).resolve()
            data=ruta.read_bytes()
            if hashlib.sha256(data).hexdigest()!=item["sha256"] or len(data)>8*1024*1024:continue
            with Image.open(io.BytesIO(data)) as im:
                w,h=im.size
                if min(w,h)<400:continue
                mini=im.convert("RGB").resize((64,64))
            if any(sum(ImageStat.Stat(ImageChops.difference(mini,v)).mean)/765<.025 for v in minis):continue
            f=ficha(catalogo["archivo_oficial"],catalogo["origen"],"gta vi",item["nombre"],"captura promocional oficial ilustrativa; no gameplay propio")
            f.update({"sha256":item["sha256"],"ancho":w,"alto":h,"bytes":len(data)})
            congelar(data)
            out.append(f);minis.append(mini);n+=1
            if n>=8:break
    for f,mini in capturas_web(t):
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
    if t["id"]=="pf175-reddead-navidad":
        print("PF180_REDDEAD_COBERTURA",len(selected),"/",t["minimo"],"candidatos",len(unique),"errores",json.dumps(errors,ensure_ascii=False),flush=True)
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
    total=sum(r["estado"]!="incompleto" for r in results)
    print("PF175_COMPLETADOS",total,"/17; revisar informe antes de generar",flush=True)
    if total!=17:raise SystemExit("Bancos incompletos; consultar informe. No se inicia producción.")
if __name__=="__main__":main()
