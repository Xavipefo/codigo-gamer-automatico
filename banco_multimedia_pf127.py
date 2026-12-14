"""PF-127: catálogo por tema, recursos licenciados y descubrimiento separado."""
import argparse
import hashlib
import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

BASE=Path(__file__).resolve().parent
CAT=BASE/"multimedia/catalogo_pf127.json"
FUENTES=BASE/"multimedia/fuentes_pf127.json"

def leer(p):
    return json.loads(p.read_text(encoding="utf-8"))

def normalizar_id(ident):
    return ident.removesuffix("-pf154-revision").removesuffix("-pf126-corregido").removesuffix("-pf127-corregido").removesuffix("-pf147-piloto")

def recursos(ident):
    """Solo fichas aprobadas, del tema exacto. No promover candidatos."""
    tema=normalizar_id(ident)
    salida=[]
    for f in leer(CAT)["recursos"]:
        if tema not in f["temas"] or f["estado"]!="aprobado":
            continue
        if f.get("proveedor")=="documentacion_abierta":
            u=urllib.parse.urlsplit(f["url"])
            if u.hostname!="raw.githubusercontent.com" or u.scheme!="https" or not re.fullmatch(r"[a-f0-9]{40}",f.get("git_blob_sha","")) or not f.get("evidencia_licencia"):
                raise ValueError("PF-149: ficha de documentación inválida")
            if not ((u.path.startswith("/dannevesdantas/windows-uwp/docs/uwp/xbox-apps/images/") and f["licencia_url"]=="https://creativecommons.org/licenses/by/4.0/") or (u.path.startswith("/microsoft/Xbox-GDK-Samples/main/Samples/Graphics/HlslCompile/media/") and f["licencia_url"]=="https://github.com/microsoft/Xbox-GDK-Samples/blob/main/LICENSE" and f.get("licencia_texto"))):
                raise ValueError("PF-149: fuente o licencia de documentación no autorizada")
            salida.append({**f,"credito":f["autor"],"derechos_confirmados":True})
            continue
        if f["licencia_url"] not in ("https://creativecommons.org/licenses/by/2.0/","https://creativecommons.org/licenses/by/3.0/","https://creativecommons.org/licenses/by/4.0/"):
            raise ValueError("PF-127: licencia no autorizada para este adaptador")
        archivo=f["archivo"]
        if Path(archivo).name!=archivo or not archivo.lower().endswith((".png",".jpg",".jpeg",".webp")):
            raise ValueError("PF-127: nombre de archivo incorrecto")
        h=hashlib.md5(archivo.encode("utf-8")).hexdigest()
        url="https://upload.wikimedia.org/wikipedia/commons/"+h[0]+"/"+h[:2]+"/"+urllib.parse.quote(archivo,safe="")
        salida.append({**f,"url":url,"credito":f["autor"],"derechos_confirmados":True})
    return salida

def tokens(texto):
    return set(re.findall(r"[a-z0-9]+","".join(c for c in unicodedata.normalize("NFKD",str(texto).casefold()) if not unicodedata.combining(c))))

def elegir_indice(fichas, texto, usadas, tema_id=""):
    """Prioriza sujetos exactos de la escena, después variedad."""
    consulta=tokens(texto)
    if not fichas:
        raise ValueError("PF-127: no hay fichas")
    grupos_escena=[g for g in grupos(tema_id) if any(tokens(x)<=consulta for x in g)]
    indices=[i for i,f in enumerate(fichas) if not grupos_escena or any(cubre(f,g) for g in grupos_escena)]
    if not indices:
        raise RuntimeError("PF-129: escena sin recurso del sujeto concreto")
    if tema_id=="pf-nav26-ps-wrapup-pf154-revision" and os.getenv("PF167_WRAPUP_MANUAL")=="1":
        # PF-168: las cuatro pantallas son el núcleo; la cabecera y la foto
        # de consola son contexto explícito, no estadísticas ni pantallas.
        nuevas=[i for i in range(len(fichas)) if i not in usadas]
        if nuevas:
            compatibles=[i for i in nuevas if i in indices]
            if consulta & {"ps5","ps4","consola","consolas"}:
                hardware=[i for i in nuevas if cubre(fichas[i],["ps5","consola"])]
                if hardware:compatibles=hardware
            indices=compatibles or nuevas
    if os.getenv("PF169_CURADO")=="1" and tema_id in leer(BASE/"multimedia/banco_curado_pf169.json")["temas"]:
        nuevas=[i for i in indices if i not in usadas]
        if nuevas:indices=nuevas
    if len(indices)>1 and usadas and usadas[-1] in indices:
        indices.remove(usadas[-1])
    if tema_id=="pf-nav26-fortnite-infinite-armas-variedad-pf154-revision":
        nuevas=[i for i in indices if i not in usadas]
        if nuevas:indices=nuevas
    return max(indices,key=lambda i:(len(consulta & tokens(" ".join(fichas[i].get("etiquetas",[]))))*3-usadas.count(i),-usadas.count(i),-i))

