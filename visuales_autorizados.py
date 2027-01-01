"""Fotografías autorizadas (propias, IA propia o licencia), con atribución.

PF_IMAGENES_JSON es GitHub Secret opcional. Formato:
{"id-tema":[{"url":"https://cdn.example.com/foto.jpg",
 "derechos_confirmados":true, "origen":"propio|ia_original|licenciado|oficial_autorizado",
 "credito":"Nombre del titular", "fuente_publica":"https://example.com/credito"}]}

Nunca descargar automáticamente de Rockstar, YouTube o fuentes no
autorizadas. Atribuir NO concede por sí mismo derechos.
"""
import ipaddress
import json
import os
import socket
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

TIPOS = {"propio", "ia_original", "licenciado", "oficial_autorizado"}
LIMITE_IMAGEN = 8 * 1024 * 1024


def catalogo(tema_id):
    from referencias_enero_privado import activo as documental_activo, manifest as documental_manifest
    if documental_activo(tema_id):return documental_manifest(tema_id)["imagenes"]
    from revision_privada_pf147 import es_piloto, referencias
    if es_piloto(tema_id):
        return referencias(tema_id)
    raw = os.environ.get("PF_IMAGENES_JSON", "").strip()
    try:
        datos = json.loads(raw) if raw else {}
    except (ValueError, TypeError):
        raise ValueError("PF_IMAGENES_JSON no contiene JSON válido") from None
    if not isinstance(datos, dict):
        raise ValueError("PF_IMAGENES_JSON debe ser un objeto")
    # La revisión corregida utiliza exclusivamente el banco autorizado del tema original.
    original_id = tema_id.removesuffix("-pf126-corregido")
    elementos = datos.get(tema_id, datos.get(original_id, []))
    if not isinstance(elementos, list):
        raise ValueError("El banco por tema debe ser una lista")
    estricto=os.getenv("PF127_BANCO_REAL")=="1" and tema_id.startswith("pf-nav26-")
    if estricto:
        from banco_multimedia_pf127 import recursos,normalizar_id
        from video_material import catalogo_clips
        compartidos=datos.get("_banco",[])
        if not isinstance(compartidos,list) or not all(isinstance(x,dict) and isinstance(x.get("temas"),list) for x in compartidos):
            raise ValueError("PF-133: banco compartido de imágenes inválido")
        elementos=elementos+[x for x in compartidos if normalizar_id(tema_id) in x["temas"]]
        if not all(isinstance(x,dict) and "derivado_clip" not in x for x in elementos):
            raise ValueError("PF-133: ficha de imagen inválida")
        elementos+=recursos(tema_id)
        for clip in catalogo_clips(tema_id):
            for captura in clip.get("capturas",[]):
                elementos.append({**clip,"derivado_clip":True,"segundo":captura["segundo"],"etiquetas":captura["etiquetas"]})
        # Identidad por archivo y fotograma; distintos instantes pueden proceder de un único vídeo.
        elementos=list({(x.get("url"),x.get("segundo") if x.get("derivado_clip") else None):x for x in elementos}.values())
    elif os.getenv("PF127_BANCO_REAL")=="1":
        from banco_multimedia_pf127 import recursos
        elementos+=recursos(tema_id)
    from banco_enero_v2 import recursos as recursos_enero
    elementos = elementos + recursos_enero(tema_id,"imagenes")
    if len(elementos)>40:
        raise ValueError("Máximo 40 imágenes por tema")
    for i,item in enumerate(elementos):
        if not isinstance(item, dict):
            raise ValueError("Cada imagen necesita ficha de licencia")
        if item.get("derechos_confirmados") is not True or item.get("origen") not in TIPOS:
            raise ValueError("Imagen sin derechos confirmados o origen válido")
        if not isinstance(item.get("credito"), str) or not 2 <= len(item["credito"]) <= 80:
            raise ValueError("Imagen sin crédito de titular")
        origen = urllib.parse.urlsplit(item.get("fuente_publica", ""))
        if origen.scheme != "https" or not origen.hostname:
            raise ValueError("Imagen sin fuente pública HTTPS para atribución")
        from franquicias_pf126 import exige_capturas, franquicia
        if exige_capturas(tema_id):
            if item.get("juego") != franquicia(tema_id) or item.get("tipo_material") != "captura_real" or item.get("origen") == "ia_original":
                raise ValueError("PF-126: captura real del juego exacto y derechos obligatorios")
        if os.getenv("PF127_BANCO_REAL")=="1" and tema_id.startswith("pf-nav26-"):
            from franquicias_pf126 import franquicia
            if item.get("origen")=="ia_original" or item.get("juego") != franquicia(tema_id) or item.get("tipo_material") not in ("captura_real","foto_real","interfaz_real"):
                raise ValueError("PF-127: recurso no real o de otra franquicia")
            licencia=urllib.parse.urlsplit(item.get("licencia_url",""))
            if licencia.scheme!="https" or not licencia.hostname:
                raise ValueError("PF-133: falta referencia HTTPS de permiso o licencia")
            etiquetas=item.get("etiquetas")
            if not isinstance(etiquetas,list) or not etiquetas or not all(isinstance(x,str) and x.strip() for x in etiquetas):
                raise ValueError("PF-127: faltan etiquetas de escena")
        if item.get("derivado_clip") is True and estricto:
            from video_material import url_segura
            url_segura(item.get("url"))
        else:
            _validar_url_descarga(item.get("url"))
    return elementos


