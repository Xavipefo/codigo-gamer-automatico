"""PF-137: plan de recuperación por tema; no modifica YouTube ni elimina originales."""
import json,os,tempfile
from pathlib import Path
from banco_multimedia_pf127 import exigir_cobertura
from visuales_autorizados import catalogo,descargar_imagenes
from banco_preflight_pf124 import preparar

PLAN=[
    ("pf-nav26-minecraft-hielo","short"),
    ("pf-nav26-fortnite-infinite","short"),
    ("pf-nav26-ps-wrapup","short"),
    ("pf-nav26-xbox-gamepass-dic","short"),
    ("pf-nav26-psplus-mensuales","short"),
    ("pf-nav26-psplus-catalogo","short"),
    ("pf-nav26-fortnite-crew","short"),
    ("pf-nav26-minecraft-frostbite","short"),
    ("pf-nav26-psportal","short"),
    ("pf-nav26-xbox-devkit","short"),
    ("pf-nav26-minecraft-guia-deep-freeze","largo"),
    ("pf-nav26-fortnite-guia","largo"),
    ("pf-nav26-suscripciones-guia","largo"),
]

def decidir(original,formato,usados,elegibles,estado_video,validar_banco):
    actual=usados.get((original,formato))
    revision=original+"-pf126-corregido"
    if (revision,formato) in usados:
        return None,"version_correctiva_ya_subida"
    if actual and actual.get("auditoria_visual")=="pf131_aprobada":
        return None,"original_ya_auditado"
    candidato=revision if actual else original
    if candidato not in elegibles or formato not in elegibles[candidato]["formatos"]:
        return None,"tema_no_vigente"
    if actual:
        s=estado_video(actual["video_id"])
        if not s or s.get("privacyStatus")!="private" or s.get("publishAt"):
            return None,"original_no_privado_o_programado"
    validar_banco(candidato,formato)
    return candidato,"apto_preflight"

def validar_banco(tema,formato):
    from politica_titulares_pf138 import comprobar_produccion_ia
    comprobar_produccion_ia(tema)
    fichas=catalogo(tema)
    exigir_cobertura(tema,fichas)
    with tempfile.TemporaryDirectory() as d:
        preparar({"tema_id":tema,"formato":formato},[],d,descargar_imagenes,None,fichas)

def main():
    from editorial import cargar_elegibles
    from subir_youtube_privado import cliente,verificar_identidad
    hist=json.loads(Path("historial_publicados.json").read_text())
    usados={(x["tema_id"],x["formato"]):x for x in hist if x.get("estado") in ("subido","publicado")}
    elegibles={t["id"]:t for t in cargar_elegibles()}
    api=cliente()
    verificar_identidad(api)
    ids=[usados[(t,f)]["video_id"] for t,f in PLAN if (t,f) in usados]
    estados={}
    if ids:
        datos=api.videos().list(part="status",id=",".join(ids)).execute()
        estados={x["id"]:x["status"] for x in datos.get("items",[])}
    filas=[]
    with open(os.environ["GITHUB_OUTPUT"],"a") as out:
        for i,(tema,formato) in enumerate(PLAN,1):
            try:
                candidato,motivo=decidir(tema,formato,usados,elegibles,estados.get,validar_banco)
            except Exception as e:
                candidato=None
                motivo=str(e) if isinstance(e,RuntimeError) and str(e).startswith(("PF-127:","PF-124:","PF-138:")) else "bloqueado_"+type(e).__name__
            out.write(f"apto{i}={'true' if candidato else 'false'}\n")
            out.write(f"tema{i}={candidato or ''}\n")
            fila={"tema":tema,"formato":formato,"candidato":candidato,"resultado":motivo}
            filas.append(fila)
            print(json.dumps(fila,ensure_ascii=False),flush=True)
        n=sum(bool(f["candidato"]) for f in filas)
        out.write(f"total_aptos={n}\n")
    print(f"PF-137: {n}/{len(filas)} aptos para iniciar; la auditoría semántica se ejecuta en producción.",flush=True)
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
        f.write("# Recuperación visual PF-137\n\n")
        f.write(f"**{n}/{len(filas)} temas aptos para iniciar.** No se publica automáticamente.\n\n")
        for x in filas:
            f.write(f"- {x['tema']} ({x['formato']}): {x['resultado']}\n")
    if n==0:
        print("::warning::Ningún tema dispone de banco y estado de YouTube aptos. No se generará contenido defectuoso.",flush=True)

if __name__=="__main__":
    main()