# Cada grupo requiere al menos una ficha cuyo contenido esté etiquetado
# explícitamente; el nombre del artículo no demuestra lo que muestra la foto.
REQUISITOS={
    "minecraft-hielo":[["hielo compacto","ladrillos de hielo"],["nieve","ladrillos de nieve"],["calcita"]],
    "minecraft-frostbite":[["frostbite"],["bolas de hielo"],["nieve en polvo","congelacion"]],
    "minecraft-guia-deep-freeze":[["cuevas de hielo"],["cristales de hielo"],["carambanos"],["frostbite"],["congelacion","armadura de cuero"],["calcita"],["tocadiscos"]],
    "fortnite-infinite-armas-variedad":[["equipamiento","loadout","inventario","botin","invasion infinite","infinite invasion","infinite royale"],["armas infinite","infinite weapons"],["camaras infinite","cofres infinite","infinite vault","infinite chest","infinite tower","camaras","cofres","torres"]],
    "fortnite-infinite-armas":[["equipamiento","loadout"],["armas infinite"]],
    "fortnite-infinite":[["victoria","victory royale"],["equipamiento","loadout"],["armas infinite"],["vestibulo","racha"]],
    "fortnite-guia":[["victoria","victory royale"],["armas infinite"],["barrier bay"],["zonas seguras"],["primera persona"],["spritedeck"],["recompensas"],["vestibulo","racha"]],
    "fortnite-crew":[["crew","membresia"],["pavos","v-bucks"],["experiencia"],["atuendos"]],
    "psplus-mensuales":[["tony hawk"],["dragon ball xenoverse 2"],["amnesia the bunker"]],
    "psplus-catalogo":[["astro bot"],["mass effect"],["dynasty warriors"]],
    "ps-wrapup":[["wrap-up","wrap up"],["trofeos"],["horas de juego","estadisticas"]],
    "psportal":[["portal"],["streaming","juego en la nube"],["menu rapido","controles parentales"]],
    "xbox-gamepass-dic":[["there are no ghosts at the grand"],["schedule i"],["doki doki literature club"],["world of tanks heat"]],
    "xbox-gamepass-dic-sin-ddlc":[["there are no ghosts at the grand"],["schedule i"],["world of tanks heat"]],
    "xbox-devkit":[["consola","hardware"],["modo de desarrollo","dev mode"],["sombreadores","shaders"]],
    "suscripciones-guia":[["ps plus","playstation plus"],["game pass","xbox"],["portal"],["play anywhere"]],
}

def grupos(tema_id):
    if os.getenv("PF169_CURADO")=="1":
        c=leer(BASE/"multimedia/banco_curado_pf169.json")["temas"].get(tema_id)
        if c:return c["grupos"]
    return REQUISITOS.get(normalizar_id(tema_id).removeprefix("pf-nav26-"),[])

def cubre(ficha,grupo):
    palabras=tokens(" ".join(ficha.get("etiquetas",[])))
    return any(tokens(x)<=palabras for x in grupo)

def cobertura(tema_id,fichas):
    return [g for g in grupos(tema_id) if not any(cubre(f,g) for f in fichas)]

def exigir_cobertura(tema_id,fichas):
    if os.getenv("PF169_CURADO")=="1":
        c=leer(BASE/"multimedia/banco_curado_pf169.json")["temas"].get(tema_id)
        if c and len(fichas)<c["minimo"]:raise RuntimeError("PF-169: banco por debajo del mínimo de imágenes distintas")
    if tema_id=="pf-nav26-fortnite-infinite-armas-variedad-pf154-revision" and len(fichas)<8:
        raise RuntimeError("PF-161: se necesitan al menos ocho imágenes distintas verificadas")
    if tema_id=="pf-nav26-ps-wrapup-pf154-revision" and os.getenv("PF167_WRAPUP_MANUAL")=="1" and len(fichas)<6:
        raise RuntimeError("PF-167: se necesitan seis imágenes distintas")
    if len(fichas)<3:
        raise RuntimeError("PF-127: menos de tres recursos reales autorizados")
    faltan=cobertura(tema_id,fichas)
    if faltan:
        raise RuntimeError("PF-127: faltan recursos de "+", ".join("/".join(x) for x in faltan))
    return True

