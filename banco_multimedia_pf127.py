"""PF-127: catálogo por tema, recursos licenciados y descubrimiento separado."""
import argparse
import hashlib
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

BASE=Path(__file__).resolve().parent
CAT=BASE/"multimedia/catalogo_pf127.json"
FUENTES=BASE/"multimedia/fuentes_pf127.json"

def leer(p):
    return json.loads(p.read_text(encoding="utf-8"))

def normalizar_id(ident):
    return ident.removesuffix("-pf126-corregido").removesuffix("-pf127-corregido")

def recursos(ident):
    """Solo fichas aprobadas, del tema exacto. No promover candidatos."""
    tema=normalizar_id(ident)
    salida=[]
    for f in leer(CAT)["recursos"]:
        if tema not in f["temas"] or f["estado"]!="aprobado":
            continue
        if f["licencia_url"] not in ("https://creativecommons.org/licenses/by/2.0/","https://creativecommons.org/licenses/by/3.0/","https://creativecommons.org/licenses/by/4.0/"):
            raise ValueError("PF-127: licencia no autorizada para este adaptador")
        archivo=f["archivo"]
        if Path(archivo).name!=archivo or not archivo.lower().endswith((".png",".jpg",".jpeg",".webp")):
            raise ValueError("PF-127: nombre de archivo incorrecto")
        h=hashlib.md5(archivo.encode("utf-8")).hexdigest()
        url="https://upload.wikimedia.org/wikipedia/commons/"+h[0]+"/"+h[:2]+"/"+urllib.parse.quote(archivo,safe="")
        salida.append({**f,"url":url,"credito":f["autor"],"derechos_confirmados":True})
    return salida

def tokens(texto):
    return set(re.findall(r"[a-z0-9]+","".join(c for c in unicodedata.normalize("NFKD",str(texto).casefold()) if not unicodedata.combining(c))))

def elegir_indice(fichas, texto, usadas):
    """Prioriza coincidencias de escena y variedad; no afirma comprensión visual."""
    consulta=tokens(texto)
    if not fichas:
        raise ValueError("PF-127: no hay fichas")
    return max(range(len(fichas)),key=lambda i:(len(consulta & tokens(" ".join(fichas[i].get("etiquetas",[]))))*3-usadas.count(i),-usadas.count(i),-i))

class Extraer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="img":
            for k in ("data-src","src"):
                if a.get(k):
                    self.items.append((a[k],a.get("alt","")[:300]))
        elif tag=="meta" and a.get("property") in ("og:image","og:image:url"):
            self.items.append((a.get("content",""),"Imagen editorial; revisar si es captura o arte"))

class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("PF-127: redirección no prevista")

def descubrir(tema):
    cfg=leer(FUENTES)
    paginas=list(dict.fromkeys(x["fuente"] for x in tema.get("hechos",[])))
    salida=[]
    for pagina in paginas:
        p=urllib.parse.urlsplit(pagina)
        if p.scheme!="https" or p.hostname not in cfg["dominios_articulos"] or p.username or p.password or p.port not in (None,443):
            continue
        try:
            op=urllib.request.build_opener(SinRedirecciones())
            req=urllib.request.Request(pagina,headers={"User-Agent":"PixelFerozEditorialInventory/1.0"})
            with op.open(req,timeout=18) as r:
                body=r.read(3_000_001)
            if len(body)>3_000_000:
                raise ValueError("Página demasiado extensa")
            parser=Extraer()
            parser.feed(body.decode("utf-8",errors="replace"))
            for link,alt in parser.items:
                u=urllib.parse.urljoin(pagina,link)
                q=urllib.parse.urlsplit(u)
                if q.scheme=="https" and q.hostname in cfg["dominios_imagenes"] and not q.username and not q.password and q.port in (None,443) and q.path.lower().endswith((".jpg",".jpeg",".png",".webp")):
                    salida.append({"tema":tema["id"],"url":u,"fuente_publica":pagina,"descripcion_fuente":alt,"estado":"pendiente_revision_derechos_y_contenido"})
        except (OSError,ValueError) as e:
            print("PF-127: fuente no disponible",p.hostname,type(e).__name__,flush=True)
    return list({x["url"]:x for x in salida}.values())[:40]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--salida",type=Path,required=True)
    p.add_argument("--descubrir",action="store_true")
    args=p.parse_args()
    temas=leer(BASE/"temas_verificados.json")
    informe=[]
    for t in temas:
        if not t["id"].startswith("pf-nav26-") or t["id"].endswith("-corregido"):
            continue
        fichas=recursos(t["id"])
        c=descubrir(t) if args.descubrir else []
        informe.append({"tema":t["id"],"aprobados":len(fichas),"candidatos":c})
        print(t["id"],"aprobados",len(fichas),"candidatos",len(c),flush=True)
    args.salida.parent.mkdir(parents=True,exist_ok=True)
    args.salida.write_text(json.dumps(informe,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
