"""Ilustraciones originales específicas de las noticias PF-119, no gameplay.
No descarga ni reutiliza capturas de otros videojuegos.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib

TEMAS = {
    "steam-familias": ("STEAM FAMILIES", ("Biblioteca compartida", "Juegos compatibles", "Partidas simultáneas", "Controles parentales"), "biblioteca"),
    "nintendo-prestamo": ("TARJETAS VIRTUALES", ("Grupo familiar", "Préstamo de 14 días", "Tarjeta digital", "Devolver juego"), "biblioteca"),
    "ps-remote-pc": ("PS REMOTE PLAY", ("Activar uso a distancia", "Misma cuenta", "PC o Mac", "Conexión de red"), "nube"),
    "xbox-play-anywhere": ("XBOX PLAY ANYWHERE", ("Juego digital compatible", "Consola Xbox", "PC Windows", "Contenido descargable"), "racha"),
    "minecraft-modos": ("MODOS DE MINECRAFT", ("Construcción creativa", "Recursos", "Supervivencia", "Exploración"), "bloques"),

    "minecraft-guia-deep-freeze": ("GUÍA DEEP FREEZE", ("Cuevas de hielo", "Cristales luminosos", "Carámbanos", "Bolas de hielo", "Congelación", "Armadura de cuero", "Construcción", "Lista musical"), "hielo"),
    "ps-wrapup": ("TU AÑO EN PLAYSTATION", ("Juegos favoritos", "Horas de juego", "Trofeos", "Hasta el 8 de enero"), "estadisticas"),
    "xbox-gamepass-dic": ("GAME PASS DICIEMBRE", ("There Are No Ghosts at the Grand", "Schedule I", "Doki Doki Literature Club Plus", "Consulta tu suscripción"), "biblioteca"),
    "minecraft-frostbite": ("FROSTBITE", ("Variante de zombi", "Bolas de hielo", "Inmune a congelación", "Java y Bedrock"), "hielo"),
    "xbox-devkit": ("DESARROLLO EN XBOX", ("Consola comercial", "Modo de desarrollo", "Pruebas", "Sombreadores precompilados"), "racha"),
    "fortnite-infinite": ("FORTNITE INFINITE", ("Victoria", "Nueva partida", "Equipamiento", "Racha"), "racha"),
    "minecraft-hielo": ("DEEP FREEZE", ("Hielo compacto", "Nieve", "Calcita", "Pilares"), "hielo"),
    "psplus-mensuales": ("JUEGOS MENSUALES", ("Tony Hawk 3+4", "Dragon Ball Xenoverse 2", "Amnesia: The Bunker", "Hasta el 4 de enero"), "biblioteca"),
    "psplus-catalogo": ("CATÁLOGO DE DICIEMBRE", ("Astro Bot", "Mass Effect Legendary Edition", "Dynasty Warriors: Origins", "Consulta tu suscripción"), "biblioteca"),
    "fortnite-crew": ("FORTNITE CREW", ("1.000 paVos iniciales", "Hasta 1.600 tras doce meses", "Experiencia adicional", "Cambios en atuendos"), "recompensas"),
    "psportal": ("PLAYSTATION PORTAL", ("Conexión a internet", "PS Plus Premium", "Juegos compatibles", "Control parental"), "nube"),
    "fortnite-guia": ("GUÍA FORTNITE INFINITE", ("Victoria", "Racha", "Barrier Bay", "Zonas seguras", "Primera persona", "SpriteDeck", "Recompensas", "Pausa"), "racha"),
    "suscripciones-guia": ("JUEGOS EN NAVIDAD", ("Juegos mensuales", "Catálogo", "Biblioteca", "Juego en la nube", "Xbox Play Anywhere", "Retrocompatibilidad", "Comprueba condiciones"), "biblioteca"),
}

def etiqueta_escena(escena,etiquetas,titulo):
    import re,unicodedata
    def tokens(t):
        t="".join(c for c in unicodedata.normalize("NFKD",str(t).casefold()) if not unicodedata.combining(c))
        return {p for p in re.findall(r"[a-z0-9]+",t) if len(p)>=4}
    palabras=tokens(escena.get("texto",""))
    opciones=[(len(palabras&tokens(e)),i,e) for i,e in enumerate(etiquetas)]
    n,_,e=max(opciones,default=(0,0,titulo))
    # Si no coincide ninguna etiqueta, no inventar una relación con otra escena.
    return e if n else titulo

def crear(tema_id, directorio, formato, cantidad, escenas=None):
    clave = tema_id.removeprefix("pf-nav26-")
    if clave not in TEMAS:
        return []
    titulo, etiquetas, estilo = TEMAS[clave]
    directorio=Path(directorio)
    directorio.mkdir(parents=True,exist_ok=True)
    w,h=(720,1280) if formato=="short" else (1280,720)
    def font(n):
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n)
    recursos=[]
    for i in range(max(4,cantidad)):
        im=Image.new("RGB",(w,h),(12,20,38))
        d=ImageDraw.Draw(im)
        acento=((58,222,215),(111,151,255),(239,108,184),(241,196,83))[i%4]
        for j in range(0,h,36):
            d.line((0,j,w,j),fill=(19,33,53),width=1)
        titulo_font=font(30 if w==720 else 38)
        while d.textlength(titulo,font=titulo_font)>w*.86 and titulo_font.size>14:
            titulo_font=font(titulo_font.size-2)
        d.text((w//2,int(h*.13)),titulo,anchor="mm",font=titulo_font,fill=(235,245,255))
        cx,cy=w//2,int(h*.43)
        r=min(w,h)//5
        if estilo=="hielo":
            for k in range(3):
                x=cx+(k-1)*r
                y=cy+(k%2)*30
                d.polygon([(x,y-r//2),(x+r//2,y-r),(x+r,y-r//2),(x+r//2,y)],fill=(175,231,247),outline=(240,251,255))
                d.polygon([(x,y-r//2),(x+r//2,y),(x+r//2,y+r),(x,y+r//2)],fill=(62,139,185))
                d.polygon([(x+r//2,y),(x+r,y-r//2),(x+r,y+r//2),(x+r//2,y+r)],fill=(90,184,220))
        elif estilo=="estadisticas":
            for k in range(4):
                x=int(w*(.13+.19*k))
                d.rounded_rectangle((x,cy-r//2-k*r//5,x+int(w*.14),cy+r//2),radius=10,fill=acento if k==i%4 else (48,82,120))
            d.text((cx,cy+r), "Resumen personal · datos ilustrativos",anchor="mm",font=font(19),fill=(220,235,245))
        elif estilo=="recompensas":
            # Comparación de extremos descritos en el catálogo, no interpolar
            # valores mensuales que no constan en los hechos del guion.
            for k,(valor,rotulo) in enumerate(((1000,"Inicio"),(1600,"Tras 12 meses"))):
                x=int(w*(.22+.35*k))
                y=cy+int(r*.7)-int(r*1.6*valor/1600)
                d.rounded_rectangle((x,y,x+int(w*.19),cy+int(r*.7)),radius=12,fill=acento if k==i%2 else (48,82,120))
                d.text((x+int(w*.095),y-23),f"{valor:,}".replace(",","."),font=font(23),anchor="mm",fill=(245,249,255))
                d.text((x+int(w*.095),cy+int(r*.7)+24),rotulo,font=font(18),anchor="mm",fill=(220,235,245))
        elif estilo=="bloques":
            paso=r//2
            for k in range(3):
                for j in range(2+(k==i%3)):
                    x=cx-r+k*paso
                    y=cy+r//2-j*paso
                    d.rectangle((x,y,x+paso-3,y+paso-3),fill=(65,145,91) if j==0 else (139,107,74),outline=(210,235,208),width=2)
            d.text((cx,cy+r),"Esquema de construcción",font=font(20),anchor="mm",fill=(220,235,245))
        elif estilo=="racha":
            for k in range(3):
                x=int(w*(.23+.27*k))
                d.ellipse((x-r//2,cy-r//2,x+r//2,cy+r//2),outline=acento,width=8,fill=(24,48,70))
                d.text((x,cy),str(k+1),font=font(48),anchor="mm",fill=(245,249,255))
                if k<2:
                    d.line((x+r//2,cy,x+int(w*.27)-r//2,cy),fill=acento,width=8)
        elif estilo=="nube":
            for k in range(3):
                x=cx+(k-1)*r//2
                d.ellipse((x-r//2,cy-r//2,x+r//2,cy+r//2),fill=acento)
            d.rounded_rectangle((cx-r,cy+r//2,cx+r,cy+r+45),radius=22,outline=(240,245,255),width=6)
        else:
            for k in range(3):
                x=int(w*(.13+.25*k))
                d.rounded_rectangle((x,cy-r,x+int(w*.21),cy+r),radius=17,outline=acento if k==i%3 else (85,111,145),width=5,fill=(28,49,76))
                d.ellipse((x+int(w*.065),cy-r//3,x+int(w*.145),cy+r//3),outline=(180,215,235),width=4)
        etiqueta=etiqueta_escena(escenas[i],etiquetas,titulo) if escenas and i<len(escenas) else etiquetas[i%len(etiquetas)]
        f=font(34 if w==720 else 40)
        while d.textlength(etiqueta,font=f)>w*.86 and f.size>18:
            f=font(f.size-2)
        d.text((w//2,int(h*.65)),etiqueta,anchor="mm",font=f,fill=(240,248,255))
        d.text((w//2,int(h*.72)),"ILUSTRACIÓN ORIGINAL · NO ES GAMEPLAY",anchor="mm",font=font(17),fill=(155,178,204))
        ruta=directorio/f"explicacion_{i:03}.png"
        im.save(ruta)
        recursos.append((ruta,"Ilustración original de Píxel Feroz"))
    return recursos
