"""PF-127: checkpoints ligados a los archivos exactos de cada escena.
No modifica el montaje Rockstar ni la historia. No ejecuta FFmpeg por sí solo.
"""
import hashlib,json,os
from pathlib import Path

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def firma(plan,escena,indice,formato,fps,fotogramas,imagen,audio,clip_fuente=None):
    info={"version":"PF-127-v1","tema":plan["tema_id"],"escena":escena,
          "indice":indice,"formato":formato,"fps":fps,"fotogramas":fotogramas,
          "imagen_sha":sha(imagen),"audio_sha":sha(audio),
          "clip_fuente_sha":sha(clip_fuente) if clip_fuente else None}
    return hashlib.sha256(json.dumps(info,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def ruta(clip):return Path(clip).with_suffix(".checkpoint.json")

def coincide(clip,clave):
    try:
        meta=json.loads(ruta(clip).read_text(encoding="utf-8"))
        return meta.get("firma")==clave and meta.get("mp4_sha")==sha(clip)
    except (OSError,ValueError,TypeError,AttributeError):return False

def guardar(clip,clave):
    p=ruta(clip);tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"firma":clave,"mp4_sha":sha(clip)}),encoding="utf-8")
    os.replace(tmp,p)
