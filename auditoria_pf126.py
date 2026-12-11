"""Compara fotogramas del MP4 final con las escenas preparadas del mismo banco.
No es un clasificador semántico: la identidad del juego depende del catálogo
de capturas autorizado y la revisión editorial sigue siendo obligatoria.
"""
import io
import subprocess
from PIL import Image, ImageChops, ImageStat

def normalizar(im):
    return im.convert("RGB").resize((96,96),Image.Resampling.BILINEAR)

def diferencia(real,esperada):
    real=normalizar(real)
    w,h=esperada.size
    errores=[]
    for recorte in (0,.01,.02,.03,.04):
        x,y=round(w*recorte),round(h*recorte)
        ref=normalizar(esperada.crop((x,y,w-x,h-y)))
        errores.append(sum(ImageStat.Stat(ImageChops.difference(real,ref)).mean)/(3*255))
    return min(errores)

def comprobar_mp4(video,escenas):
    if not escenas or any(s.get("medio") not in ("foto","clip") for s in escenas):
        raise RuntimeError("PF-126: escena sin captura real")
    resultados=[]
    for i,escena in enumerate(escenas):
        datos=subprocess.run(["ffmpeg","-v","error","-ss",f'{escena["segundo"]:.3f}',"-i",str(video),"-frames:v","1","-vf","scale=96:96","-f","image2pipe","-vcodec","png","-"],check=True,capture_output=True,timeout=45).stdout
        with Image.open(io.BytesIO(datos)) as actual, Image.open(escena["pantalla"]) as referencia:
            error=diferencia(actual,referencia)
        resultados.append({"escena":i+1,"segundo":round(escena["segundo"],3),"error_visual":round(error,4)})
        if error>.18:
            raise RuntimeError("PF-126: fotograma final no coincide con escena "+str(i+1))
    return resultados
