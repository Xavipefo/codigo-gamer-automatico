"""PF-130: montaje multijuego con subplanos de fotos reales verificadas.
El audio se sintetiza una sola vez por escena. No se repite ni recorta la voz.
"""
import math
from pathlib import Path
from banco_multimedia_pf127 import elegir_indice
from visuales_autorizados import escena_con_foto

def repartir(frames,formato,fps=20):
    if not isinstance(frames,int) or frames<=0 or formato not in ("short","largo"):
        raise ValueError("PF-130: bloque inválido")
    maximo=fps*(4 if formato=="short" else 6)
    n=math.ceil(frames/maximo)
    base,resto=divmod(frames,n)
    return [base+(i<resto) for i in range(n)]

def trozos(texto,n):
    palabras=texto.split()
    if not palabras or n<1:
        raise ValueError("PF-130: escena vacía")
    return [" ".join(palabras[min(len(palabras)-1,i*len(palabras)//n):max(min(len(palabras)-1,i*len(palabras)//n)+1,(i+1)*len(palabras)//n)]) for i in range(n)]

def preparar(tema,escena,formato,frames,fps,fotos,fichas,usadas,directorio,indice,offset):
    if len(fotos)!=len(fichas):
        raise RuntimeError("PF-130: banco inconsistente")
    reparto=repartir(frames,formato,fps)
    partes=trozos(escena["texto"],len(reparto))
    tomas=[]
    cursor=0
    for j,(n,texto) in enumerate(zip(reparto,partes)):
        # Fragmentos son una aproximación visual; no timestamps de palabras.
        contexto=texto if len(texto.split())>=3 else escena["texto"]
        k=elegir_indice(fichas,contexto,usadas,tema)
        usadas.append(k)
        foto,credito=fotos[k]
        archivo=Path(directorio)/f"pf130_{indice:03}_{j:03}.png"
        escena_con_foto({"texto":texto,"tipo":escena["tipo"]},formato,foto,credito,archivo)
        tomas.append({"pantalla":archivo,"medio":"foto","foto":foto,"credito":credito,"titulo":str(foto.name),
                      "segundo":offset+(cursor+n/2)/fps,"frames":n,"texto":contexto,
                      "tipo_material":fichas[k]["tipo_material"],"recurso":k})
        cursor+=n
    return tomas

def orden(tomas,audio,destino,formato,fps=20):
    if not tomas or formato not in ("short","largo"):
        raise ValueError("PF-130: sin planos")
    w,h=(720,1280) if formato=="short" else (1280,720)
    entrada=["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-filter_complex_threads","1"]
    filtros=[]
    total=0
    for i,t in enumerate(tomas):
        n=t["frames"]
        if not 0<n<=fps*(4 if formato=="short" else 6):
            raise ValueError("PF-130: plano fuera de duración")
        total+=n
        entrada+=["-loop","1","-framerate",str(fps),"-i",str(t["pantalla"])]
        # Movimiento central moderado; conserva el contenido de la captura.
        filtros.append(f"[{i}:v]scale={w}:{h},zoompan=z='min(zoom+0.00025,1.035)':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s={w}x{h}:fps={fps},trim=end_frame={n},setpts=PTS-STARTPTS[p{i}]")
    entrada+=["-i",str(audio)]
    filtros.append("".join(f"[p{i}]" for i in range(len(tomas)))+f"concat=n={len(tomas)}:v=1:a=0,format=yuv420p[v]")
    duracion=total/fps
    return entrada+["-filter_complex",";".join(filtros),"-map","[v]","-map",f"{len(tomas)}:a:0","-af",f"aresample=48000,apad,atrim=duration={duracion:.6f},asetpts=N/SR/TB","-frames:v",str(total),"-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-r",str(fps),"-c:a","aac","-ar","48000","-ac","1","-b:a","128k","-t",f"{duracion:.6f}",str(destino)]

def renderizar(tomas,audio,destino,formato,fps,comando):
    comando(orden(tomas,audio,destino,formato,fps))
    if not Path(destino).is_file() or Path(destino).stat().st_size<1000:
        raise RuntimeError("PF-130: bloque de subplanos vacío")
