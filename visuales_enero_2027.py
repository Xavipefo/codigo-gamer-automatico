"""PF enero 2027: banco de ilustraciones originales para conceptos técnicos.

Ilustraciones propias creadas con primitivas Pillow: sin gameplay, screenshots,
logos, marcas de terceros, fotografías ni música. Cada escena representa
conceptos tecnológicos, nunca demuestra rendimiento real de un videojuego.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import hashlib

TEMAS = {
    "pf-enero27-general-04": {
        "cabecera": "ELEGIR MONITOR",
        "etiquetas": ["RESOLUCIÓN", "FRECUENCIA", "TIPO DE PANEL",
                      "VRR", "HDR", "CONECTORES", "TAMAÑO", "PRESUPUESTO"],
        "concepto": "monitor",
    },
    "pf-enero27-general-10": {
        "cabecera": "HDR EN VIDEOJUEGOS",
        "etiquetas": ["RANGO DINÁMICO", "LUCES", "SOMBRAS", "COLOR",
                      "CALIBRACIÓN", "COMPATIBILIDAD", "ESCENAS", "AJUSTES"],
        "concepto": "hdr",
    },
    "pf-enero27-general-11": {
        "cabecera": "ESCALADO DE IMAGEN",
        "etiquetas": ["RENDER INTERNO", "PÍXELES", "RECONSTRUCCIÓN", "TEMPORAL",
                      "CALIDAD", "RENDIMIENTO", "DLSS Y FSR", "LÍMITES"],
        "concepto": "upscaling",
    },
}

FONDO = (8, 15, 32)
CIAN = (58, 224, 219)
ROSA = (245, 89, 173)
AZUL = (111, 160, 253)
BLANCO = (244, 249, 255)


def font(sz, bold=True):
    ruta = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(ruta, sz)


def ajustar(d, texto, ancho, size=48):
    while size > 19 and d.textlength(texto, font=font(size)) > ancho:
        size -= 2
    return font(size)


def dibujar_monitor(d, indice, acento):
    # Recreación geométrica original del dispositivo; no representa un producto real.
    x0,y0,x1,y1=90,300,630,730
    d.rounded_rectangle((x0,y0,x1,y1),radius=30,fill=(32,46,74),outline=acento,width=8)
    d.rounded_rectangle((x0+22,y0+22,x1-22,y1-55),radius=12,fill=(17,28,49))
    for k in range(10):
        y=y0+40+k*30
        d.line((x0+35,y,x1-35,y),fill=((17+k*2),(38+k*5),(65+k*4)),width=5)
    d.ellipse((300,395,450,545),fill=(34,76,108),outline=CIAN,width=10)
    d.line((360,730,360,802),fill=BLANCO,width=20)
    d.rounded_rectangle((250,800,470,826),radius=10,fill=(119,139,170))
    if indice%4==0:
        d.text((360,610),"1440p / 4K",font=font(31),anchor="mm",fill=BLANCO)
    elif indice%4==1:
        d.text((360,610),"60 / 120 Hz",font=font(31),anchor="mm",fill=BLANCO)
    elif indice%4==2:
        for k in range(5): d.rectangle((160+k*70,610,204+k*70,665),fill=(40+30*k,65+20*k,115+17*k))
    else:
        d.arc((230,468,500,700),30,300,fill=ROSA,width=10)
        d.text((360,620),"VRR",font=font(38),anchor="mm",fill=BLANCO)


def dibujar_hdr(d,indice,acento):
    # Comparación ilustrativa (NO captura real ni medición técnica).
    for k in range(2):
        x0=65+k*330; x1=x0+280
        d.rounded_rectangle((x0,325,x1,725),radius=18,fill=(21,32,55),outline=acento if k else (95,111,136),width=5)
        for z in range(20):
            xx=x0+20+(z%5)*49
            yy=350+(z//5)*70
            fuerza=(z+(indice*3))%20
            if k==0: color=(45+fuerza*4,50+fuerza*3,67+fuerza*3)
            else: color=(14+fuerza*10,26+fuerza*8,44+fuerza*8)
            d.rounded_rectangle((xx,yy,xx+40,yy+58),radius=8,fill=tuple(min(255,v) for v in color))
        d.text(((x0+x1)//2,755),"SDR" if k==0 else "HDR",font=font(37),anchor="mm",fill=BLANCO)
    d.text((360,855),"COMPARACIÓN ILUSTRATIVA",font=font(20),anchor="mm",fill=(165,195,222))


def dibujar_escalado(d,indice,acento):
    # Diagrama didáctico original de una reconstrucción de imagen.
    sizes=(7,12)
    for k,size in enumerate(sizes):
        left=60 if k==0 else 417
        top=385
        area=230
        block=area//size
        for row in range(size):
            for col in range(size):
                v=(row*3+col*5+indice)%14
                fill=(22+v*12,56+v*8,100+v*8)
                d.rectangle((left+col*block,top+row*block,
                             left+(col+1)*block-2,top+(row+1)*block-2),fill=tuple(min(255,x) for x in fill))
        d.text((left+area//2,680),"MENOS PÍXELES" if k==0 else "RECONSTRUIDA",font=ajustar(d,"MENOS PÍXELES" if k==0 else "RECONSTRUIDA",235,23),anchor="mm",fill=BLANCO)
    d.line((322,500,402,500),fill=acento,width=14)
    d.polygon([(396,483),(426,500),(396,517)],fill=acento)
    d.text((360,805),"ESQUEMA · NO ES GAMEPLAY",font=font(22),anchor="mm",fill=(178,207,230))


def crear(tema_id, directorio, formato, cantidad, escenas=None):
    if tema_id not in TEMAS:
        return []
    if formato!="short":
        raise ValueError("PF-ENERO: solo se permite formato short")
    cfg=TEMAS[tema_id]
    directorio=Path(directorio)
    directorio.mkdir(parents=True,exist_ok=True)
    recursos=[]
    etiquetas=cfg["etiquetas"]
    for i in range(max(6,cantidad)):
        w,h=720,1280
        im=Image.new("RGB",(w,h),FONDO)
        d=ImageDraw.Draw(im)
        acento=(CIAN,ROSA,AZUL)[i%3]
        for j in range(0,h,42):
            d.line((0,j,w,j),fill=(15+j//300,28+j//300,51+j//240),width=1)
        d.rounded_rectangle((32,28,688,100),radius=22,fill=(18,38,61),outline=acento,width=3)
        d.text((360,62),"PÍXEL FEROZ  /  TECNOLOGÍA GAMING",anchor="mm",font=font(22),fill=BLANCO)
        d.text((360,165),cfg["cabecera"],anchor="mm",font=ajustar(d,cfg["cabecera"],620,39),fill=BLANCO)
        tema_etiqueta=etiquetas[i%len(etiquetas)]
        d.text((360,237),tema_etiqueta,anchor="mm",font=ajustar(d,tema_etiqueta,620,48),fill=acento)
        if cfg["concepto"]=="monitor":
            dibujar_monitor(d,i,acento)
        elif cfg["concepto"]=="hdr":
            dibujar_hdr(d,i,acento)
        elif cfg["concepto"]=="upscaling":
            dibujar_escalado(d,i,acento)
        d.rounded_rectangle((42,930,678,1062),radius=22,fill=(22,42,66),outline=(72,111,146),width=2)
        d.text((360,972),"EXPLICACIÓN VISUAL",anchor="mm",font=font(31),fill=BLANCO)
        d.text((360,1020),tema_etiqueta,anchor="mm",font=ajustar(d,tema_etiqueta,580,29),fill=acento)
        d.text((360,1125),"ILUSTRACIÓN ORIGINAL · NO ES GAMEPLAY",anchor="mm",font=font(17),fill=(165,184,207))
        d.rounded_rectangle((55,1175,665,1191),radius=7,fill=(37,65,90))
        d.rounded_rectangle((55,1175,55+round(610*(i+1)/max(6,cantidad)),1191),radius=7,fill=acento)
        destino=directorio/("pfenero_"+str(i).zfill(3)+".png")
        im.save(destino)
        recursos.append((destino,"Ilustración original propia de Píxel Feroz; sin material protegido de terceros"))
    return recursos
