"""PF-147: locate exact snow-blockset media in public publisher HTML."""
import html,re,urllib.parse,json,hashlib,io
from PIL import Image
from adquirir_referencias_pf139 import obtener
from visuales_autorizados import _validar_url_descarga
for idioma in ("en-us","es-mx","pl-pl","zh-hans"):
    url=f"https://www.minecraft.net/{idioma}/updates/deep-freeze-drop"
    try:
        raw=html.unescape(obtener(url,8_000_000).decode("utf-8",errors="replace")).replace("\\/","/")
    except Exception as e:
        print("PF147 source",idioma,type(e).__name__);continue
    for p in sorted(set(re.findall(r'(?:https://www\.minecraft\.net)?/content/dam/minecraftnet/[^"\s<>\\]+?\.(?:png|jpg|jpeg|webp)',raw,re.I))):
        if not re.search(r"wgd.26.*(?:snow|brick|blockset)",p,re.I):continue
        u=urllib.parse.urljoin(url,p)
        print("PF147_URL",u,flush=True)
        if not re.search(r"snow",p,re.I):continue
        try:
            _validar_url_descarga(u)
            data=obtener(u,8*1024*1024)
            with Image.open(io.BytesIO(data)) as im:
                if min(im.size)<400:continue
                print("PF147_ARCHIVO "+json.dumps({"url":u,"sha256":hashlib.sha256(data).hexdigest(),"ancho":im.width,"alto":im.height,"fuente":url}),flush=True)
        except Exception as e: print("PF147 descarga",type(e).__name__,flush=True)
