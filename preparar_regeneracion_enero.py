"""Regeneración acotada al lote 4–10 enero, usando el motor audiovisual histórico.
El catálogo se prepara solamente en el runner DESPUÉS de ejecutar las pruebas.
No promueve derechos pendientes ni modifica los estados de las colas originales.
"""
import argparse,json,os,subprocess
from pathlib import Path
BASE=Path(__file__).resolve().parent
MANIFEST=BASE/"colas/regeneracion_enero_2027_v2.json"
def temas():
    m=json.loads(MANIFEST.read_text(encoding="utf-8"))
    if m["solo_privado"] is not True or m["publicacion_automatica"] is not False or m["version"]!="v2":raise RuntimeError("Manifest inseguro")
    ids=[x["id"] for x in m["temas"]]
    if len(ids)!=15 or len(set(ids))!=15:raise RuntimeError("Lote incorrecto")
    return {x["id"]:x for x in m["temas"]}
def version_id(ident):
    if ident not in temas():raise ValueError("Tema fuera del lote autorizado")
    return ident+"-v2"
def preparar(ident,formato):
    t=temas()[ident]
    if t["formatos"]!=[formato]:raise RuntimeError("Formato incorrecto")
    h=json.loads(subprocess.check_output(["git","show","FETCH_HEAD:historial_publicados.json"],cwd=BASE,text=True))
    if any(x.get("tema_id")==version_id(ident) and x.get("formato")==formato and x.get("estado") in ("subido","publicado") for x in h):
        raise RuntimeError("La V2 ya está registrada: no repetir")
    if formato=="largo":
        # Orden obligatorio: TODOS los Shorts pendientes, incluidos los generales, antes del largo.
        requeridos=[i for i,z in temas().items() if z["formatos"]==["short"]]
        if not all(any(x.get("tema_id")==version_id(e) and x.get("formato")=="short" and x.get("privacidad_verificada")=="private" and x.get("estado")=="subido" for x in h) for e in requeridos):
            raise RuntimeError("Recopilación: deben existir los catorce Shorts V2 privados")
    if ident.startswith("pf-enero27-general-"):
        from visuales_autorizados import catalogo
        from video_material import catalogo_clips
        fotos=catalogo(ident);clips=catalogo_clips(ident)
        print("Banco autorizado",ident,"fotos",len(fotos),"clips",len(clips),flush=True)
        if len({(x["url"],x.get("segundo")) for x in fotos})<3 or len(clips)<1:
            raise RuntimeError("Faltan tres imágenes distintas y un clip autorizado del tema; no producir dibujos ni medios ajenos")
    from preparar_contenido import validar_tema
    validar_tema(t)
    path=BASE/"temas_verificados.json"
    catalogo=json.loads(path.read_text())
    catalogo=[x for x in catalogo if x["id"]!=ident]+[t]
    path.write_text(json.dumps(catalogo,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Preparado para motor original:",ident,flush=True)
def auditar_banco(ident):
    if not ident.startswith("pf-enero27-general-"):return
    from banco_preflight_pf124 import cargar,raiz
    from auditoria_semantica_pf131 import auditar
    plan=json.loads((BASE/"salida/plan.json").read_text())
    recursos,originales=cargar(plan,raiz())
    if originales or len(recursos)<3:raise RuntimeError("No se admite un banco de ilustraciones")
    from referencias_enero_privado import activo as documental_activo, manifest as documental_manifest
    sujeto=temas()[ident]["sujeto_visual"]
    if documental_activo(ident):
        from seguridad_regeneracion_enero import huella
        m=documental_manifest(ident)
        fichas=m["imagenes"]
        if m.get("auditoria_semantica_version")!=2 or len(fichas)!=len(recursos):
            raise RuntimeError("Banco sin auditoría contextual")
        for f,(archivo,_) in zip(fichas,recursos):
            if f.get("auditoria_semantica")!="apto_modelo" or not f.get("contexto_auditoria") or huella(archivo)!=f["sha256"]:
                raise RuntimeError("Referencia no auditada o alterada")
        print("Auditoría contextual y huellas de imágenes verificadas:",len(fichas),flush=True)
        return
    resultados=auditar([{"id":f"foto-{i}","juego":sujeto,"tipo":"captura o material promocional real autorizado","contexto":plan["titulo_propuesto"],"ruta":p} for i,(p,c) in enumerate(recursos)])
    assert len(resultados)==len(recursos)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tema",required=True)
    p.add_argument("--formato",choices=("short","largo"),required=True)
    p.add_argument("--auditar-banco",action="store_true")
    a=p.parse_args()
    if a.auditar_banco:auditar_banco(a.tema)
    else:preparar(a.tema,a.formato)
