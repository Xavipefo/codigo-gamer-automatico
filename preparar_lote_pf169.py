"""PF-169: catálogo curado, descarga técnica y conservación en el runner.
Sólo borradores privados: no certificar permisos ni identidad semántica por IA.
No exportar imágenes de terceros al repositorio público.
"""
import argparse,hashlib,io,json,os,re,socket,ipaddress,time,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image,ImageOps,ImageChops,ImageStat
from adquirir_referencias_pf139 import obtener

BASE=Path(__file__).resolve().parent
CONFIG=BASE/"multimedia/banco_curado_pf169.json"
def config():
    if os.getenv("PF179_NAVIDAD")=="1":
        from preparar_navidad_pf179 import config as navidad
        return navidad()
    archivo = CONFIG.with_name("banco_curado_pf171.json") if os.getenv("PF171_CURADO")=="1" else CONFIG
    if os.getenv("PF174_CURADO")=="1":
        archivo=CONFIG.with_name("banco_curado_pf174.json")
    return json.loads(archivo.read_text(encoding="utf-8"))["temas"]
def activo(tema):
    return tema in config() and os.getenv("PF169_CURADO")=="1" and os.getenv("PF147_REVISION_PRIVADA")=="1"
def cache_dir(tema):
    if tema not in config():raise ValueError("PF-169: tema desconocido")
    return Path(os.environ["RUNNER_TEMP"])/"pf169_binarios"/tema
def leer_congelada(tema,f):
    if not activo(tema) or f.get("revision_manual_pf169") is not True:raise ValueError("PF-169: archivo fuera de revisión privada")
    h=f.get("sha256","")
    if not re.fullmatch(r"[a-f0-9]{64}",h):raise ValueError("PF-169: huella inválida")
    p=cache_dir(tema)/(h+".png")
    if p.is_symlink() or not p.is_file():raise ValueError("PF-169: falta archivo local")
    data=p.read_bytes()
    if len(data)>8*1024*1024 or hashlib.sha256(data).hexdigest()!=h:raise ValueError("PF-169: archivo alterado")
    return data

def url_segura(u):
    from visuales_autorizados import _validar_url_descarga
    # CMS oficial de Epic utiliza URLs sin extensión. Sólo dos recursos
    # concretos, identificados en el artículo oficial de Crew.
    p=urllib.parse.urlsplit(u)
    if p.hostname=="cms-assets.unrealengine.com" and p.path.rsplit("/",1)[-1] in {"cmw1j8tq67cvv08mvnobs4kcm","cmw1j8g6r7cva08mvzzu03otn"}:
        if p.scheme!="https" or p.username or p.password or p.port not in (443,None):raise ValueError("URL CMS inválida")
        ips=socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)
        if not ips or any(not ipaddress.ip_address(a[4][0]).is_global for a in ips):raise ValueError("DNS CMS inválido")
        return
    _validar_url_descarga(u)

def descargar(x):
    for u in [x["url"]]+x.get("alternativas",[]):
        try:
            url_segura(u)
            data=obtener(u,8*1024*1024)
            with Image.open(io.BytesIO(data)) as im:
                im.verify()
            with Image.open(io.BytesIO(data)) as im:
                im=ImageOps.exif_transpose(im).convert("RGB")
                if min(im.size)<400 or im.width*im.height>18000000:raise ValueError("resolución inválida")
                mini=im.resize((64,64))
                im.thumbnail((1800,1200))
                buf=io.BytesIO();im.save(buf,"PNG",optimize=True)
                b=buf.getvalue()
                if len(b)>8*1024*1024:raise ValueError("tamaño inválido")
                return x,u,hashlib.sha256(data).hexdigest(),b,mini
        except (OSError,ValueError) as e:
            print("PF169_NO_DISPONIBLE",u,type(e).__name__,str(e)[:100],flush=True)
    return None

