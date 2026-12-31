"""V2: excluir fuentes con hallazgos antes del montaje, sin alterar la caché.
Los controles de MP4 final y miniaturas siguen siendo obligatorios.
"""
import argparse,json,math,os,tempfile
from pathlib import Path
from PIL import Image,ImageOps
from analizar_seguridad_multimedia import CLASES,UMBRAL,analizar
from seguridad_regeneracion_enero import huella
from rockstar_media import BASE as FOTOS,cargar_banco
from rockstar_clips import BASE as CLIPS,cargar as cargar_clips

def hallazgos(detector,p):
    resultados=detector.detect(str(p))
    if not isinstance(resultados,list):raise RuntimeError("Respuesta detector inválida")
    for d in resultados:
        n=float(d["score"])
        if not math.isfinite(n) or not 0<=n<=1:raise RuntimeError("Puntuación inválida")
    return any(d["class"] in CLASES and float(d["score"])>=UMBRAL for d in resultados)

def foto_apta(detector,p,tmp):
    # Revisar original y encuadres; las composiciones finales se revisan de nuevo.
    if hallazgos(detector,p):return False
    with Image.open(p) as im:
        rgb=ImageOps.exif_transpose(im).convert("RGB")
        for size in [(720,1280),(1280,720)]:
            for center in [(0.5,0.5),(0.25,0.5),(0.75,0.5)]:
                ImageOps.fit(rgb,size,centering=center).save(tmp)
                if hallazgos(detector,tmp):return False
    return True

def preparar(formato):
    from nudenet import NudeDetector
    detector=NudeDetector()
    datos=cargar_banco()
    aptas=[];rechazadas=[]
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)/"encuadre.jpg"
        for item in datos["imagenes"]:
            p=FOTOS/item["archivo"]
            sha=huella(p)
            if item.get("sha256") and item["sha256"]!=sha:raise RuntimeError("Fuente modificada en caché")
            if foto_apta(detector,p,tmp):aptas.append({**item,"sha256":sha})
            else:rechazadas.append({"sha256":sha,"categoria":item["categoria"]})
    if len(aptas)<12:raise RuntimeError("Banco seguro insuficiente")
    datos["imagenes"]=aptas
    destino=Path(os.environ["RUNNER_TEMP"])/"pf_v2_fuentes"
    destino.mkdir(exist_ok=True)
    (destino/"fotos.json").write_text(json.dumps(datos,ensure_ascii=False),encoding="utf-8")
    print("Fotos examinadas:",len(aptas)+len(rechazadas),"excluidas:",len(rechazadas),"aptas detector:",len(aptas),flush=True)
    informe={"fotos_aptas":len(aptas),"fotos_excluidas":rechazadas,"revision_humana_pendiente":True}
    if formato=="largo":
        aptos=[];excluidos=[]
        for item in cargar_clips():
            r=analizar(item["ruta"],detector)
            if r["hallazgos"]:excluidos.append(r["video_sha256"])
            else:aptos.append({"archivo":str(item["ruta"].relative_to(CLIPS.resolve())),"sha256":r["video_sha256"]})
        if not aptos:print("::warning::Sin clips oficiales aptos; usar capturas verificadas con movimiento y cortes.",flush=True)
        (destino/"clips.json").write_text(json.dumps(aptos),encoding="utf-8")
        informe.update({"clips_aptos":len(aptos),"clips_excluidos":excluidos})
        print("Clips aptos detector:",len(aptos),"excluidos:",len(excluidos),flush=True)
    (destino/"informe.json").write_text(json.dumps(informe,ensure_ascii=False),encoding="utf-8")
    with open(os.environ["GITHUB_ENV"],"a") as out:
        out.write("PF_V2_FOTOS_FILTRADAS="+str(destino/"fotos.json")+"\n")
        if formato=="largo":out.write("PF_V2_CLIPS_FILTRADOS="+str(destino/"clips.json")+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--formato",choices=("short","largo"),required=True)
    preparar(p.parse_args().formato)
