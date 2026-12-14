"""Recupera el banco de ocho referencias del artefacto PF-164.
Sólo recuperación técnica para revisión humana privada. No concede derechos
ni certifica semánticamente los píxeles de la nueva producción.
"""
import hashlib,io,json,re,sys,urllib.parse
from pathlib import Path
from PIL import Image,ImageOps,ImageChops,ImageStat
from revision_multimedia_pf154 import VARIEDAD,ruta,origen
from adquirir_referencias_pf139 import obtener
from visuales_autorizados import _validar_url_descarga
from banco_multimedia_pf127 import exigir_cobertura

# Huellas abreviadas publicadas por el trabajo PF-164 al aprobar cada referencia.
ESPERADAS={
"5817950ef520","42db7e2bf58f","aea93b3b58b0","da3b1194bcbf",
"b6e47884e104","72c0f79bdc9a","e2a9ea1300ce","ad7166c46213",
}
HOSTS={"static.beebom.com","assets.games.gg","www.destructoid.com"}
ETIQUETAS={"equipamiento","armas infinite","camaras infinite"}

def recuperar(archivo):
    filas=json.loads(Path(archivo).read_text(encoding="utf-8"))
    if not isinstance(filas,list) or len(filas)!=8:
        raise ValueError("PF-165: se esperaba exactamente el banco de ocho referencias PF-164")
    if {str(f.get("sha256",""))[:12] for f in filas}!=ESPERADAS:
        raise ValueError("PF-165: el artefacto no coincide con las ocho aprobaciones registradas")
    vistas=[]; huellas=set()
    for f in filas:
        h=f.get("sha256","")
        u=urllib.parse.urlsplit(f["url"])
        p=urllib.parse.urlsplit(f["fuente_publica"])
        if not re.fullmatch(r"[a-f0-9]{64}",h) or h in huellas:
            raise ValueError("PF-165: huella duplicada o inválida")
        if u.scheme!="https" or u.hostname not in HOSTS or u.username or u.password or u.port not in (None,443):
            raise ValueError("PF-165: URL fuera del lote recuperado")
        if p.scheme!="https" or p.username or p.password or p.port not in (None,443):
            raise ValueError("PF-165: fuente pública inválida")
        if f.get("temas")!=[VARIEDAD] or f.get("derechos_confirmados") is not False or f.get("origen")!="referencia_editorial":
            raise ValueError("PF-165: referencia fuera de la revisión privada")
        if not f.get("etiquetas") or not set(f["etiquetas"])<=ETIQUETAS:
            raise ValueError("PF-165: etiquetas fuera del tema")
        _validar_url_descarga(f["url"])
        data=obtener(f["url"],8*1024*1024)
        if hashlib.sha256(data).hexdigest()!=h:
            raise RuntimeError("PF-165: una referencia cambió desde PF-164")
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            if min(im.size)<400 or im.width*im.height>18000000:
                raise ValueError("PF-165: resolución inválida")
            mini=ImageOps.exif_transpose(im).convert("RGB").resize((48,48))
        if any(sum(ImageStat.Stat(ImageChops.difference(mini,v)).mean)/765<.045 for v in vistas):
            raise RuntimeError("PF-165: referencia visual duplicada")
        vistas.append(mini);huellas.add(h)
    exigir_cobertura(VARIEDAD,filas)
    ruta(VARIEDAD).write_text(json.dumps(filas,ensure_ascii=False),encoding="utf-8")
    print("PF-165: ocho referencias recuperadas, íntegras y distintas; auditoría semántica pendiente de revisión humana",flush=True)

if __name__=="__main__":
    recuperar(sys.argv[1])
