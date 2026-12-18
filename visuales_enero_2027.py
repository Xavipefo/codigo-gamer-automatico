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
    "pf-enero27-general-03": {
        "cabecera": "REGALOS GAMING DE REYES",
        "etiquetas": ["MANDO EXTRA","AURICULARES","TARJETA DIGITAL",
                      "BASE DE CARGA","JUEGO COOPERATIVO","COMPATIBILIDAD",
                      "EDAD RECOMENDADA","PRESUPUESTO"],
        "concepto": "regalos",
    },
    "pf-enero27-general-16": {
        "cabecera": "DIFICULTAD ADAPTATIVA",
        "etiquetas": ["PRECISIÓN","RESPUESTA DEL JUEGO","RETO",
                      "NUEVAS NOTAS","AYUDAS","PARTIDAS","OPCIONES","LÍMITES"],
        "concepto": "adaptativa",
    },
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
    "pf-enero27-general-05": {
        "cabecera": "CONFIGURA TU CONSOLA",
        "etiquetas": ["ACTUALIZACIONES", "CUENTAS", "PRIVACIDAD", "HDR",
                      "AUDIO 3D", "CONTROL PARENTAL", "PANTALLA", "SEGURIDAD"],
        "concepto": "setup",
    },
    "pf-enero27-general-06": {
        "cabecera": "COOPERATIVOS PARA REYES",
        "etiquetas": ["IT TAKES TWO", "SPLIT FICTION", "OVERCOOKED! 2",
                      "DOS JUGADORES", "MODO LOCAL", "PASE DE AMIGO",
                      "COOPERACIÓN", "ELEGIR PLATAFORMA"],
        "concepto": "cooperativo",
    },
    "pf-enero27-general-14": {
        "cabecera": "ROGUELIKE VS ROGUELITE",
        "etiquetas": ["NUEVA PARTIDA", "REINTENTOS", "MORIR Y VOLVER",
                      "PROGRESO", "METAPROGRESIÓN", "AZAR", "DIFERENCIAS", "ESTILOS"],
        "concepto": "rogue",
    },
    "pf-enero27-general-15": {
        "cabecera": "SONIDO ESPACIAL",
        "etiquetas": ["DIRECCIÓN", "ALTURA", "DISTANCIA", "PASOS",
                      "AURICULARES", "AUDIO 3D", "MOVIMIENTO", "CONFIGURAR"],
        "concepto": "audio",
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


def dibujar_concepto(d,concepto,indice,acento):
    # Diagramas originales que explican relaciones, sin marcas ni capturas.
    if concepto=="regalos":
        for k in range(3):
            cx=175+k*185
            y=430+(k%2)*35
            d.rounded_rectangle((cx-60,y,cx+60,y+115),radius=17,fill=(38+18*k,69+12*k,105+15*k),outline=acento,width=5)
            d.rectangle((cx-12,y,cx+12,y+115),fill=ROSA)
            d.rectangle((cx-60,y+34,cx+60,y+55),fill=CIAN)
            d.arc((cx-56,y-42,cx+10,y+32),10,340,fill=BLANCO,width=7)
            d.arc((cx-10,y-42,cx+56,y+32),200,520,fill=BLANCO,width=7)
        d.text((360,800),"COMPARA ANTES DE REGALAR",anchor="mm",font=font(25),fill=BLANCO)
    elif concepto=="adaptativa":
        for k in range(6):
            x0=103+k*100
            h=70+((k*3+indice)%6)*45
            d.rounded_rectangle((x0,675-h,x0+72,675),radius=15,fill=CIAN if k%2 else AZUL)
            d.ellipse((x0+20,675-h-40,x0+55,675-h-5),fill=ROSA)
        d.line((103,675,676,675),fill=BLANCO,width=6)
        d.text((360,795),"RETO  ↔  RESULTADOS",anchor="mm",font=font(29),fill=BLANCO)
    elif concepto=="setup":
        d.rounded_rectangle((130,350,590,700),radius=35,fill=(32,55,91),outline=acento,width=8)
        d.rounded_rectangle((168,380,552,570),radius=20,fill=(16,34,60))
        d.text((360,470),"AJUSTES",anchor="mm",font=font(43),fill=BLANCO)
        for k in range(4):
            col=(CIAN,ROSA,AZUL,CIAN)[(k+indice)%4]
            d.rounded_rectangle((183+k*88,607,243+k*88,660),radius=12,fill=col)
    elif concepto=="cooperativo":
        for k in range(2):
            cx=216+k*288;cy=525
            d.rounded_rectangle((cx-120,cy-65,cx+120,cy+105),radius=56,fill=(39,61,97),outline=CIAN if k==0 else ROSA,width=7)
            d.line((cx-78,cy+20,cx-18,cy+20),fill=BLANCO,width=10)
            d.line((cx-48,cy-10,cx-48,cy+50),fill=BLANCO,width=10)
            for x,y in ((cx+58,cy),(cx+83,cy+28)):
                d.ellipse((x-10,y-10,x+10,y+10),fill=BLANCO)
        d.line((360,370,360,470),fill=acento,width=7)
        d.text((360,760),"JUGAR JUNTOS",anchor="mm",font=font(39),fill=BLANCO)
    elif concepto=="rogue":
        for k in range(5):
            cy=410+k*85
            l=120+((k*3+indice)%3)*45
            d.rounded_rectangle((360-l,cy,360+l,cy+53),radius=16,outline=acento if k==indice%5 else (75,116,150),width=5,fill=(26,46,74))
            if k<4: d.line((360,cy+53,360,cy+85),fill=BLANCO,width=4)
        d.text((360,835),"REINTENTAR  →  APRENDER",anchor="mm",font=font(27),fill=BLANCO)
    elif concepto=="audio":
        cx,cy=360,565
        d.ellipse((cx-85,cy-85,cx+85,cy+85),fill=(43,77,114),outline=BLANCO,width=5)
        for k in range(9):
            ang=k*2*math.pi/9+indice*.075
            x0=cx+110*math.cos(ang); y0=cy+110*math.sin(ang)
            x1=cx+225*math.cos(ang); y1=cy+225*math.sin(ang)
            d.line((x0,y0,x1,y1),fill=acento if k%2 else AZUL,width=7)
            d.ellipse((x1-10,y1-10,x1+10,y1+10),fill=CIAN)
        d.text((360,840),"EL SONIDO TIENE POSICIÓN",anchor="mm",font=font(26),fill=BLANCO)


LARGOS = {
    "pf-enero27-largo-evolucion-graficos": {
        "titulo": "EVOLUCIÓN DE LOS GRÁFICOS",
        "etiquetas": ["ERA DE PÍXELES", "SPRITES Y SCROLL", "PRIMEROS POLÍGONOS",
                      "TEXTURAS 3D", "LUCES Y SOMBRAS", "SHADERS",
                      "ALTA DEFINICIÓN", "RAY TRACING", "ESCALADO", "SIGUIENTE ETAPA"],
        "concepto": "grafico",
    },
    "pf-enero27-largo-evolucion-sonido": {
        "titulo": "EVOLUCIÓN DEL SONIDO",
        "etiquetas": ["8 BITS", "SÍNTESIS", "MÚSICA DE VIDEOJUEGOS",
                      "AUDIO DIGITAL", "ENTORNOS 3D", "SURROUND",
                      "AUDIO BINAURAL", "SONIDO ESPACIAL", "MEZCLA DINÁMICA", "FUTURO DEL AUDIO"],
        "concepto": "audio",
    },
}

def crear_largo(tema_id, directorio, formato, cantidad, escenas=None):
    if tema_id not in LARGOS:
        return []
    if formato!="largo":
        raise ValueError("PF-ENERO: el banco de documentales es solo horizontal")
    cfg=LARGOS[tema_id]
    directorio=Path(directorio)
    directorio.mkdir(parents=True,exist_ok=True)
    total=max(10,cantidad)
    recursos=[]
    for i in range(total):
        w,h=1280,720
        im=Image.new("RGB",(w,h),(9,17,35))
        d=ImageDraw.Draw(im)
        acento=(CIAN,ROSA,AZUL)[i%3]
        for x in range(0,w,70):
            d.line((x,0,x,h),fill=(18,30,51),width=1)
        for y in range(0,h,60):
            d.line((0,y,w,y),fill=(18,30,51),width=1)
        d.rounded_rectangle((45,32,1235,115),radius=17,fill=(22,43,69),outline=acento,width=4)
        d.text((640,72),cfg["titulo"],anchor="mm",font=font(42),fill=BLANCO)
        etiqueta=cfg["etiquetas"][i%len(cfg["etiquetas"])]
        d.text((640,157),etiqueta,anchor="mm",font=font(42),fill=acento)
        d.rounded_rectangle((72,215,1208,562),radius=24,fill=(20,38,64),outline=(72,111,148),width=3)
        if cfg["concepto"]=="grafico":
            # Diagramas de resolución, líneas, polígonos y luz sin escenas de terceros.
            lado=18+(i%6)*12
            for fila in range(0,200,lado):
                for col in range(0,360,lado):
                    r=(fila//lado+col//lado+i)%9
                    d.rectangle((125+col,264+fila,125+col+lado-3,264+fila+lado-3),
                      fill=(36+r*13,57+r*12,98+r*10))
            d.polygon([(690,462),(900,240),(1110,459)],fill=(44,79,119),outline=acento,width=7)
            d.polygon([(690,462),(900,240),(890,500)],fill=(24,46,77),outline=AZUL,width=3)
            for k in range(6):
                d.line((700+k*67,475,800+k*46,276),fill=(75+k*10,130,185),width=3)
            d.text((315,514),"PÍXELES",anchor="mm",font=font(26),fill=BLANCO)
            d.text((895,518),"GEOMETRÍA Y LUZ",anchor="mm",font=font(26),fill=BLANCO)
        else:
            # Onda sonora generada con fórmula propia: ilustración, NO música.
            for k in range(3):
                x0=170
                y0=315+k*87
                puntos=[]
                for x in range(170,1120,5):
                    ang=(x-x0)/25+i*0.25
                    y=y0+round((17+6*k+3*(i%4))*math.sin(ang))
                    puntos.append((x,y))
                d.line(puntos,fill=(acento if k==1 else (104,152,196)),width=5)
                d.line((x0,y0,1115,y0),fill=(43,73,102),width=2)
            d.text((640,522),"FRECUENCIA  ·  INTENSIDAD  ·  ESPACIO",anchor="mm",font=font(26),fill=BLANCO)
        d.text((640,605),"GRÁFICO EXPLICATIVO ORIGINAL · NO ES GAMEPLAY",anchor="mm",font=font(21),fill=(171,201,224))
        d.rounded_rectangle((130,653,1150,670),radius=8,fill=(35,59,86))
        d.rounded_rectangle((130,653,130+round(1020*(i+1)/total),670),radius=8,fill=acento)
        target=directorio/("pfenero_largo_"+str(i).zfill(3)+".png")
        im.save(target)
        recursos.append((target,"Ilustración horizontal original propia de Píxel Feroz; sin capturas, audio ni marcas de terceros"))
    return recursos

def crear(tema_id, directorio, formato, cantidad, escenas=None):
    if tema_id in LARGOS:
        return crear_largo(tema_id,directorio,formato,cantidad,escenas)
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
        elif cfg["concepto"] in ("setup","cooperativo","rogue","audio","regalos","adaptativa"):
            dibujar_concepto(d,cfg["concepto"],i,acento)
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
