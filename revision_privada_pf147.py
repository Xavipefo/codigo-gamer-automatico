"""Referencias oficiales limitadas a dos borradores privados, nunca banco autorizado."""
import json,os,urllib.parse
from pathlib import Path
IDS=frozenset(("pf-nav26-minecraft-hielo-pf147-piloto","pf-nav26-minecraft-frostbite-pf147-piloto"))
POLITICA="https://www.minecraft.net/en-us/usage-guidelines"
def es_piloto(tema):
    return tema in IDS
def activo(tema):
    return es_piloto(tema) and os.getenv("PF147_REVISION_PRIVADA")=="1"
def referencias(tema):
    if not activo(tema):
        raise RuntimeError("PF-147: borrador no habilitado para revisión privada")
    from visuales_autorizados import _validar_url_descarga
    cfg=json.loads((Path(__file__).resolve().parent/"multimedia/piloto_editorial_pf147.json").read_text())
    salida=[]
    for f in cfg["recursos"]:
        if tema not in f["temas"]:continue
        u=urllib.parse.urlsplit(f["url"])
        if u.hostname!="www.minecraft.net" or not u.path.startswith("/content/dam/minecraftnet/games/minecraft/") or f["estado"]!="referencia_privada_pendiente_permiso":
            raise ValueError("PF-147: referencia no admitida")
        _validar_url_descarga(f["url"])
        salida.append({**f,"derechos_confirmados":False,"origen":"referencia_editorial","credito":"Mojang Studios (referencia oficial)","juego":"minecraft","tipo_material":"imagen oficial de elementos reales del juego; no atribuir gameplay propio","licencia_url":POLITICA})
    if len(salida)<3:raise RuntimeError("PF-147: referencias insuficientes")
    return salida