def _validar_url_descarga(url):
    if not isinstance(url, str) or len(url) > 2000:
        raise ValueError("URL de imagen inválida")
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.port not in (None,443):
        raise ValueError("La imagen debe usar HTTPS")
    if u.username or u.password or not u.path.lower().endswith((".jpg",".jpeg",".png",".webp")):
        raise ValueError("Solo imágenes directas JPG, PNG o WebP")
    host = u.hostname.lower()
    if host in ("localhost", "youtube.com", "rockstargames.com") or any(
        host.endswith("."+p) for p in ("localhost", "youtube.com", "rockstargames.com")
    ):
        raise ValueError("Se necesita un archivo propio o con licencia, no extracción de plataformas")
    try:
        direcciones = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        raise ValueError("Servidor de imagen no resoluble") from None
    if not direcciones or any(
        not ipaddress.ip_address(x[4][0]).is_global for x in direcciones
    ):
        raise ValueError("No se permiten IP privadas/reservadas")


class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        raise ValueError("No se siguen redirecciones de imágenes")


def descargar_imagenes(tema_id, directorio):
    from referencias_enero_privado import activo as documental_activo, copiar as documental_copiar
    if documental_activo(tema_id):return documental_copiar(tema_id,"imagenes",directorio)
    lista = catalogo(tema_id)
    if not lista:
        return []
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    recursos = []
    opener = urllib.request.build_opener(SinRedirecciones())
    clips_descargados={}
    for i, item in enumerate(lista):
        destino = directorio / f"autorizada_{i}.png"
        try:
            if item.get("derivado_clip"):
                from video_material import _download_verificado
                from clips_multijuego_pf132 import extraer
                url=item["url"]
                if url not in clips_descargados:
                    sufijo=Path(urllib.parse.urlsplit(url).path).suffix.lower()
                    clip=directorio/"fuentes_clips"/f"fuente_{len(clips_descargados)}{sufijo}"
                    duracion=_download_verificado(item,clip)
                    clips_descargados[url]=(clip,duracion)
                clip,duracion=clips_descargados[url]
                if not 0<=item["segundo"]<duracion-.05:
                    raise ValueError("PF-133: fotograma fuera del clip")
                temporal=destino.with_suffix(".frame.png")
                extraer(clip,item["segundo"],temporal)
            elif item.get("origen")=="referencia_editorial":
                # Mismo cliente que verificó los seis originales. Solo referencias
                # explícitas de un piloto; nunca concede derechos ni ignora SHA.
                from revision_privada_pf147 import activo
                from adquirir_referencias_pf139 import obtener
                if not activo(tema_id):
                    raise ValueError("PF-147: referencia fuera de borrador")
                if item.get("revision_manual_pf166") is True:
                    from recuperar_fortnite_pf165 import leer_congelada
                    data=leer_congelada(tema_id,item)
                elif item.get("revision_manual_pf167") is True:
                    from preparar_wrapup_pf167 import leer_congelada
                    data=leer_congelada(tema_id,item)
                elif item.get("revision_manual_pf169") is True:
                    from preparar_lote_pf169 import leer_congelada
                    data=leer_congelada(tema_id,item)
                else:
                    data=obtener(item["url"],LIMITE_IMAGEN)
                import hashlib
                if hashlib.sha256(data).hexdigest()!=item["sha256"]:
                    raise ValueError("PF-147: la referencia cambió desde su verificación")
                temporal=destino.with_suffix(".part")
                temporal.write_bytes(data)
            else:
                req = urllib.request.Request(
                    item["url"], headers={"User-Agent":"PixelFerozRightsChecked/1.1 (https://github.com/Xavipefo/codigo-gamer-automatico)"}
                )
                with opener.open(req, timeout=30) as r:
                    tipo = r.headers.get("Content-Type","").lower()
                    if not tipo.startswith("image/"):
                        raise ValueError("El recurso no es una imagen")
                    data = r.read(LIMITE_IMAGEN + 1)
                if len(data) > LIMITE_IMAGEN or len(data) < 150:
                    raise ValueError("Imagen vacía o demasiado grande")
                if item.get("git_blob_sha"):
                    import hashlib
                    if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=item["git_blob_sha"]:
                        raise ValueError("PF-149: captura de documentación distinta de la verificada")
                if item.get("sha256"):
                    import hashlib
                    if hashlib.sha256(data).hexdigest()!=item["sha256"]:
                        raise ValueError("PF-133: imagen distinta de la autorizada")
                temporal = destino.with_suffix(".part")
                temporal.write_bytes(data)
            try:
                with Image.open(temporal) as im:
                    im.verify()
                with Image.open(temporal) as im:
                    if im.width * im.height > 18_000_000 or min(im.size) < 400:
                        raise ValueError("Imagen demasiado grande o de baja resolución")
                    orientada=ImageOps.exif_transpose(im)
                    if "A" in orientada.getbands() or "transparency" in orientada.info:
                        rgba=orientada.convert("RGBA")
                        fondo=Image.new("RGBA",rgba.size,(22,30,44,255))
                        fondo.alpha_composite(rgba)
                        limpio=fondo.convert("RGB")
                    else:
                        limpio=orientada.convert("RGB")
                    limpio.thumbnail((2400,1600))
                    limpio.save(destino, format="PNG")
            finally:
                temporal.unlink(missing_ok=True)
            recursos.append((destino, item["credito"]))
        except (OSError, urllib.error.URLError, ValueError) as e:
            if item.get("origen")=="referencia_editorial":
                # Solo URL pública de lista fija; no imprimir cuerpo HTTP ni secretos.
                msg=str(e)
                if msg.startswith("PF-147:"):
                    raise RuntimeError(msg) from None
                raise RuntimeError("PF-147: descarga o lectura de referencia "+str(i)+" fallida ("+type(e).__name__+")") from None
            # Fallar cerrado: si hay configuración de imagen, no usar de
            # modo silencioso una foto inválida o sin licencia.
            raise RuntimeError("No se pudo validar una imagen declarada autorizada") from None
    print("Visuales autorizados verificados:", len(recursos), flush=True)
    return recursos


