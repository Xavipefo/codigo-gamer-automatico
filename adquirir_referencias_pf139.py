"""PF-139: adquisición puntual de archivos de referencia de Deep Freeze.
No concede derechos, no sube imágenes ni llama a IA, no produce vídeos.
Conserva únicamente URLs públicas, dimensiones, huellas y sujetos.
"""
import hashlib,html,io,json,re,urllib.parse,urllib.request
from html.parser import HTMLParser
from pathlib import Path
from PIL import Image
from visuales_autorizados import SinRedirecciones,_validar_url_descarga

PAGINAS=[
"https://www.minecraft.net/en-us/updates/deep-freeze-drop",
"https://www.minecraft.net/en-us/article/play-deep-freeze",
"https://www.minecraft.net/en-us/article/deep-freeze-official-release-date",
"https://mcbe.news/w/Deep_Freeze",
]
CLAVES={
"calcita":r"calcite",
"ladrillos_de_nieve":r"snow.brick|snow.blockset",
"hielo_compacto":r"packed.ice.brick|packed.ice.blockset",
"frostbite":r"frostbite",
"bolas_de_hielo":r"ice.ball",
"congelacion":r"freezing|shiver",
"cuevas":r"ice.cave",
"cristales":r"ice.crystal",
"carambanos":r"icicle",
"tocadiscos":r"jukebox",
}
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        descripcion=" ".join(str(a.get(k) or "") for k in ("alt","title","aria-label"))
        for k,v in attrs:
            if not v: continue
            if k in ("srcset","data-srcset"):
                valores=[x.strip().split()[0] for x in v.split(",") if x.strip()]
            elif k in ("src","data-src","data-image","data-original","data-lazy-src","href","content") or "image" in k:
                valores=[v]
            else: continue
            for u in valores:
                if re.search(r"\.(?:png|jpe?g|webp)(?:[?#]|$)",u,re.I):
                    self.items.append((u,descripcion))
def obtener(url,limite):
    op=urllib.request.build_opener(SinRedirecciones())
    req=urllib.request.Request(url,headers={"User-Agent":"PixelFerozEditorialInventory/1.0"})
    with op.open(req,timeout=20) as r:
        data=r.read(limite+1)
        if len(data)>limite: raise ValueError("limite")
        return data
def candidatos():
    resultado={}
    for pagina in PAGINAS:
        try:
            raw=obtener(pagina,8_000_000).decode("utf-8",errors="replace")
        except Exception as e:
            print("PF-139 pagina",pagina,type(e).__name__,flush=True)
            continue
        p=Parser();p.feed(raw)
        # Algunos componentes guardan URLs en atributos JSON, no en img.
        for u in re.findall(r'(?:https://www\.minecraft\.net)?/content/dam/minecraftnet/[^"\s<>\\]+?\.(?:jpg|jpeg|png|webp)(?:\?[^"\s<>\\]*)?',html.unescape(raw),re.I):
            p.items.append((u,""))
        for u,alt in p.items:
            if u.startswith("//"):u="https:"+u
            u=urllib.parse.urljoin(pagina,u)
            q=urllib.parse.urlsplit(u)
            if q.hostname!="www.minecraft.net" or not q.path.startswith("/content/dam/minecraftnet/"): continue
            if any(k in q.path.lower() for k in ("/nav/","/navigation/","/franchise/theme/","/icons/","/logos/","/dungeons/","/legends/")):continue
            texto=urllib.parse.unquote(q.path+" "+alt).lower()
            grupos=[k for k,v in CLAVES.items() if re.search(v,texto)]
            if not grupos:continue
            if "deepfreeze" not in texto and "deep-freeze" not in texto and "wgd-26" not in texto and not alt.strip():continue
            entrada={"url":u,"fuente":pagina,"descripcion":alt[:350],"sujetos_candidatos":grupos,"estado":"referencia_no_autorizada"}
            if q.path not in resultado or len(alt)>len(resultado[q.path]["descripcion"]):resultado[q.path]=entrada
    return sorted(resultado.values(),key=lambda x: ("/key-art/" in x["url"],-len(x["sujetos_candidatos"]),not bool(x["descripcion"])))[:24]
def main():
    filas=[]
    huellas=set()
    for x in candidatos():
        try:
            _validar_url_descarga(x["url"])
            data=obtener(x["url"],8*1024*1024)
            with Image.open(io.BytesIO(data)) as im:
                im.verify()
            with Image.open(io.BytesIO(data)) as im:
                if min(im.size)<400:continue
                h=hashlib.sha256(data).hexdigest()
                if h in huellas:continue
                huellas.add(h)
                x.update({"ancho":im.width,"alto":im.height,"sha256":h,"bytes":len(data),"estado":"archivo_verificado_pendiente_permiso_y_revision"})
            filas.append(x)
            print("PF139_ARCHIVO "+json.dumps(x,ensure_ascii=False),flush=True)
        except Exception as e:
            print("PF-139 archivo no disponible",type(e).__name__,flush=True)
    Path("salida").mkdir(exist_ok=True)
    Path("salida/referencias_pf139.json").write_text(json.dumps(filas,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PF-139 archivos descargados y verificados:",len(filas),flush=True)
if __name__=="__main__":main()
