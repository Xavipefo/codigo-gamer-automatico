"""PF-134: sincronización de listas sin regenerar ni cambiar privacidad.
Solo vídeos no-GTA auditados o vídeos GTA ya registrados; nunca originales
no-GTA anteriores a PF-131. Dry run por defecto.
"""
import argparse,json
from pathlib import Path
from franquicias_pf126 import franquicia
from playlists_pf126 import destinos,cliente_listas,asignar
from subir_youtube_privado import verificar_identidad

def elegibles(historial):
    return [x for x in historial if x.get("estado") in ("subido","publicado")
            and x.get("listas_estado")=="pendientes" and not x.get("no_programar")
            and (franquicia(x["tema_id"])=="gta_vi" or x.get("auditoria_visual")=="pf131_aprobada")]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--aplicar",action="store_true")
    args=p.parse_args()
    ruta=Path(__file__).resolve().parent/"historial_publicados.json"
    hist=json.loads(ruta.read_text(encoding="utf-8"))
    pendientes=elegibles(hist)
    print("Pendientes aptos para sincronizar:",len(pendientes),flush=True)
    for x in pendientes:
        print(x["tema_id"],x["formato"],destinos(x["tema_id"],x["formato"]),flush=True)
    if not args.aplicar or not pendientes:
        return
    api=cliente_listas()
    verificar_identidad(api)
    canal=json.loads((ruta.parent/"config.json").read_text())["youtube_channel_id"]
    for x in pendientes:
        videos=api.videos().list(part="snippet,status",id=x["video_id"]).execute().get("items",[])
        if len(videos)!=1 or videos[0]["snippet"].get("channelId")!=canal:
            print("No se modifica vídeo ausente o de otro canal",flush=True)
            continue
        x["listas_confirmadas"]=asignar(api,x["tema_id"],x["formato"],x["video_id"])
        x["listas_estado"]="confirmadas"
        x.pop("listas_incidencia",None)
        ruta.write_text(json.dumps(hist,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Sincronización terminada; ninguna nueva subida",flush=True)

if __name__=="__main__":
    main()