def creditos_para_descripcion(tema_id):
    return list(dict.fromkeys(
        (f"{x['credito']} — {x['fuente_publica']}" + (f" — {x['licencia_url']} (recorte, escala y montaje editorial)" if x.get("licencia_url") else "") + (" — "+x["nota"] if x.get("nota") else "") + ("\n"+x["licencia_texto"] if x.get("licencia_texto") else "")) for x in catalogo(tema_id)
    ))


def escena_con_foto(escena, formato, foto, credito, destino):
    """Foto casi a pantalla completa con rótulo muy breve (no muro de texto).

    El zoom/paneo se aplica después por FFmpeg, sobre la escena entera.
    Nunca reutiliza material descargado de redes sin autorización.
    """
    from generar_short import fuente, partir_lineas

    w, h = (720, 1280) if formato == "short" else (1280, 720)
    with Image.open(foto) as original:
        rgb=original.convert("RGB")
        fondo = ImageOps.fit(rgb, (w,h), method=Image.Resampling.LANCZOS)
        if formato=="short" and os.getenv("PF160_ENCUADRE_COMPLETO")=="1":
            from PIL import ImageFilter,ImageEnhance
            fondo=ImageEnhance.Brightness(fondo.filter(ImageFilter.GaussianBlur(25))).enhance(.58)
            foto_completa=ImageOps.contain(rgb,(w-32,int(h*.69)),method=Image.Resampling.LANCZOS)
            fondo.paste(foto_completa,((w-foto_completa.width)//2, int(h*.11)+(int(h*.69)-foto_completa.height)//2))
    capa = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.rounded_rectangle(
        (24, 20, w - 24, 84), radius=14, fill=(4, 12, 25, 183)
    )
    d.text((48, 37), "PÍXEL FEROZ", font=fuente(26, True),
           fill=(68, 240, 219))

    # Foto visible en aproximadamente 80 % del fotograma.
    y0 = int(h * (0.79 if formato == "largo" else 0.82))
    d.rounded_rectangle(
        (25, y0, w - 25, h - 43),
        radius=18, fill=(2, 11, 24, 198),
        outline=(56, 220, 215, 145), width=2,
    )
    texto = " ".join(escena["texto"].split()[:12])
    for tam in range(37 if formato == "largo" else 33, 21, -2):
        f = fuente(tam, True)
        lineas = partir_lineas(d, texto, f, w - 110)
        if len(lineas) <= 2:
            break
    for i, linea in enumerate(lineas[:2]):
        d.text((50, y0 + 15 + i * int(tam * 1.2)),
               linea, font=f, fill=(248, 251, 254))
    d.text((28, h - 28), "Imagen: " + credito[:58],
           font=fuente(14), fill=(237, 237, 237))
    final = Image.alpha_composite(fondo.convert("RGBA"), capa).convert("RGB")
    destino.parent.mkdir(parents=True, exist_ok=True)
    final.save(destino)
