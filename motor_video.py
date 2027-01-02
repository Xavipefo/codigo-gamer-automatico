#!/usr/bin/env python3
"""Motor: narración Gemini/Azure/Qwen local y gráficos originales.

Sin clips autorizados, mantiene tarjetas propias con un suave movimiento.
La subida sigue siendo exclusivamente privada para revisión humana.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from contextlib import nullcontext

from PIL import Image, ImageDraw, ImageFont

from generar_short import tarjeta_escena, fuente, partir_lineas
from voz_produccion import NarradorGemini, estimar_consumo
from voz_gemini_castellano import TTSRateLimitError, TTSDailyQuotaError
from video_material import descargar_clip, descargar_clips, overlay_clips
from visuales_autorizados import descargar_imagenes, escena_con_foto
from visuales_originales import crear_banco_original
from graficos_gaming import tarjeta_gaming
from rockstar_media import elegir_imagenes, BASE as ROCKSTAR_BASE
from revision_visual import exportar_revision, anadir_fuente_descripcion
from rockstar_clips import cargar as cargar_clips_rockstar
from montaje_rockstar import elegir_tomas, rotulo_editorial, crear_preview, renderizar
from ritmo_shorts_rockstar import (
    FOTOS_POR_BLOQUE, compactar_pausas_wav, contextos_visuales,
    preparar_tomas, renderizar_short,
)

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "salida"
VOZ = BASE / "voz"
RES_WIDE = (1280, 720)
RES_SHORT = (720, 1280)


def comando(args, **kwargs):
    subprocess.run(args, check=True, timeout=900, **kwargs)


def fragmentar(texto, max_palabras):
    """Divide en bloques EQUILIBRADOS: nunca deja una cola de una palabra.

    Ejemplo: 101 palabras y límite 50 -> 34, 34 y 33 palabras,
    no 50, 50 y 1. Mantiene exactamente el orden y el contenido.
    """
    palabras = texto.split()
    if not palabras:
        return []
    # Respetar también el máximo de caracteres de la API de Gemini TTS.
    piezas = max(
        1,
        math.ceil(len(palabras) / max_palabras),
        math.ceil(len(" ".join(palabras)) / 1300),
    )
    while piezas <= len(palabras):
        base, resto = divmod(len(palabras), piezas)
        grupos = []
        inicio = 0
        for indice in range(piezas):
            longitud = base + (1 if indice < resto else 0)
            grupos.append(" ".join(palabras[inicio:inicio + longitud]))
            inicio += longitud
        if all(10 <= len(x) <= 1400 for x in grupos):
            return grupos
        # Solo aumenta si hay bloques demasiado largos; aumentar el
        # número de partes no resolvería un bloque demasiado corto.
        if any(len(x) < 10 for x in grupos):
            break
        piezas += 1
    raise ValueError(
        "No se puede dividir el texto en fragmentos TTS de entre "
        "10 y 1400 caracteres sin perder palabras"
    )


def adaptar_escenas(plan):
    formato = plan["formato"]
    if formato not in ("short", "largo"):
        raise ValueError("Formato desconocido")
    # Menos peticiones con bloques equilibrados de hasta 100 palabras.
    # Antes un reportaje requería ~40 peticiones y alcanzaba HTTP 429.
    from editorial_pf157 import activo as editorial_activo
    limite = (42 if editorial_activo(plan.get("tema_id")) else 100) if formato == "largo" else 18
    salida = []
    for esc in plan["escenas"]:
        for trozo in fragmentar(esc["texto"], limite):
            if trozo:
                salida.append({"tipo": esc["tipo"], "texto": trozo})
    if not salida or len(salida) > 95:
        raise ValueError("Demasiadas escenas o contenido vacío")
    return salida



def resumen_visual(escena, formato):
    """Acorta solo el rótulo, no el guion hablado ni las fuentes.

    En los largos Gemini lee el texto entero en una petición por bloque.
    No tendría sentido mostrar 100 palabras simultáneamente en una tarjeta.
    """
    palabras = escena["texto"].strip().split()
    limite = 22 if formato == "largo" else 30
    texto = " ".join(palabras[:limite])
    if len(palabras) > limite:
        texto = texto.rstrip(".,;:") + "…"
    return {"tipo": escena["tipo"], "texto": texto}



def seleccionar_medio(indice, tipo, cuantos_clips, cuantas_fotos):
    """Selecciona clips/imágenes antes de textos, alternándolos.

    Un cierre editorial puede conservar su tarjeta final. Ante medios
    autorizados, la mayoría de las escenas prioriza su presencia real.
    No afirma que un vídeo o imagen sea gameplay auténtico.
    """
    if tipo == "cierre":
        return "tarjeta"
    if cuantos_clips and cuantas_fotos:
        return "clip" if indice % 5 in (0, 2, 4) else "foto"
    if cuantos_clips:
        return "tarjeta" if indice % 5 == 4 else "clip"
    if cuantas_fotos:
        return "tarjeta" if indice % 6 == 5 else "foto"
    return "tarjeta"


def rotulo_breve(escena):
    """Rótulo mínimo solo para material real; narración intacta."""
    palabras = escena["texto"].split()
    # Evitar el bloque de texto que ocultaba los fotogramas oficiales.
    # El audio mantiene intacto el guion completo.
    frase = " ".join(palabras[:7]).strip()
    if len(palabras) > 7:
        frase = frase.rstrip(",.;:") + "…"
    return {"tipo": escena["tipo"], "texto": frase}

def imagen_horizontal(escena, i, total, titulo, ruta):
    w,h=RES_WIDE
    img=Image.new("RGB", (w,h), (8,15,29))
    d=ImageDraw.Draw(img)
    for y in range(h):
        a=y/h
        d.line((0,y,w,y), fill=(int(7+9*a),int(13+12*a),int(28+16*a)))
    d.rounded_rectangle((55,48,w-55,116), radius=18, fill=(23,46,64))
    d.text((82,65), "PÍXEL FEROZ", font=fuente(28,True), fill=(58,236,223))
    d.text((76,158), "ANÁLISIS DE VIDEOJUEGOS",font=fuente(25),fill=(255,102,171))
    d.rounded_rectangle((65,228,w-65,585), radius=30,fill=(20,31,52))
    texto=escena["texto"]
    for tam in range(52,27,-2):
        f=fuente(tam,True)
        lineas=partir_lineas(d,texto,f,w-175)
        paso=int(tam*1.35)
        if len(lineas)*paso <= 300:
            break
    if len(lineas)*paso>300:
        raise ValueError("Escena demasiado larga para gráfico")
    y=407-len(lineas)*paso/2
    for linea in lineas:
        d.text((91,int(y)),linea,font=f,fill=(247,250,255))
        y+=paso
    d.text((78,615),titulo[:64],font=fuente(24),fill=(181,208,227))
    d.text((78,663),f"{i+1:02d} / {total:02d}   •   Fuentes en la descripción",
           font=fuente(18),fill=(95,174,186))
    img.save(ruta)


def crear_miniatura(titulo, formato, ruta, plan=None, foto_validada=None):
    """Miniatura con foto oficial GTA VI si está disponible y acentos neón.

    La ausencia del banco no se disfraza con una foto falsa: fondo original.
    """
    from portadas_gta_neon import crear_portada_gta
    return crear_portada_gta(plan or {}, titulo, formato, ruta, foto_validada=foto_validada)



def validar_clip_checkpoint(clip, duracion, formato):
    """Evita reutilizar archivos truncados cuando una producción se reanuda."""
    try:
        salida = subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format",
             "-of", "json", str(clip)],
            check=True, capture_output=True, text=True, timeout=25,
        )
        info = json.loads(salida.stdout)
        streams = info.get("streams", [])
        video = next((x for x in streams if x.get("codec_type") == "video"), {})
        audio = next((x for x in streams if x.get("codec_type") == "audio"), {})
        ancho, alto = RES_SHORT if formato == "short" else RES_WIDE
        duracion_real = float(info.get("format", {}).get("duration", 0))
        return (
            clip.stat().st_size > 5000
            and video.get("codec_name") == "h264"
            and audio.get("codec_name") == "aac"
            and (video.get("width"), video.get("height")) == (ancho, alto)
            and abs(duracion_real - duracion) <= 0.5
        )
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return False


def narrar_cierre_short(narrador, texto, audio, fps=20):
    """PF-106: reintentar únicamente el cierre TTS que excede ocho segundos.

    No recortar palabras, acelerar de forma extrema ni relajar PF-42.
    El WAV final conserva el texto exacto y los fotogramas se calculan
    a partir de su duración real, incluido el margen de 0,22 s.
    """
    for intento in range(1, 4):
        narrador.narrar(texto, audio)
        duracion = compactar_pausas_wav(audio)
        frames = max(1, int(math.ceil((duracion + 0.22) * fps)))
        if 0 < duracion and frames <= 8 * fps:
            return duracion
        print(f"PF-106: cierre TTS de {duracion:.2f} s fuera de límite "
              f"(intento {intento}/3); regenerar solo cierre.", flush=True)
        Path(audio).unlink(missing_ok=True)
    raise RuntimeError("PF-106: cierre TTS inválido tras tres intentos; no subir")


def narrar_bloque_short(narrador, texto, audio, fotos, fps=20):
    """Recupera TTS anómalo sin truncar voz ni relajar el ritmo visual."""
    from ritmo_shorts_rockstar import MAX_PLANO_FRAMES
    if fotos < 1:
        raise ValueError("Bloque sin imágenes reservadas")
    # Una locución de pocas palabras no debe durar decenas de segundos.
    # El límite visual sigue siendo absoluto y cuenta el margen final.
    limite = min(fotos * MAX_PLANO_FRAMES / fps,
                 max(8.0, len(texto.split()) / 1.2 + 2.0))
    for intento in range(1, 4):
        narrador.narrar(texto, audio)
        duracion = compactar_pausas_wav(audio)
        frames = max(1, math.ceil((duracion + 0.22) * fps))
        if 0 < duracion and frames <= math.floor(limite * fps):
            return duracion
        print(f"PF-113: bloque TTS anómalo de {duracion:.2f} s "
              f"(límite {limite:.2f}, intento {intento}/3); regenerar solo bloque.",
              flush=True)
        Path(audio).unlink(missing_ok=True)
    raise RuntimeError("PF-113: bloque TTS inválido tras tres intentos; no subir")


def montar(plan, guion):
    """Crea escenas MP4 sincronizadas individualmente y las concatena.

    Cada escena tiene su propio audio, con un breve silencio final. A diferencia
    del montaje anterior, no aproxima duraciones a partir de número de palabras.
    """
    if plan.get("estado") != "BORRADOR_PENDIENTE_REVISION":
        raise ValueError("Borrador editorial inválido")
    if plan.get("publicacion_automatica") is not False:
        raise ValueError("No se permite publicación automática")
    formato = plan.get("formato")
    if formato not in ("short", "largo"):
        raise ValueError("Formato desconocido")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg y FFprobe son obligatorios")

    escenas = adaptar_escenas(plan)
    reconstruido = " ".join(escena["texto"] for escena in escenas)
    if re.sub(r"\s+", " ", guion).strip() != reconstruido.strip():
        raise ValueError("El guion y el orden de las escenas no coinciden")

    estimar_consumo(escenas, formato)
    proveedor = os.environ.get("PF_TTS_PROVIDER", "").strip().lower()
    if not proveedor:
        configuracion = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
        if configuracion.get("motor_voz") == "qwen3-tts-0.6b":
            proveedor = "qwen"
    if proveedor == "qwen":
        from voz_qwen_produccion import NarradorQwen
        narrador = NarradorQwen(formato, plan)
    else:
        narrador = NarradorGemini(formato, plan)
    SALIDA.mkdir(parents=True, exist_ok=True)
    fps = 20
    duracion_total = 0.0
    # Checkpoint SOLO en el disco del runner de esta ejecución de GitHub.
    # No se publica como artifact ni se sincroniza con repositorios públicos.
    if formato == "largo":
        huella = plan.get("huella_guion", "")
        if not re.fullmatch(r"[0-9a-f]{64}", huella):
            raise ValueError("Huella del guion largo inválida")
        carpeta = (Path(tempfile.gettempdir()) / (
            "pixel_feroz_render_" + huella[:20] + "_" + narrador.voz.lower()
        ))
        contexto = nullcontext(str(carpeta))
    else:
        contexto = tempfile.TemporaryDirectory(prefix="pixel_feroz_render_")
    with contexto as temporal:
        directorio = Path(temporal)
        directorio.mkdir(parents=True, exist_ok=True)
        banco_real_pf127 = os.getenv("PF127_BANCO_REAL")=="1" and plan["tema_id"].startswith("pf-nav26-")
        if banco_real_pf127 and os.getenv("PF124_BANCO_VALIDADO")=="1":
            from clips_multijuego_pf132 import cargar as cargar_clips_pf132
            from banco_preflight_pf124 import raiz
            clips_autorizados=cargar_clips_pf132(plan,raiz()/"clips")
        else:
            if os.getenv("PF_ENERO_CLIPS_VALIDADOS"):
                from auditar_clips_enero_v2 import cargar
                clips_autorizados=cargar(plan["tema_id"],os.environ["PF_ENERO_CLIPS_VALIDADOS"])
            else:
                clips_autorizados = descargar_clips(plan["tema_id"], directorio / "clips_autorizados")
        from referencias_enero_privado import activo as documental_activo
        documental_enero=documental_activo(plan["tema_id"])
        imagenes_autorizadas = []
        originales_preflight = False
        from politica_visual_pf import modo_rockstar as modo_preflight
        if os.getenv("PF124_BANCO_VALIDADO")=="1" and not modo_preflight(plan["tema_id"],os.environ.get("PF_ROCKSTAR_MEDIA")) and not plan["tema_id"].startswith("historia-gtavi-"):
            from banco_preflight_pf124 import cargar,raiz
            imagenes_autorizadas,originales_preflight=cargar(plan,raiz())
        else:
            imagenes_autorizadas = descargar_imagenes(plan["tema_id"],directorio / "imagenes_autorizadas")
        # Capturas oficiales, por escena, solo cuando se solicita este modo.
        # Descargar/verificar el banco ANTES de comenzar la voz para evitar
        # consumir minutos y producir únicamente tarjetas.
        from politica_visual_pf import modo_rockstar
        usa_rockstar = modo_rockstar(
            plan["tema_id"], os.environ.get("PF_ROCKSTAR_MEDIA")
        )
        fotos_rockstar = []
        revision_escenas = []
        usa_clips_rockstar = False
        if usa_rockstar:
            escenas_elegir = (
                [escena for escena in escenas for _ in range(12)]
                if formato == "largo"
                else contextos_visuales(escenas)
            )
            fotos_rockstar = elegir_imagenes(plan, escenas_elegir)
            imagenes_autorizadas = [
                (foto, credito) for foto, credito, _ in fotos_rockstar
            ]
            if len(imagenes_autorizadas) < len(escenas):
                raise RuntimeError("El banco oficial no cubre las escenas del vídeo")
            if formato == "largo" and os.environ.get("PF_ROCKSTAR_CLIPS") == "1":
                oficiales = cargar_clips_rockstar()
                if oficiales and not clips_autorizados:
                    clips_autorizados = oficiales
                    usa_clips_rockstar = True
            print("Capturas oficiales disponibles:",len(imagenes_autorizadas),
                  "| clips oficiales:",len(clips_autorizados),flush=True)
        # PF-119: ilustraciones específicas para noticias sin imágenes autorizadas.
        # No afectan a GTA ni a la historia, ni simulan capturas del juego.
        visual_nav26 = originales_preflight
        if not usa_rockstar and not imagenes_autorizadas and plan["tema_id"].startswith("pf-nav26-"):
            from visuales_navidad_pf119 import crear
            imagenes_autorizadas = crear(plan["tema_id"], directorio / "ilustraciones_nav26", formato, len(escenas), escenas=escenas)
            visual_nav26 = bool(imagenes_autorizadas)
        from franquicias_pf126 import exige_capturas, franquicia
        banco_real_pf127 = os.getenv("PF127_BANCO_REAL")=="1" and plan["tema_id"].startswith("pf-nav26-")
        capturas_obligatorias = exige_capturas(plan["tema_id"]) or banco_real_pf127
        fichas_pf127 = []
        usadas_pf127 = []
        if banco_real_pf127:
            from visuales_autorizados import catalogo
            from banco_multimedia_pf127 import exigir_cobertura, elegir_indice
            fichas_pf127 = catalogo(plan["tema_id"])
            exigir_cobertura(plan["tema_id"],fichas_pf127)
            if len(fichas_pf127)!=len(imagenes_autorizadas):
                raise RuntimeError("PF-127: fichas y banco visual no coinciden")
        if capturas_obligatorias:
            if visual_nav26 or len(imagenes_autorizadas)<3:
                raise RuntimeError("PF-126: banco de capturas reales insuficiente")
            # Solo los clips con manifiesto semántico PF-132 participan en el montaje.
            if not banco_real_pf127 or os.getenv("PF124_BANCO_VALIDADO")!="1":
                clips_autorizados = []
        clips_usados_pf132=[]
        # Si el modo oficial está apagado, conservar el motor anterior.
        if not imagenes_autorizadas and formato == "largo":
            imagenes_autorizadas = crear_banco_original(
                plan["tema_id"], directorio / "ilustraciones_originales"
            )
            print("Modo largo: ilustraciones editoriales originales, no gameplay.", flush=True)
        elif not imagenes_autorizadas:
            print("Short gaming-news: gráficos editoriales; no se simula gameplay.", flush=True)
        clips = []
        planos_pf41 = []
        cierre_pf41 = 0.0
        visuales_usados = {"clip": 0, "foto": 0, "tarjeta": 0}
        if documental_enero:
            from nudenet import NudeDetector
            from analizar_seguridad_multimedia import analizar as analizar_escena
            from filtrar_banco_rockstar_v2 import hallazgos
            detector_documental=NudeDetector()
            fotos_bloqueadas=set()
        for indice, escena in enumerate(escenas):
            audio = directorio / f"audio_{indice:03}.wav"
            if formato == "short" and usa_rockstar and escena["tipo"] == "cierre":
                duracion_audio = narrar_cierre_short(narrador, escena["texto"], audio, fps)
            elif formato == "short" and usa_rockstar:
                fotos_reservadas = fotos_rockstar[
                    indice * FOTOS_POR_BLOQUE:(indice + 1) * FOTOS_POR_BLOQUE]
                duracion_audio = narrar_bloque_short(
                    narrador, escena["texto"], audio, len(fotos_reservadas), fps)
            else:
                duracion_audio = narrador.narrar(escena["texto"], audio)
                if formato == "short":
                    # Quita solo silencios largos conservando las palabras.
                    duracion_audio = compactar_pausas_wav(audio)
            # Exactamente un número entero de fotogramas por escena.
            fotogramas = max(1, int(math.ceil((duracion_audio + 0.22) * fps)))
            duracion_escena = fotogramas / fps
            if usa_rockstar and formato == "short" and escena["tipo"] != "cierre":
                # PF-41: 2-4 segundos por imagen, sin generar más audios.
                fotos_escena = fotos_rockstar[
                    indice * FOTOS_POR_BLOQUE:
                    (indice + 1) * FOTOS_POR_BLOQUE
                ]
                tomas = preparar_tomas(
                    fotos_escena, escena, fotogramas, directorio, indice
                )
                for toma in tomas:
                    revision_escenas.append({
                        "pantalla": toma["archivo"],
                        "medio": "foto",
                        "foto": toma["foto"],
                        "credito": toma["credito"],
                        "titulo": toma["titulo"],
                    })
                    planos_pf41.append({
                        "indice_bloque": indice,
                        "segundos": round(toma["fotogramas"] / fps, 3),
                        "medio": "foto",
                        "titulo": toma["titulo"],
                        "fuente_foto": Path(toma["foto"]).name,
                    })
                clip_escena = directorio / f"clip_{indice:03}.mp4"
                renderizar_short(tomas, audio, clip_escena, comando)
                visuales_usados["foto"] += len(tomas)
                clips.append(clip_escena)
                duracion_total += duracion_escena
                continue
            if usa_rockstar and formato == "largo":
                # Una narración de 30–50 s no mantiene una foto estática:
                # se divide en subplanos de hasta siete segundos sin
                # multiplicar peticiones TTS ni alterar el audio generado.
                fotos_escena = fotos_rockstar[indice*12:(indice+1)*12]
                tomas = elegir_tomas(fotos_escena, clips_autorizados,
                                    fotogramas, indice)
                capa = rotulo_editorial(
                    escena, directorio / f"rotulo_{indice:03}.png"
                )
                clip_escena = directorio / f"clip_{indice:03}.mp4"
                for j, toma in enumerate(tomas):
                    previo = crear_preview(
                        toma, capa, directorio / f"previo_{indice:03}_{j:02}.jpg"
                    )
                    revision_escenas.append({
                        "pantalla": previo,
                        "medio": toma["tipo"],
                        "foto": toma["ruta"] if toma["tipo"] == "foto" else None,
                        "credito": toma["credito"],
                        "titulo": toma["titulo"]
                    })
                    visuales_usados[toma["tipo"]] += 1
                if not (
                    clip_escena.is_file() and validar_clip_checkpoint(
                        clip_escena, duracion_escena, formato
                    )
                ):
                    renderizar(tomas, capa, audio, clip_escena, comando)
                clips.append(clip_escena)
                duracion_total += duracion_escena
                continue
            if banco_real_pf127:
                from montaje_multijuego_pf130 import preparar as preparar_pf130, renderizar as renderizar_pf130
                tomas=preparar_pf130(plan["tema_id"],escena,formato,fotogramas,fps,imagenes_autorizadas,fichas_pf127,usadas_pf127,directorio,indice,duracion_total,clips_autorizados,clips_usados_pf132)
                revision_escenas.extend(tomas)
                clip_escena=directorio / f"clip_{indice:03}.mp4"
                # Reconstruir planos si cambian imágenes o etiquetas: nunca reutilizar un MP4 antiguo por duración.
                renderizar_pf130(tomas,audio,clip_escena,formato,fps,comando)
                for toma in tomas:
                    visuales_usados[toma["medio"]]+=1
                clips.append(clip_escena)
                duracion_total+=duracion_escena
                continue
            medio = seleccionar_medio(
                indice, escena["tipo"],
                len(clips_autorizados), len(imagenes_autorizadas)
            )
            from editorial_pf157 import activo as editorial_activo
            if capturas_obligatorias or editorial_activo(plan["tema_id"]):
                medio = "foto"
            if visual_nav26 and medio == "tarjeta" and escena["tipo"] != "cierre":
                medio = "foto"
            if usa_rockstar:
                # El cierre puede dividirse en varias frases por el TTS:
                # reservar UNA ÚNICA tarjeta para la última escena del Short.
                if indice == len(escenas) - 1:
                    medio = "tarjeta"
                elif medio == "tarjeta":
                    medio = "foto"
            if documental_enero:
                # Una grabación de la fuente, no un clip de juego inventado.
                medio="clip" if indice==1 else "foto"
            visuales_usados[medio] += 1
            if formato == "short" and usa_rockstar and escena["tipo"] == "cierre":
                cierre_pf41 += duracion_escena
            usa_material = medio == "clip"
            escena_visible = (
                rotulo_breve(escena) if medio != "tarjeta"
                else resumen_visual(escena, formato)
            )
            imagen = directorio / f"escena_{indice:03}.png"
            if medio == "clip":
                # Alternar distintos clips del tema; nunca utilizar su audio.
                recurso_clip = clips_autorizados[
                    (indice // 2) % len(clips_autorizados)
                ]
                overlay_clips(
                    escena_visible, plan["titulo_propuesto"], formato,
                    imagen, credito=recurso_clip["credito"]
                )
            elif medio == "foto":
                if usa_rockstar:
                    foto, credito, titulo_foto = fotos_rockstar[indice]
                else:
                    if banco_real_pf127:
                        elegido=elegir_indice(fichas_pf127,escena["texto"],usadas_pf127,plan["tema_id"])
                        usadas_pf127.append(elegido)
                    else:
                        elegido=(indice if (visual_nav26 or documental_enero) else indice // 2) % len(imagenes_autorizadas)
                    foto, credito = imagenes_autorizadas[elegido]
                    titulo_foto = foto.stem
                escena_con_foto(escena_visible, formato, foto, credito, imagen)
            elif formato == "short":
                tarjeta_gaming(
                    escena_visible, indice, len(escenas),
                    plan["titulo_propuesto"], imagen
                )
            else:
                imagen_horizontal(
                    escena_visible, indice, len(escenas),
                    plan["titulo_propuesto"], imagen
                )

            if usa_rockstar or plan["tema_id"].startswith("pf-nav26-"):
                revision_escenas.append({
                    "pantalla": imagen,
                    "segundo": duracion_total + duracion_escena / 2,
                    "medio": medio,
                    "foto": foto if medio == "foto" else None,
                    "credito": credito if medio == "foto" else "",
                    "titulo": titulo_foto if medio == "foto" else ""
                })
            clip = directorio / f"clip_{indice:03}.mp4"
            if clip.is_file() and validar_clip_checkpoint(
                clip, duracion_escena, formato
            ):
                print(
                    "Reutilizando escena MP4 validada:", clip.name, flush=True
                )
                clips.append(clip)
                duracion_total += duracion_escena
                continue
            audio_filtro = (
                "aresample=48000,apad,"
                f"atrim=duration={duracion_escena:.6f},"
                "asetpts=N/SR/TB"
            )
            w, h = RES_SHORT if formato == "short" else RES_WIDE
            if usa_material:
                # El clip se carga SIN su audio: narración propia en español.
                # Solo se reutilizan materiales descargados con derechos
                # confirmados explícitamente para el tema actual.
                comando_video = [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-stream_loop", "-1", "-i", str(recurso_clip["ruta"]),
                    "-loop", "1", "-framerate", str(fps), "-i", str(imagen),
                    "-i", str(audio),
                    "-filter_complex",
                    (
                        f"[0:v]fps={fps},"
                        f"scale={w}:{h}:force_original_aspect_ratio=increase,"
                        f"crop={w}:{h},setsar=1,format=yuv420p[base];"
                        "[base][1:v]overlay=0:0:shortest=0[v]"
                    ),
                    "-map", "[v]", "-map", "2:a:0"
                ]
            else:
                # Animación original con movimiento suave: no una imagen
                # completamente inmóvil durante cada escena.
                comando_video = [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-loop", "1", "-framerate", str(fps),
                    "-i", str(imagen),
                    "-i", str(audio),
                    "-filter_complex",
                    (
                        f"[0:v]zoompan=z='min(zoom+0.00035,1.055)':"
                        f"x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':"
                        f"d=1:s={w}x{h}:fps={fps}[v]"
                    ),
                    "-map", "[v]", "-map", "1:a:0"
                ]
            parametros_finales = [
                "-af", audio_filtro,
                "-frames:v", str(fotogramas),
                "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "23", "-pix_fmt", "yuv420p",
                "-r", str(fps),
                "-c:a", "aac", "-ar", "48000", "-ac", "1",
                "-b:a", "128k",
                "-t", f"{duracion_escena:.6f}",
                str(clip)
            ]
            comando(comando_video + parametros_finales)
            if documental_enero:
                r=analizar_escena(clip,detector_documental)
                if r["hallazgos"]:
                    print("Escena documental bloqueada:",indice,"hallazgos",len(r["hallazgos"]),flush=True)
                    if medio=="clip":
                        raise RuntimeError("Clip documental compuesto no supera el detector; no se autoriza el MP4")
                    fotos_bloqueadas.add(str(foto))
                    for alternativa,credito_alt in imagenes_autorizadas:
                        if str(alternativa) in fotos_bloqueadas:continue
                        escena_con_foto(escena_visible,formato,alternativa,credito_alt,imagen)
                        if hallazgos(detector_documental,imagen):
                            fotos_bloqueadas.add(str(alternativa));continue
                        comando(comando_video+parametros_finales)
                        r=analizar_escena(clip,detector_documental)
                        if not r["hallazgos"] and r["fotogramas_analizados"]>0:
                            print("Escena reparada con otra imagen auditada, audio intacto:",indice,flush=True)
                            break
                        fotos_bloqueadas.add(str(alternativa))
                    else:raise RuntimeError("No hay sustitución segura del tema")
                if r["fotogramas_analizados"]<=0 or r["hallazgos"]:
                    raise RuntimeError("Escena no validada")
            if clip.stat().st_size < 1000:
                raise RuntimeError(f"El fragmento {indice} no se generó")
            clips.append(clip)
            duracion_total += duracion_escena

        lista = directorio / "clips.txt"
        lista.write_text(
            "".join(f"file '{archivo.name}'\n" for archivo in clips),
            encoding="utf-8"
        )
        salida = SALIDA / (
            "pixel_feroz_short.mp4" if formato == "short"
            else "pixel_feroz_largo.mp4"
        )
        # Los fragmentos comparten FPS, codec, tamaño y formato de audio.
        # No es necesario recodificar el montaje final.
        comando([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(lista),
            "-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
            "-movflags", "+faststart", str(salida)
        ])
        if salida.stat().st_size < 20_000:
            raise RuntimeError("MP4 vacío o incompleto")
        if formato == "short" and usa_rockstar:
            if not planos_pf41 or planos_pf41[0]["medio"] != "foto":
                raise RuntimeError("PF-41: falta captura oficial en el inicio")
            informe_pf41 = {
                "version": "PF-41",
                "tema_id": plan["tema_id"],
                "formato": "short",
                "duracion_segundos": round(duracion_total, 3),
                "duracion_cierre_segundos": round(cierre_pf41, 3),
                "primer_plano": planos_pf41[0]["medio"],
                "numero_planos": len(planos_pf41),
                "plano_maximo_segundos": max(
                    t["segundos"] for t in planos_pf41
                ),
                "planos": planos_pf41,
                "narrador": narrador.voz_real,
                "repeticiones_tts_adicionales": 0,
                "aviso": "Requiere comprobación editorial de relación imagen-guion",
            }
            (SALIDA / "informe_ritmo_pf41.json").write_text(
                json.dumps(informe_pf41, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8"
            )

        argumentos_portada = {"plan": plan}
        if not usa_rockstar and imagenes_autorizadas:
            if banco_real_pf127:
                portada_indice=elegir_indice(fichas_pf127,plan["titulo_propuesto"],[],plan["tema_id"])
                argumentos_portada["foto_validada"] = imagenes_autorizadas[portada_indice][0]
            else:
                argumentos_portada["foto_validada"] = imagenes_autorizadas[0][0]
        crear_miniatura(plan.get("texto_miniatura", plan["titulo_propuesto"]),
                        formato, SALIDA / "miniatura.jpg", **argumentos_portada)
        if documental_enero and hallazgos(detector_documental,SALIDA/"miniatura.jpg"):
            for alternativa,_ in imagenes_autorizadas:
                if str(alternativa) in fotos_bloqueadas:continue
                crear_miniatura(plan.get("texto_miniatura",plan["titulo_propuesto"]),formato,SALIDA/"miniatura.jpg",plan=plan,foto_validada=alternativa)
                if not hallazgos(detector_documental,SALIDA/"miniatura.jpg"):break
            else:raise RuntimeError("No hay miniatura segura del tema")
        if plan["tema_id"].startswith("pf-nav26-") and not usa_rockstar:
            from banco_preflight_pf124 import clave
            informe={"tema":plan["tema_id"],"franquicia":franquicia(plan["tema_id"]),
                     "banco_pf127":banco_real_pf127,"recursos_utilizados":len(set(usadas_pf127)),
                     "revision_semantica_pendiente":True,
                     "plan_sha":clave(plan),"capturas_reales":capturas_obligatorias and not plan["tema_id"].endswith("-pf147-piloto"),
                     "referencias_editoriales":plan["tema_id"].endswith("-pf147-piloto"),
                     "fotos":visuales_usados["foto"],"clips":visuales_usados["clip"],"tarjetas":visuales_usados["tarjeta"],
                     "miniatura_mismo_banco":bool(imagenes_autorizadas),"revision_humana_pendiente":True}
            if plan["tema_id"]=="pf-nav26-fortnite-infinite-armas-variedad-pf154-revision":
                if len(set(usadas_pf127))<8:
                    raise RuntimeError("PF-161: el MP4 no usa ocho imágenes diferentes")
                print("PF-161 imágenes distintas usadas:",len(set(usadas_pf127)),flush=True)
            if plan["tema_id"]=="pf-nav26-ps-wrapup-pf154-revision" and os.getenv("PF167_WRAPUP_MANUAL")=="1":
                if len(set(usadas_pf127))<6:raise RuntimeError("PF-167: el MP4 no usa seis pantallas diferentes")
                print("PF-167 pantallas distintas usadas:",len(set(usadas_pf127)),flush=True)
            if os.getenv("PF169_CURADO")=="1":
                from preparar_lote_pf169 import config
                c=config().get(plan["tema_id"])
                if c and len(set(usadas_pf127))<c["minimo"]:
                    raise RuntimeError("PF-169: el MP4 no alcanza el mínimo de imágenes diferentes")
                if c:print("PF169_IMAGENES_USADAS",len(set(usadas_pf127)),flush=True)
            if capturas_obligatorias:
                from auditoria_pf126 import comprobar_mp4
                informe["fotogramas_mp4"]=comprobar_mp4(salida, revision_escenas)
            if banco_real_pf127 and os.getenv("PF131_AUDITORIA")=="1":
                from auditoria_semantica_pf131 import final
                final(plan,salida,revision_escenas,[SALIDA/"miniatura.jpg"],SALIDA/"informe_pf131.json")
                informe["revision_semantica_pendiente"]=False
            from editorial_pf157 import activo as editorial_activo, verificar_montaje
            if editorial_activo(plan["tema_id"]):
                verificar_montaje(plan,salida,revision_escenas,SALIDA/"miniatura.jpg",SALIDA/"informe_pf157.json")
                informe["modo_editorial_no_gameplay"]=True
            (SALIDA/"informe_pf126.json").write_text(json.dumps(informe,ensure_ascii=False),encoding="utf-8")
            if capturas_obligatorias and (not informe["miniatura_mismo_banco"] or informe["tarjetas"] or not informe["fotos"]):
                raise RuntimeError("PF-126: montaje sin cobertura real suficiente")
        if usa_rockstar:
            if (formato == "short" and revision_escenas
                    and revision_escenas[0]["medio"] != "foto"):
                raise RuntimeError(
                    "PF-41: el primer fotograma no muestra una captura oficial"
                )
            if sum(x["medio"] in ("foto", "clip") for x in revision_escenas) < max(
                1, len(revision_escenas)-1
            ):
                raise RuntimeError("Control visual: demasiadas tarjetas, no subir")
            exportar_revision(SALIDA, revision_escenas, catalogo=True)
            anadir_fuente_descripcion(
                SALIDA / "descripcion.txt",
                incluir_clips=any(x["medio"] == "clip" for x in revision_escenas)
            )
            print("Créditos oficiales añadidos a la descripción.",flush=True)
        if documental_enero:
            from referencias_enero_privado import manifest as documental_manifest
            d= documental_manifest(plan["tema_id"])
            if not visuales_usados["clip"] or visuales_usados["foto"]<2 or visuales_usados["tarjeta"]:
                raise RuntimeError("El montaje documental debe utilizar fotos reales y la grabación de la fuente")
            des=SALIDA/"descripcion.txt"
            fuentes=list(dict.fromkeys(x["credito"]+" — "+x["fuente_publica"] for x in d["imagenes"]+d["clips"]))
            with des.open("a",encoding="utf-8") as f:
                f.write("\n\nReferencias de actualidad (revisión privada; no se presenta como gameplay propio):\n"+"\n".join(fuentes)+"\n")
            (SALIDA/"informe_documental_enero.json").write_text(json.dumps({"tema":plan["tema_id"],"imagenes":len(d["imagenes"]),"planos":visuales_usados,"clip":d["tipo_clip"],"derechos_confirmados":False,"video_sha256":hashlib.sha256(salida.read_bytes()).hexdigest()},ensure_ascii=False),encoding="utf-8")
        print("Archivo:", salida, flush=True)
        print("Clips autorizados disponibles:", len(clips_autorizados), flush=True)
        print("Imágenes disponibles (origen comprobado):", len(imagenes_autorizadas), flush=True)
        print("Escenas por tipo visual:", visuales_usados, flush=True)
        print("Motor de voz:", narrador.proveedor, flush=True)
        print("Voz efectiva del vídeo:", narrador.voz_real, flush=True)
        print("Peticiones TTS realizadas:", narrador.peticiones, flush=True)
        print("Fragmentos WAV recuperados:", narrador.recuperados, flush=True)
        print("Escenas:", len(escenas),
              "| Duración planificada:", round(duracion_total, 2),
              "segundos", flush=True)
        print("La publicación requiere autorización y revisión humana.", flush=True)
        if formato == "largo" and directorio.is_dir():
            shutil.rmtree(directorio)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--plan",type=Path,default=SALIDA/"plan.json")
    p.add_argument("--guion",type=Path,default=SALIDA/"guion.txt")
    args=p.parse_args()
    plan=json.loads(args.plan.read_text(encoding="utf-8"))
    guion=args.guion.read_text(encoding="utf-8").strip()
    try:
        montar(plan, guion)
    except TTSDailyQuotaError as exc:
        print("::error::" + str(exc) + " | NO SE HA SUBIDO", flush=True)
        return 78
    except TTSRateLimitError as exc:
        print("::warning::" + str(exc) + " | NO SE HA SUBIDO", flush=True)
        return 75
    return 0


if __name__=="__main__":
    sys.exit(main())
