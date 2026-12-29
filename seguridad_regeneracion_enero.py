"""Comprobación de fotogramas reales y miniaturas de la V2 antes de la carga.
No certifica ausencia absoluta de contenido inapropiado ni aprobación humana.
"""
import argparse,hashlib,json,math
from pathlib import Path
from analizar_seguridad_multimedia import analizar,CLASES,UMBRAL
def huella(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def comprobar(formato):
    from nudenet import NudeDetector
    base=Path("salida")
    video=base/("pixel_feroz_"+formato+".mp4")
    detector=NudeDetector()
    informe=analizar(video,detector)
    if informe["hallazgos"] or informe["fotogramas_analizados"]<=0:
        informe["resultado"]="bloqueado"
        (base/"informe_seguridad_v2.json").write_text(json.dumps(informe,ensure_ascii=False),encoding="utf-8")
        print("Fotogramas analizados:",informe["fotogramas_analizados"],"hallazgos:",len(informe["hallazgos"]),flush=True)
        raise RuntimeError("Vídeo bloqueado por control visual")
    portadas=[base/"miniatura.jpg"]
    if formato=="largo":portadas += [base/"experimento"/f"miniatura_{x}.jpg" for x in "abc"]
    comprobadas=[]
    for p in portadas:
        if not p.is_file():raise RuntimeError("Falta miniatura que debe analizarse")
        detecciones=detector.detect(str(p))
        if not isinstance(detecciones,list):raise RuntimeError("Detector no disponible")
        for d in detecciones:
            n=float(d["score"])
            if not math.isfinite(n) or not 0<=n<=1 or (d["class"] in CLASES and n>=UMBRAL):raise RuntimeError("Miniatura bloqueada")
        comprobadas.append({"archivo":str(p),"sha256":huella(p)})
    informe.update({"portadas":comprobadas,"resultado":"sin_hallazgos_detector","revision_humana_pendiente":True})
    (base/"informe_seguridad_v2.json").write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding="utf-8")
def verificar(formato):
    base=Path("salida")
    r=json.loads((base/"informe_seguridad_v2.json").read_text())
    if r["resultado"]!="sin_hallazgos_detector" or r["hallazgos"] or r["fotogramas_analizados"]<=0:raise RuntimeError("Informe visual no válido")
    if r["video_sha256"]!=huella(base/("pixel_feroz_"+formato+".mp4")):raise RuntimeError("MP4 cambiado después de la comprobación")
    esperadas={str(base/"miniatura.jpg")}
    if formato=="largo":esperadas|={str(base/"experimento"/f"miniatura_{x}.jpg") for x in "abc"}
    if {x["archivo"] for x in r["portadas"]}!=esperadas:raise RuntimeError("Faltan portadas")
    for x in r["portadas"]:
        if x["sha256"]!=huella(x["archivo"]):raise RuntimeError("Miniatura cambiada tras la comprobación")
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--formato",choices=("short","largo"),required=True)
    comprobar(a.parse_args().formato)
