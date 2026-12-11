"""PF-140/141: localizar referencias directas adicionales; no autorizar ni producir."""
import hashlib,html,io,json,re,urllib.parse
from pathlib import Path
from PIL import Image
from adquirir_referencias_pf139 import Parser,obtener
from visuales_autorizados import _validar_url_descarga

PAGINAS=[
("minecraft","https://www.minecraft.net/en-us/updates/deep-freeze-drop"),
("minecraft","https://www.minecraft.net/en-us/article/play-deep-freeze"),
("minecraft","https://mcbe.news/w/Deep_Freeze"),
("fortnite","https://www.fortnite.com/news/fortnite-infinite-victory-is-only-the-beginning?lang=en-US"),
("fortnite","https://www.fortnite.com/news/big-changes-to-fortnite-crew-launching-december-5?lang=en-US"),
("fortnite","https://fortnitenews.com/patch-notes-for-fortnite-v44-00-fortnite-infinite/"),
("fortnite","https://www.fortnite.com/@epic/battle-royale"),
]
DOMINIOS={"minecraft":{"www.minecraft.net"},"fortnite":{"cdn2.unrealengine.com","cdn1.epicgames.com","cdn2.epicgames.com","static-assets-prod.epicgames.com","cms-assets.unrealengine.com","images.contentstack.io"}}
def main():
    seen=set()
    rows=[]
    for juego,pagina in PAGINAS:
        try:
            raw=obtener(pagina,8_000_000).decode("utf-8",errors="replace")
        except Exception as e:
            print("PF140141_SOURCE",pagina,type(e).__name__,flush=True)
            continue
        p=Parser();p.feed(raw)
        raw=html.unescape(raw).replace("\\/","/")
        for u in re.findall(r'https://[^"\s<>\\]+?\.(?:png|jpe?g|webp)(?:\?[^"\s<>\\]*)?',raw,re.I):
            p.items.append((u,""))
        n=0
        for link,alt in p.items:
            if n>=16:break
            u=urllib.parse.urljoin(pagina,link)
            q=urllib.parse.urlsplit(u)
            if q.scheme!="https" or q.hostname not in DOMINIOS[juego] or q.username or q.password:continue
            if juego=="minecraft":
                if not re.search(r"snow|nieve",urllib.parse.unquote(q.path+" "+alt),re.I):continue
                if "/games/minecraft/" not in q.path:continue
            else:
                if not re.search(r"infinite|barrier|crew|v44|loadout|royale|weapon|spritedeck|first.person|reward|v.bucks",urllib.parse.unquote(q.path+" "+alt),re.I):continue
            key=(juego,q.netloc,q.path)
            if key in seen:continue
            seen.add(key)
            try:
                _validar_url_descarga(u)
                data=obtener(u,8*1024*1024)
                with Image.open(io.BytesIO(data)) as im:
                    im.verify()
                with Image.open(io.BytesIO(data)) as im:
                    if min(im.size)<400:continue
                    row={"juego":juego,"url":u,"fuente":pagina,"descripcion":alt[:300],"ancho":im.width,"alto":im.height,"sha256":hashlib.sha256(data).hexdigest(),"estado":"referencia_pendiente_permiso_y_clasificacion"}
                rows.append(row);n+=1
                print("PF140141_ARCHIVO "+json.dumps(row,ensure_ascii=False),flush=True)
            except Exception as e:
                print("PF140141_IMAGE",type(e).__name__,flush=True)
        print("PF140141_SOURCE",pagina,"archivos",n,flush=True)
    Path("salida").mkdir(exist_ok=True)
    Path("salida/referencias_pf140141.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PF140141_TOTAL",len(rows),flush=True)
if __name__=="__main__":main()
