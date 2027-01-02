"""Referencias documentales oficiales, exclusivamente para borradores de noticias.
No son un banco de derechos aprobados. No extrae tráileres de plataformas,
no simula gameplay y no presupone licencia comercial. Se conserva el control
semántico y de desnudez de las imágenes, clips y MP4 final.
"""
import argparse,hashlib,io,json,os,re,shutil,subprocess,tempfile,urllib.parse
from pathlib import Path
from PIL import Image,ImageOps,ImageChops,ImageStat
from banco_enero_v2 import temas,descubrir,segura
from adquirir_referencias_pf139 import obtener
from seguridad_regeneracion_enero import huella
from filtrar_banco_rockstar_v2 import foto_apta
from auditoria_semantica_pf131 import auditar

STEAM={"shared.fastly.steamstatic.com","shared.akamai.steamstatic.com",
       "clan.fastly.steamstatic.com","clan.akamai.steamstatic.com",
       "store.fastly.steamstatic.com","store.akamai.steamstatic.com"}
CDN={"images.ctfassets.net","img.finalfantasy.com","xboxwire.thesourcemediaassets.com",
     "p325k7wa.twic.pics","static.bandainamcoent.eu","dlcdnwebimgs.asus.com",
     "cdn.forza.net","cdn.cloudflare.steamstatic.com","community.cloudflare.steamstatic.com",
     "community.akamai.steamstatic.com","community.fastly.steamstatic.com"}
def permitido(tema):
    return tema in temas() and os.getenv("PF_ENERO_REVISION_DOCUMENTAL")=="1"

def ruta(tema):
    if not permitido(tema):raise RuntimeError("Revisión documental no autorizada para este tema")
    return Path(os.environ["RUNNER_TEMP"])/"pf_enero_documental"/tema

def activo(tema):
    return permitido(tema) and (ruta(tema)/"manifest.json").is_file()

def manifest(tema):
    if not activo(tema):raise RuntimeError("Falta manifiesto de revisión documental")
    d=json.loads((ruta(tema)/"manifest.json").read_text(encoding="utf-8"))
    if d["tema"]!=tema or d["solo_privado"] is not True or d["derechos_confirmados"] is not False:
        raise RuntimeError("Manifiesto no válido")
    if len(d["imagenes"])<3 or len(d["clips"])<1:raise RuntimeError("Banco documental incompleto")
    for x in d["imagenes"]+d["clips"]:
        if x["derechos_confirmados"] is not False or x["tema"]!=tema or x["origen"]!="referencia_editorial":
            raise RuntimeError("Recurso documental fuera del alcance")
        f=Path(x["archivo"])
        if f.name!=str(f) or not re.fullmatch(r"[a-f0-9]{64}",x["sha256"]):
            raise RuntimeError("Identidad de recurso inválida")
    return d

def copiar(tema,tipo,destino):
    filas=manifest(tema)[tipo]
    destino=Path(destino);destino.mkdir(parents=True,exist_ok=True)
    salida=[]
    for i,x in enumerate(filas):
        p=ruta(tema)/x["archivo"]
        if p.is_symlink() or not p.is_file() or huella(p)!=x["sha256"]:
            raise RuntimeError("Recurso distinto del auditado")
        out=destino/("documental_"+str(i)+p.suffix)
        shutil.copyfile(p,out)
        if tipo=="imagenes":salida.append((out,x["credito"]))
        else:salida.append({"ruta":out,"segundos":x["segundos"],"credito":x["credito"],
            "origen":"referencia_editorial","tipo_material":x["tipo_material"]})
    return salida

def fuente_permitida(tema,x):
    c=temas()[tema];u=urllib.parse.urlsplit(x["url"]);f=x["fuente"]
    if u.scheme!="https" or u.username or u.password:return False
    if not u.path.lower().endswith((".jpg",".jpeg",".png",".webp")):return False
    if f.startswith("https://store.steampowered.com/app/") and c.get("appid"):
        a=str(c["appid"])
        return f.rstrip("/")=="https://store.steampowered.com/app/"+a and u.hostname in STEAM and "/"+a+"/" in u.path
    if f not in c["fuentes"] and f!=c["documentacion"]["url"]:return False
    if u.hostname not in set(c["hosts"])|STEAM|CDN:return False
    if any(x in urllib.parse.urlsplit(f).hostname for x in ("gamespress","press.uk.square-enix","press.de.square-enix")):return False
    return True

