"""Modo de emergencia limitado al 14/12: ilustraciones propias, no capturas.
No modifica el estándar PF-127/PF-131 ni certifica una revisión humana.
"""
import hashlib,json,os,re,unicodedata,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageStat

BASES=("fortnite-infinite","ps-wrapup","fortnite-guia")
IDS=frozenset("pf-nav26-"+k+"-pf157-editorial" for k in BASES)
def es_editorial(tema):
    return tema in IDS
def activo(tema):
    return es_editorial(tema) and os.getenv("PF147_REVISION_PRIVADA")=="1"

def normal(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))

FORT=[
 ("VICTORIA",("victoria","ganar","ganador","royale"),"crown"),
 ("EQUIPAMIENTO",("equipamiento","inventario","loadout"),"pack"),
 ("ARMAS INFINITE",("armas","rareza","onda","desbloquea"),"wave"),
 ("BARRIER BAY",("barrier","mapa","lago","montanas","costa"),"map"),
 ("ZONAS SEGURAS",("tormenta","zonas","segura"),"zones"),
 ("PRIMERA PERSONA",("primera persona","construccion","temporal"),"view"),
 ("SPRITEDECK",("sprite","calendario","coleccion"),"collection"),
 ("RECOMPENSAS",("recompensa","eliminacion","eliminar"),"gift"),
 ("PAUSAR LA RACHA",("pausa","vestibulo","racha","retomar"),"pause"),
]
PS=[
 ("JUEGOS FAVORITOS",("juegos","generos","favorito"),"collection"),
 ("HORAS DE JUEGO",("horas","tiempo","multijugador","individual"),"clock"),
 ("TROFEOS",("trofeos","hitos","logros"),"crown"),
 ("MANDO DUALSENSE",("mando","dualsense"),"controller"),
 ("HASTA EL 8 DE ENERO",("enero","actualiz","fecha"),"calendar"),
]
def elegir(tema,texto):
    rows=PS if "ps-wrapup" in tema else FORT
    n=normal(texto)
    scores=[sum(1 for word in keys if word in n) for _,keys,_ in rows]
    if max(scores,default=0)==0:
        return ("TU AÑO EN PLAYSTATION","clock") if "ps-wrapup" in tema else ("FORTNITE INFINITE","crown")
    label,_,kind=rows[scores.index(max(scores))]
    return label,kind

