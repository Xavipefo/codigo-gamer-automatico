"""PF-121: cobertura editorial antes de producir, sin tocar la historia."""
import argparse,json,os,tempfile
from pathlib import Path
from PIL import Image,ImageOps

def huella(imagen):
    p=list(ImageOps.exif_transpose(imagen).convert("L").resize((9,8),Image.Resampling.LANCZOS).getdata())
    return sum(int(p[y*9+x]>p[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8))

def inventario(banco,base):
    fotos=[]
    for f in banco.get("imagenes",[]):
        ruta=(Path(base)/f["archivo"]).resolve()
        if not ruta.is_relative_to(Path(base).resolve()):raise ValueError("Ruta fuera del banco")
        with Image.open(ruta) as im:
            h=huella(im)
            w,alt=im.size
        similares=[x["archivo"] for x in fotos if (int(x["dhash"],16)^h).bit_count()<=5]
        fotos.append({"archivo":f["archivo"],"categoria":f["categoria"],"ancho":w,"alto":alt,
            "dhash":f"{h:016x}","similares":similares})
    categorias={}
    for f in fotos:categorias[f["categoria"]]=categorias.get(f["categoria"],0)+1
    return {"categorias":categorias,"recursos":fotos,"revision_humana_pendiente":True}

def candidatos(n):
    from editorial import cargar_elegibles,cargar_historial
    from cola_editorial_pf import ordenar
    usados={(x["tema_id"],x.get("formato","short")) for x in cargar_historial() if x.get("estado") in ("subido","publicado")}
    return ordenar([t for t in cargar_elegibles() if not t.get("serie") and not t["id"].startswith("historia-gtavi-")
        and "short" in t.get("formatos",[]) and (t["id"],"short") not in usados],"short")[:n]

def evaluar(temas,comprobar=None):
    if comprobar is None:
        from preflight_visual_pf120 import comprobar
    from editorial import preparar_plan
    resultados=[]
    for t in temas:
        try:
            if t.get("serie") or t["id"].startswith("historia-gtavi-"):raise ValueError("Historia excluida")
            _,_,plan=preparar_plan(t,"short")
            r=comprobar(plan)
            apto=r["estado"]=="cobertura_rockstar_validada" or bool(r.get("ilustraciones_especificas"))
            # Una ficha externa declarada no demuestra descarga ni derechos reales.
            resultados.append({"tema":t["id"],"titulo":t["titulo"],"estado":"cobertura_aprobada" if apto else "requiere_validar_material_externo","detalle":r})
        except (RuntimeError,ValueError,OSError,KeyError,TypeError) as e:
            resultados.append({"tema":t.get("id"),"estado":"sin_cobertura","motivo":str(e)[:400]})
    return resultados

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cantidad",type=int,default=3)
    p.add_argument("--salida",required=True,type=Path)
    a=p.parse_args()
    if not 1<=a.cantidad<=30:p.error("Cantidad fuera de 1–30")
    from rockstar_media import BASE,cargar_banco
    inv=inventario(cargar_banco(),BASE)
    os.environ["PF_ROCKSTAR_MEDIA"]="1"
    r=evaluar(candidatos(a.cantidad))
    aptos=sum(x["estado"]=="cobertura_aprobada" for x in r)
    a.salida.mkdir(parents=True,exist_ok=True)
    (a.salida/"inventario.json").write_text(json.dumps(inv,ensure_ascii=False,indent=2))
    (a.salida/"informe.json").write_text(json.dumps({"solicitados":a.cantidad,"evaluados":len(r),"aptos":aptos,"resultados":r,"publicacion_automatica":False},ensure_ascii=False,indent=2))
    print("PF-121: aptos",aptos,"evaluados",len(r),"solicitados",a.cantidad,flush=True)
    if aptos!=a.cantidad:raise SystemExit(1)
if __name__=="__main__":main()