def contexto_visual(tema,fuente,tipo,detalle=""):
    c=temas()[tema]
    return (c["sujeto"]+" | "+c.get("contexto_visual","")+
            " | Fuente editorial específica: "+fuente+
            " | Tipo: "+tipo+" | Detalle de la fuente: "+detalle+
            ". Comprueba la compatibilidad visual con estos hechos; rechaza contenido contradictorio, ajeno, ilegible o ambiguo. "
            "Una captura promocional de un entorno no necesita mostrar el logotipo. "
            "Si es captura de una página, verifica contenido identificable de la noticia, no la confundas con gameplay. "
            "No aceptes una URL o pie de foto como única evidencia visual.")
def ficha(tema,p,fuente,url,credito,tipo,**extra):
    return {"tema":tema,"archivo":p.name,"sha256":huella(p),"fuente_publica":fuente,
        "url":url,"credito":credito[:80],"origen":"referencia_editorial",
        "derechos_confirmados":False,"tipo_material":tipo,**extra}

def captura_documental(tema,destino):
    """Graba la navegación real por un único anuncio público, sin reproducir tráileres."""
    from playwright.sync_api import sync_playwright
    c=temas()[tema];d=c["documentacion"];src=d["url"]
    hosts=set(c["hosts"])|STEAM|CDN|{urllib.parse.urlsplit(src).hostname}
    hosts|={urllib.parse.urlsplit(x).hostname for x in c["fuentes"]}
    verificados=set()
    def ruta_red(r):
        u=urllib.parse.urlsplit(r.request.url)
        try:
            if r.request.method not in ("GET","HEAD") or r.request.resource_type in ("media","websocket") or u.hostname not in hosts or u.scheme!="https":
                r.abort();return
            if u.hostname not in verificados:
                segura(r.request.url,hosts);verificados.add(u.hostname)
            r.continue_()
        except (ValueError,OSError):r.abort()
    grabacion=destino/"navegacion";grabacion.mkdir(exist_ok=True)
    paneles=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=["--mute-audio"])
        ctx=browser.new_context(viewport={"width":720,"height":1280},
            record_video_dir=str(grabacion),record_video_size={"width":720,"height":1280},
            service_workers="block",java_script_enabled=True)
        ctx.route("**/*",ruta_red)
        page=ctx.new_page()
        page.goto(src,wait_until="domcontentloaded",timeout=45000)
        page.wait_for_timeout(1800)
        if urllib.parse.urlsplit(page.url).hostname!=urllib.parse.urlsplit(src).hostname:
            raise RuntimeError("Anuncio redirigido fuera de la fuente")
        for pat in (r"^Reject all$",r"^Reject cookies$",r"^Decline all$",r"^Rechazar todas$",r"^Rechazar cookies$"):
            try:
                b=page.get_by_role("button",name=re.compile(pat,re.I)).first
                if b.is_visible():b.click(timeout=1200)
            except Exception:pass
        locator=page.get_by_text(d["busqueda"],exact=False).first
        try:
            locator.wait_for(state="visible",timeout=12000)
            locator.scroll_into_view_if_needed(timeout=5000)
        except Exception as e:
            # La página debe mostrar el título exacto, no una pantalla de login/error.
            if d["busqueda"].casefold() not in page.locator("body").inner_text(timeout=5000).casefold():
                raise RuntimeError("No se pudo identificar el anuncio exacto") from e
        for i in range(5):
            page.wait_for_timeout(1200)
            panel=destino/f"pagina_{i}.png"
            page.screenshot(path=str(panel),animations="disabled",timeout=10000)
            paneles.append(panel)
            if i<4:page.mouse.wheel(0,180 if tema.endswith("-07") else 280)
        page.wait_for_timeout(2100)
        video=page.video
        ctx.close()
        if video is None:raise RuntimeError("No se grabó navegación real")
        original=Path(video.path())
        browser.close()
    out=destino/"documentacion.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-sseof","-7","-i",str(original),
        "-t","6.5","-an","-vf","fps=20,scale=720:1280,setsar=1","-c:v","libx264",
        "-preset","veryfast","-pix_fmt","yuv420p",str(out)],check=True,timeout=60)
    if out.stat().st_size<10000:raise RuntimeError("Grabación documental vacía")
    from video_material import _download_verificado # no se llama: archivo local
    # Medir la duración real y no suponer que la grabación dura exactamente 6,5 s.
    q=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(out)],
        capture_output=True,text=True,check=True,timeout=20)
    s=float(json.loads(q.stdout)["format"]["duration"])
    if not 3<=s<=7:raise RuntimeError("Duración documental no válida")
    return paneles,ficha(tema,out,src,src,d["credito"]+" · grabación documental",
                        "grabacion_pagina_oficial_no_gameplay",segundos=s)

