"""Entrada de medios de enero: fuentes específicas y aprobación separada.
La detección de una URL pública no concede derechos de reproducción.
No descarga binarios candidatos ni extrae vídeos de plataformas.
"""
import json,os,urllib.parse,urllib.request,re,socket,ipaddress
from pathlib import Path
from html.parser import HTMLParser
BASE=Path(__file__).resolve().parent
CFG=BASE/"multimedia/fuentes_enero_v2.json"
APROBADOS=BASE/"multimedia/banco_enero_v2_aprobado.json"
def temas():return json.loads(CFG.read_text(encoding="utf-8"))["temas"]
def recursos(tema,tipo):
    if tema not in temas():return []
    datos=json.loads(APROBADOS.read_text(encoding="utf-8"))
    filas=datos["temas"].get(tema,{}).get(tipo,[])
    if not isinstance(filas,list):raise ValueError("Banco inválido")
    for x in filas:
        if x.get("derechos_confirmados") is not True or x.get("tema")!=tema or x.get("sujeto")!=temas()[tema]["sujeto"]:
            raise ValueError("Recurso sin autorización o de otro tema")
        if not x.get("evidencia_licencia") or not x.get("licencia_url","").startswith("https://"):
            raise ValueError("Falta evidencia verificable de licencia")
        if not re.fullmatch(r"[a-f0-9]{64}",x.get("sha256","")):raise ValueError("Falta huella del recurso autorizado")
    return filas
def segura(url,hosts):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.hostname not in hosts or u.username or u.password or u.port not in (443,None):
        raise ValueError("Origen no admitido")
    if any(not ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)):
        raise ValueError("DNS inseguro")
    return u
class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Redirección no admitida")
def leer(url,hosts):
    segura(url,hosts)
    op=urllib.request.build_opener(SinRedirecciones())
    with op.open(urllib.request.Request(url,headers={"User-Agent":"PixelFerozEditorialInventory/1.0"}),timeout=20) as r:
        data=r.read(8_000_001)
        if len(data)>8_000_000:raise ValueError("Respuesta demasiado grande")
        return data
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        for k in ("src","href","data-src","content","poster"):
            u=a.get(k) or ""
            if re.search(r"\.(?:jpg|jpeg|png|webp|mp4|webm|mov)(?:[?#]|$)",u,re.I):
                self.items.append((u,(a.get("alt") or a.get("title") or "")[:200]))
def descubrir(ident):
    cfg=temas()[ident]
    filas=[];vistos=set();errores=[]
    def agregar(url,tipo,fuente,detalle):
        try:
            u=urllib.parse.urlsplit(url)
            if u.scheme!="https" or not u.hostname or u.username or u.password:return
            if u.hostname in {"www.youtube.com","youtube.com","youtu.be","www.gamespress.com"}:return
            if url in vistos:return
            vistos.add(url)
            filas.append({"tipo":tipo,"url":url,"fuente":fuente,"detalle":detalle,"estado":"candidato_no_autorizado","derechos_confirmados":False})
        except ValueError:return
    for x in cfg.get("referencias_explicitas",[]):
        agregar(x["url"],"imagen",x["fuente"],x["detalle"])
    app=cfg.get("appid")
    if app:
        fuente=f"https://store.steampowered.com/app/{app}/"
        try:
            raw=leer(f"https://store.steampowered.com/api/appdetails?appids={app}&l=english",{"store.steampowered.com"})
            d=json.loads(raw)[str(app)]
            if d.get("success") is not True or str(d["data"].get("steam_appid"))!=str(app):raise ValueError("App ID incorrecto")
            data=d["data"]
            for im in data.get("screenshots",[])[:20]:
                u=im.get("path_full","")
                if f"/{app}/" in urllib.parse.urlsplit(u).path:agregar(u,"imagen",fuente,data.get("name",""))
            for mov in data.get("movies",[])[:8]:
                for fmt in ("mp4","webm"):
                    variantes=mov.get(fmt,{})
                    if not isinstance(variantes,dict):continue
                    u=variantes.get("480") or variantes.get("max") or ""
                    if u:agregar(u,"clip",fuente,mov.get("name",""))
        except (ValueError,OSError,KeyError,TypeError) as e:errores.append({"fuente":fuente,"error":type(e).__name__})
    # Solo páginas públicas que no requieren acceso a portales de prensa.
    for fuente in cfg["fuentes"]:
        host=urllib.parse.urlsplit(fuente).hostname
        if host not in {"news.xbox.com","forza.net","store.steampowered.com","press.asus.com","en.bandainamcoent.eu","www.bandainamcoent.com","www.tombraider.com","crystaldynamics.com","eu.finalfantasy.com","saber.games","rog.asus.com","www.square-enix.com","na.finalfantasy.com"} or not cfg["hosts"]:continue
        try:
            parser=Parser();parser.feed(leer(fuente,{host}).decode("utf-8",errors="replace"))
            for u,alt in parser.items:
                u=urllib.parse.urljoin(fuente,u)
                p=urllib.parse.urlsplit(u)
                if p.hostname not in cfg["hosts"]:continue
                ctx=urllib.parse.unquote(p.path)+" "+alt
                if not re.search(cfg["patron"],ctx,re.I) or re.search(r"favicon|logo|avatar|placeholder|spinner",ctx,re.I):continue
                tipo="clip" if re.search(r"\.(?:mp4|webm|mov)$",p.path,re.I) else "imagen"
                agregar(u,tipo,fuente,alt)
        except (ValueError,OSError,KeyError,TypeError) as e:errores.append({"fuente":fuente,"error":type(e).__name__})
    return {"tema":ident,"sujeto":cfg["sujeto"],"fuentes":cfg["fuentes"],"politica":cfg["politica"],"nota":cfg["nota"],"candidatos":filas,"errores":errores,"derechos_confirmados":False}
def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--tema",required=True,choices=sorted(temas()))
    a=p.parse_args()
    informe=descubrir(a.tema)
    out=Path("salida");out.mkdir(exist_ok=True)
    (out/"inventario_enero.json").write_text(json.dumps(informe,ensure_ascii=False,indent=2))
    print(a.tema,"referencias imagen",sum(x["tipo"]=="imagen" for x in informe["candidatos"]),"referencias clip",sum(x["tipo"]=="clip" for x in informe["candidatos"]),"sin licencia inferida",flush=True)
if __name__=="__main__":main()
