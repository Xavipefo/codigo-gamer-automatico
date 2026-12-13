"""Referencias oficiales limitadas a dos borradores privados, nunca banco autorizado."""
import json,os,urllib.parse
from pathlib import Path
IDS=frozenset(("pf-nav26-minecraft-hielo-pf147-piloto","pf-nav26-minecraft-frostbite-pf147-piloto"))
POLITICA="https://www.minecraft.net/en-us/usage-guidelines"
def es_piloto(tema):
    from revision_multimedia_pf154 import TEMAS
    from editorial_pf157 import es_editorial
    return tema in IDS or tema in TEMAS or es_editorial(tema)
def activo(tema):
    return es_piloto(tema) and os.getenv("PF147_REVISION_PRIVADA")=="1"
def referencias(tema):
    if not activo(tema):
        raise RuntimeError("PF-147: borrador no habilitado para revisión privada")
    from editorial_pf157 import es_editorial
    if es_editorial(tema):return []
    from revision_multimedia_pf154 import TEMAS, ruta
    if tema in TEMAS:
        fichas=json.loads(ruta(tema).read_text(encoding="utf-8"))
        from banco_multimedia_pf127 import exigir_cobertura
        if not all(f.get("temas")==[tema] and f.get("derechos_confirmados") is False and f.get("origen")=="referencia_editorial" for f in fichas):
            raise ValueError("PF-154: ficha fuera de revisión")
        exigir_cobertura(tema,fichas)
        return fichas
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