def preparar(tema):
    if not permitido(tema):raise RuntimeError("Se necesita revisión privada explícita")
    from visuales_autorizados import catalogo
    from video_material import catalogo_clips
    if activo(tema):manifest(tema);return
    autorizadas=catalogo(tema);clips_aprobados=catalogo_clips(tema)
    if len({(x["url"],x.get("segundo")) for x in autorizadas})>=3 and clips_aprobados:
        print("Banco autorizado completo, se conserva producción habitual",flush=True);return
    from nudenet import NudeDetector
    detector=NudeDetector()
    destino=ruta(tema);destino.mkdir(parents=True,exist_ok=True)
    c=temas()[tema];d=c["documentacion"];sujeto=c["sujeto"]
    datos=descubrir(tema)
    fotos=[];miniaturas=[]
    def admitir(p,fuente,url,credito,tipo,**extra):
        try:
            with Image.open(p) as im:
                rgb=ImageOps.exif_transpose(im).convert("RGB")
                if min(rgb.size)<400 or rgb.width*rgb.height>18000000:return False
                mini=rgb.resize((64,64))
                if any(sum(ImageStat.Stat(ImageChops.difference(mini,x)).mean)/765<.025 for x in miniaturas):
                    return False
                rgb.thumbnail((1920,1280))
                rgb.save(p,format="PNG",optimize=True)
            with tempfile.TemporaryDirectory() as tmp:
                if not foto_apta(detector,p,Path(tmp)/"encuadre.jpg"):return False
            try:
                contexto=contexto_visual(tema,fuente,tipo,extra.get("detalle",""))
                resultados=auditar([{"id":"referencia","juego":sujeto,"tipo":tipo,"contexto":contexto,"ruta":p}])
                if resultados!=[{"id":"referencia","estado":"apto_modelo"}]:
                    raise RuntimeError("Respuesta de auditoría no válida")
            except RuntimeError as e:
                if "material ambiguo o no pertinente" in str(e):
                    print("Referencia descartada por identidad:",p.name,flush=True);return False
                raise
            miniaturas.append(mini)
            fotos.append(ficha(tema,p,fuente,url,credito,tipo,auditoria_semantica="apto_modelo",contexto_auditoria=contexto,**extra))
            print("Referencia validada:",p.name,tipo,flush=True)
            return True
        except (OSError,ValueError) as e:
            print("Referencia descartada:",type(e).__name__,flush=True);return False
    candidatas=[x for x in datos["candidatos"] if x["tipo"]=="imagen" and fuente_permitida(tema,x)]
    for i,x in enumerate(candidatas[:32]):
        if len(fotos)>=6:break
        path=destino/f"foto_{i}.png"
        try:
            url=urllib.parse.quote(x["url"],safe=":/?&=%,+@;!$'()*[]-._~")
            if urllib.parse.urlsplit(url).hostname=="p325k7wa.twic.pics":
                q=urllib.parse.urlsplit(url)
                url=urllib.parse.urlunsplit((q.scheme,q.netloc,q.path,"twic=v1/cover=1600/quality=85/output=jpeg",""))
            from visuales_autorizados import _validar_url_descarga
            _validar_url_descarga(url)
            data=obtener(url,8*1024*1024)
            with Image.open(io.BytesIO(data)) as im:
                im.verify()
            with Image.open(io.BytesIO(data)) as im:
                if min(im.size)<400 or im.width*im.height>18000000:continue
                ImageOps.exif_transpose(im).convert("RGB").save(path,format="PNG")
            admitir(path,x["fuente"],url,d["credito"]+" · material de prensa",
                    "imagen promocional publicada del tema exacto",detalle=x.get("detalle","")[:160])
        except (OSError,ValueError) as e:
            print("Descarga descartada:",type(e).__name__,flush=True)
    paneles,clip=captura_documental(tema,destino)
    # No confundir documentación con gameplay. Las capturas son de la
    # página real, no tarjetas ni ilustraciones generadas.
    for i,path in enumerate(paneles):
        if len(fotos)>=6:break
        admitir(path,d["url"],d["url"],d["credito"]+" · captura de anuncio",
            "captura real de la página oficial de la noticia, no gameplay",segundo=i*2)
    if len(fotos)<3:
        raise RuntimeError(f"Menos de tres imágenes/documentos distintos del tema tras verificación: {len(fotos)} aceptadas de {len(candidatas)} candidatas")
    m={"tema":tema,"solo_privado":True,"derechos_confirmados":False,"auditoria_semantica_version":2,
       "permiso_comercial_pendiente":True,"tipo_clip":clip["tipo_material"],
       "nota":"Citas visuales limitadas de publicaciones oficiales para revisión de una noticia. No publicar ni presentar como captura propia del juego.",
       "imagenes":fotos,"clips":[clip]}
    (destino/"manifest.json").write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding="utf-8")
    print("BANCO DOCUMENTAL REAL:",tema,len(fotos),"imágenes verificadas, 1 clip de la página oficial (no gameplay)",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tema",required=True)
    preparar(p.parse_args().tema)
