#!/usr/bin/env python3
"""Actualiza el historial ÚNICAMENTE a partir de una subida verificada como privada."""
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent
OUT=BASE/"salida"
HISTORIAL=BASE/"historial_publicados.json"


def main():
    archivo=OUT/"youtube_resultado.json"
    dato=json.loads(archivo.read_text(encoding="utf-8"))
    if dato.get("estado")!="subido" or dato.get("privacidad_verificada")!="private":
        raise ValueError("Sólo se registran subidas con estado privado verificado")
    # La subida ya se ha realizado: registrar siempre el ID incluso si falta
    # algún informe. No volver a subir para reparar una incidencia de auditoría.
    if dato.get("tema_id","").startswith("pf-nav26-"):
        try:
            import hashlib
            informe=json.loads((OUT/"informe_pf131.json").read_text(encoding="utf-8"))
            with (OUT/("pixel_feroz_"+dato["formato"]+".mp4")).open("rb") as f:
                huella=hashlib.file_digest(f,"sha256").hexdigest()
            ok=(informe["tema"]==dato["tema_id"] and informe["video_sha256"]==huella
                and bool(informe["resultados"]) and all(x.get("estado")=="apto_modelo" for x in informe["resultados"])
                and (dato["formato"]!="largo" or len(informe.get("variantes_ab",[]))==3))
            from preparar_lote_pf169 import config
            manual=(informe.get("estado")=="omitida_expresamente_para_revision_manual" and informe["tema"]==dato["tema_id"] and (dato["tema_id"] in config() or (dato["tema_id"] in ("pf-nav26-fortnite-infinite-armas-variedad-pf154-revision","pf-nav26-ps-wrapup-pf154-revision") and dato["formato"]=="short")) and informe["video_sha256"]==huella and not informe["resultados"])
            dato["auditoria_visual"]="pf131_aprobada" if ok else "revision_visual_manual_pendiente" if manual else "pendiente"
            dato["revision_humana_pendiente"]=True
        except (OSError,ValueError,KeyError,TypeError):
            dato["auditoria_visual"]="pendiente"
    from editorial_pf157 import es_editorial
    if es_editorial(dato["tema_id"]):
        dato["auditoria_visual"]="pf157_editorial_revision_pendiente"
        dato["modo_visual"]="ilustracion_original_no_gameplay"
    from revision_privada_pf147 import es_piloto
    if es_piloto(dato["tema_id"]):
        dato["derechos_pendientes"]=True
        dato["no_programar"]=True
        dato["listas_estado"]="excluido_revision"
    if (dato["tema_id"].startswith(("gta6-pf169-","gta6-pf179-")) or dato["tema_id"] in {"gta6-historia-recopilacion-028-034","gta6-historia-recopilacion-035-041"} or dato["tema_id"] in {f"historia-gtavi-{n:03d}" for n in range(28,42)}):
        dato["revision_humana_pendiente"]=True
        dato["no_programar"]=True
        dato["listas_estado"]="excluido_revision"
    historial=json.loads(HISTORIAL.read_text(encoding="utf-8")) if HISTORIAL.exists() else []
    if not isinstance(historial,list):
        raise ValueError("Historial no válido")
    if any(x.get("video_id")==dato["video_id"] for x in historial):
        from cola_editorial_pf import retirar_por_video
        retirar_por_video(dato["formato"], dato["tema_id"])
        print("El vídeo ya figura en el historial y se sincroniza su cola")
        return
    if any(
        x.get("tema_id") == dato["tema_id"]
        and x.get("formato", "short") == dato["formato"]
        and x.get("estado") in ("subido", "publicado")
        for x in historial
    ):
        raise ValueError("El tema ya tiene una subida en este formato")
    historial.append(dato)
    HISTORIAL.write_text(json.dumps(historial,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    from cola_editorial_pf import retirar_por_video
    retirar_por_video(dato["formato"], dato["tema_id"])
    print("Historial y cola actualizados:",dato["video_id"])


if __name__=="__main__":
    main()