def crear(tema,directorio,formato,cantidad,escenas=None):
    if not activo(tema):raise RuntimeError("PF-157: modo editorial no autorizado")
    if not escenas:raise RuntimeError("PF-157: no hay escenas")
    destino=Path(directorio);destino.mkdir(parents=True,exist_ok=True)
    w,h=(720,1280) if formato=="short" else (1280,720)
    title="PLAYSTATION WRAP-UP" if "ps-wrapup" in tema else "FORTNITE INFINITE"
    def font(n):
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n)
    recursos=[]
    for i in range(max(4,cantidad)):
        escena=escenas[i%len(escenas)]
        label,kind=elegir(tema,escena["texto"])
        accent,accent2=(((50,222,245),(165,91,255)),((255,204,62),(255,82,141)),((71,244,170),(70,140,255)),((235,115,255),(66,213,247)))[i%4]
        im=Image.new("RGB",(w,h));d=ImageDraw.Draw(im)
        for y in range(h):
            t=y/h
            d.line((0,y,w,y),fill=(int(10+16*t),int(18+10*t),int(43+26*t)))
        for x in range(-h,w,88):d.line((x,0,x+h,h),fill=(31,42,76),width=2)
        cx=w//2;cy=int(h*(.43 if formato=="short" else .45));r=int(min(w,h)*.22)
        def xy(x,y):return (int(cx+x*r),int(cy+y*r))
        def ellipse(x,y,rx,ry,fill=None,outline=None,width=4):
            d.ellipse((*xy(x-rx,y-ry),*xy(x+rx,y+ry)),fill=fill,outline=outline,width=width)
        def line(points,fill=accent,width=9):
            d.line([xy(x,y) for x,y in points],fill=fill,width=width,joint="curve")
        def poly(points,fill,outline=None):
            d.polygon([xy(x,y) for x,y in points],fill=fill,outline=outline)
        def rect(x,y,x2,y2,fill,outline=None,radius=14):
            d.rounded_rectangle((*xy(x,y),*xy(x2,y2)),radius=radius,fill=fill,outline=outline,width=4)
        ellipse(0,0,1.56,1.56,fill=(24,39,69),outline=(55,75,117))
        ellipse(0,0,1.30,1.30,outline=accent2,width=5)
        if kind=="crown":
            poly([(-1,-.35),(-.58,.22),(0,-.8),(.58,.22),(1,-.35),(.72,.72),(-.72,.72)],accent)
            rect(-.72,.73,.72,.95,accent2)
            for x in (-.7,0,.7):ellipse(x,-.35 if x else -.8,.12,.12,fill=(255,250,220))
        elif kind=="pack":
            rect(-.75,-.85,.75,.9,(64,94,153),accent,30);rect(-.52,.05,.52,.62,accent2)
            line([(-.35,-.85),(-.35,-1.03),(.35,-1.03),(.35,-.85)],accent)
            line([(-.8,-.4),(-1,-.1),(-1,.7)],accent2);line([(.8,-.4),(1,-.1),(1,.7)],accent2)
        elif kind=="wave":
            for k in (.35,.65,.95,1.2):ellipse(0,0,k,k,outline=accent if k<.9 else accent2,width=7)
            poly([(-.2,-.8),(.25,-.8),(.02,-.1),(.48,-.1),(-.25,.84),(-.08,.16),(-.55,.16)],accent)
        elif kind in ("map","zones"):
            poly([(-1.1,-.45),(-.55,-1),(.4,-.92),(1.05,-.36),(.9,.65),(.25,1.03),(-.7,.74)],(37,114,126),accent)
            poly([(-.8,.15),(-.1,-.18),(.4,.1),(.65,.62),(-.1,.78)],(42,72,168))
            for x,y in ((-.62,-.52),(.47,-.5),(-.35,.48)):
                ellipse(x,y,.19,.19,fill=accent2);ellipse(x,y,.07,.07,fill=(20,28,48))
            if kind=="zones":
                ellipse(-.52,-.2,.53,.53,outline=accent,width=8);ellipse(.51,.28,.45,.45,outline=accent,width=8)
        elif kind=="view":
            for a,b in ((-1,-1),(1,-1),(-1,1),(1,1)):
                line([(a*.87,b*.45),(a*.87,b*.87),(a*.45,b*.87)],accent2)
            ellipse(0,0,.7,.7,outline=accent,width=8);ellipse(0,0,.22,.22,outline=accent,width=6)
            line([(-1.1,0),(-.7,0)]);line([(.7,0),(1.1,0)]);line([(0,-1.1),(0,-.7)]);line([(0,.7),(0,1.1)])
        elif kind=="collection":
            for k in range(6):
                x=(k%3-1)*.7;y=(k//3-.5)*.8
                rect(x-.28,y-.35,x+.28,y+.35,(42,67,113),accent if k==i%6 else accent2,12)
                ellipse(x,y,.14,.14,fill=accent2 if k==i%6 else accent)
        elif kind=="gift":
            rect(-.85,-.45,.85,.85,(85,102,174),accent);rect(-.98,-.7,.98,-.4,accent)
            rect(-.13,-.7,.13,.85,accent2)
            ellipse(-.25,-.85,.33,.2,outline=accent2,width=8);ellipse(.25,-.85,.33,.2,outline=accent2,width=8)
        elif kind=="pause":
            rect(-.6,-.85,-.18,.85,accent);rect(.18,-.85,.6,.85,accent2)
        elif kind=="clock":
            ellipse(0,0,1.03,1.03,fill=(44,67,114),outline=accent,width=9)
            for k in range(12):
                a=k*math.pi/6
                line([(.82*math.cos(a),.82*math.sin(a)),(.96*math.cos(a),.96*math.sin(a))],accent2,4)
            line([(0,-.65),(0,0),(.5,.3)],accent,12);ellipse(0,0,.09,.09,fill=accent2)
        elif kind=="controller":
            rect(-1,-.55,1,.62,(198,217,248),accent,45)
            rect(-.14,-.3,.14,.3,(39,55,91));line([(-.72,0),(-.25,0)],(35,51,82),13);line([(-.48,-.24),(-.48,.24)],(35,51,82),13)
            for x,y in ((.5,-.22),(.72,0),(.5,.22),(.28,0)):ellipse(x,y,.09,.09,fill=accent2)
        elif kind=="calendar":
            rect(-.86,-.82,.86,.92,(237,243,255),accent,22);rect(-.86,-.82,.86,-.4,accent2)
            d.text(xy(0,.18),"08",font=font(int(r*.9)),anchor="mm",fill=(29,42,76))
        d.text((cx,int(h*.10)),title,font=font(30 if w==720 else 36),anchor="mm",fill=(240,247,255))
        d.text((cx,int(h*.15)),"PÍXEL FEROZ  /  EXPLICADO",font=font(17),anchor="mm",fill=accent)
        f=font(46 if w==720 else 54)
        while d.textlength(label,font=f)>w*.90:f=font(f.size-2)
        d.text((cx,int(h*.69)),label,font=f,anchor="mm",fill=(250,251,255),stroke_width=1)
        d.text((cx,int(h*.75)),"ILUSTRACIÓN EDITORIAL · NO ES CAPTURA",font=font(18 if w==720 else 22),anchor="mm",fill=accent)
        d.text((int(w*.05),int(h*.91)),f"{i+1:02d}",font=font(22),fill=(170,185,213))
        p=destino/f"pf157_{i:03}.png";im.save(p)
        recursos.append((p,"Ilustración original de Píxel Feroz; no es gameplay ni interfaz real"))
    return recursos

def verificar_montaje(plan,video,escenas,miniatura,destino):
    if not activo(plan["tema_id"]):raise RuntimeError("PF-157: fuera de modo editorial")
    from auditoria_pf126 import comprobar_mp4
    if not escenas or any(s["medio"]!="foto" or not str(s.get("credito","")).startswith("Ilustración original") for s in escenas):
        raise RuntimeError("PF-157: escena sin ilustración propia")
    resultados=comprobar_mp4(video,escenas)
    verificar_portadas([miniatura])
    with open(video,"rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    data={"tema":plan["tema_id"],"video_sha256":sha,"modo":"ilustraciones_originales_no_gameplay","fotogramas":resultados,"revision_humana_pendiente":True}
    Path(destino).write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
    return data

def verificar_portadas(paths):
    hs=set()
    for p in paths:
        p=Path(p)
        with Image.open(p) as im:
            if min(im.size)<400 or max(ImageStat.Stat(im.convert("RGB")).stddev)<12:
                raise RuntimeError("PF-157: portada vacía o pequeña")
            hs.add(hashlib.sha256(im.convert("RGB").tobytes()).hexdigest())
    if len(hs)!=len(paths):raise RuntimeError("PF-157: miniaturas repetidas")