class Extraer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="img":
            alt=(a.get("alt") or "")[:300]
            for k in ("data-src","src"):
                if a.get(k):
                    self.items.append((a[k],alt))
            for k in ("data-srcset","srcset"):
                for candidato in (a.get(k) or "").split(","):
                    campos=candidato.strip().split()
                    if campos:
                        self.items.append((campos[0],alt))
        elif tag=="meta" and a.get("property") in ("og:image","og:image:url"):
            if a.get("content"):
                self.items.append((a["content"],"Imagen editorial; revisar si es captura o arte"))

class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("PF-127: redirección no prevista")

def descubrir(tema):
    cfg=leer(FUENTES)
    paginas=list(dict.fromkeys([x["fuente"] for x in tema.get("hechos",[])]+cfg.get("fuentes_adicionales",{}).get(normalizar_id(tema["id"]),[])))
    salida=[]
    for pagina in paginas:
        p=urllib.parse.urlsplit(pagina)
        if p.scheme!="https" or p.hostname not in cfg["dominios_articulos"] or p.username or p.password or p.port not in (None,443):
            continue
        try:
            op=urllib.request.build_opener(SinRedirecciones())
            req=urllib.request.Request(pagina,headers={"User-Agent":"PixelFerozEditorialInventory/1.0"})
            with op.open(req,timeout=18) as r:
                body=r.read(3_000_001)
            if len(body)>3_000_000:
                raise ValueError("Página demasiado extensa")
            parser=Extraer()
            parser.feed(body.decode("utf-8",errors="replace"))
            for link,alt in parser.items:
                u=urllib.parse.urljoin(pagina,link)
                q=urllib.parse.urlsplit(u)
                if q.scheme=="https" and q.hostname in cfg["dominios_imagenes"] and not q.username and not q.password and q.port in (None,443) and q.path.lower().endswith((".jpg",".jpeg",".png",".webp")):
                    salida.append({"tema":tema["id"],"url":u,"fuente_publica":pagina,"descripcion_fuente":alt,"estado":"pendiente_revision_derechos_y_contenido"})
        except (OSError,ValueError,TypeError) as e:
            print("PF-127: fuente no disponible",p.hostname,type(e).__name__,flush=True)
    # Priorizar descripciones de sujetos sobre cabeceras, logotipos o
    # recursos de navegación. La coincidencia no concede derechos.
    claves=tokens(" ".join(" ".join(g) for g in grupos(tema["id"])))
    claves|=tokens("frostbite ice snow calcite freezing ice cave icicle packed ice gameplay victory loadout crew v-bucks rewards astro bot trophy streaming development shaders screenshot")
    def puntuacion(x):
        alt=tokens(x["descripcion_fuente"])
        return len(alt&claves)*3+bool(alt)-3*bool(alt&{"logo","icon","banner","navigation"})
    unicos={}
    for x in salida:
        if x["url"] not in unicos or puntuacion(x)>puntuacion(unicos[x["url"]]):
            unicos[x["url"]]=x
    return sorted(unicos.values(),key=puntuacion,reverse=True)[:40]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--salida",type=Path,required=True)
    p.add_argument("--descubrir",action="store_true")
    args=p.parse_args()
    temas=leer(BASE/"temas_verificados.json")
    informe=[]
    for t in temas:
        if not t["id"].startswith("pf-nav26-") or t["id"].endswith("-corregido"):
            continue
        fichas=recursos(t["id"])
        c=descubrir(t) if args.descubrir else []
        informe.append({"tema":t["id"],"aprobados":len(fichas),"faltan":cobertura(t["id"],fichas),"candidatos":c})
        print(t["id"],"aprobados",len(fichas),"candidatos",len(c),flush=True)
    args.salida.parent.mkdir(parents=True,exist_ok=True)
    args.salida.write_text(json.dumps(informe,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