def preparar(tema):
    if os.getenv("PF179_NAVIDAD")=="1":
        from preparar_navidad_pf179 import preparar as navidad
        return navidad(tema)
    if not activo(tema):raise RuntimeError("PF-169: revisión privada explícita requerida")
    from revision_multimedia_pf154 import ruta
    from franquicias_pf126 import franquicia
    from banco_multimedia_pf127 import cubre
    c=config()[tema]
    dir=cache_dir(tema);dir.mkdir(parents=True,exist_ok=True)
    recursos=c["recursos"]
    if os.getenv("PF174_CURADO")=="1":
        from adquirir_masseffect_pf174 import ampliar
        recursos=ampliar(recursos)
    with ThreadPoolExecutor(max_workers=8) as pool:
        filas=[r for r in pool.map(descargar,recursos) if r is not None]
    # Mantener sólo imágenes diferentes. Las etiquetas son curadas de la
    # fuente o título de juego, no una certificación visual automática.
    fichas=[];vistas=[]
    for x,u,sha,b,mini in filas:
        if any(sum(ImageStat.Stat(ImageChops.difference(mini,v)).mean)/765<.025 for v in vistas):continue
        h=hashlib.sha256(b).hexdigest()
        p=dir/(h+".png")
        if p.is_symlink():raise RuntimeError("PF-169: ruta inválida")
        p.write_bytes(b)
        fichas.append({"url":u,"sha256":h,"sha256_fuente":sha,"fuente_publica":x["source"],"temas":[tema],"etiquetas":x["tags"],"estado":"referencia_privada_pendiente_permiso","derechos_confirmados":False,"origen":"referencia_editorial","credito":x["credit"],"licencia_url":"","juego":franquicia(tema),"tipo_material":x["type"],"revision_manual_pf169":True,"estado_visual":"pendiente_revision_humana"})
        vistas.append(mini)
    # Primero cubrir cada sujeto y su variedad; después completar objetivo.
    elegidas=[]
    for g in c["grupos"]:
        coinciden=[f for f in fichas if cubre(f,g)]
        if not coinciden:raise RuntimeError("PF-169: falta sujeto "+"/".join(g)+" de "+tema)
        for f in coinciden[:3 if c["minimo"]>=24 else 2]:
            if f not in elegidas:elegidas.append(f)
    for f in fichas:
        if len(elegidas)>=c["objetivo"]:break
        if f not in elegidas:elegidas.append(f)
    if len(elegidas)<c["minimo"]:
        raise RuntimeError(f"PF-169: {tema} sólo {len(elegidas)}/{c['minimo']} imágenes distintas")
    from banco_multimedia_pf127 import exigir_cobertura
    exigir_cobertura(tema,elegidas)
    ruta(tema).write_text(json.dumps(elegidas,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PF169_LISTO",tema,len(elegidas),"imágenes distintas; revisión manual pendiente",flush=True)
    return {"tema":tema,"imagenes":len(elegidas),"minimo":c["minimo"],"grupos":c["grupos"],"referencias":[{"url":f["url"],"fuente":f["fuente_publica"],"sha256":f["sha256_fuente"],"etiquetas":f["etiquetas"]} for f in elegidas]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tema")
    p.add_argument("--todos",action="store_true")
    p.add_argument("--informe",type=Path)
    a=p.parse_args()
    if a.todos:
        resultados=[];errores=[]
        for t in config():
            try:resultados.append(preparar(t))
            except (ValueError,RuntimeError,OSError) as e:
                errores.append({"tema":t,"error":str(e)})
                print("PF169_FALLO",t,str(e),flush=True)
        if a.informe:
            a.informe.write_text(json.dumps({"resultados":resultados,"errores":errores},ensure_ascii=False,indent=2),encoding="utf-8")
        if errores:raise SystemExit("PF-169: bancos incompletos; no lanzar producción")
    elif a.tema:
        preparar(a.tema)
    else:p.error("selecciona tema o todos")

if __name__=="__main__":main()
