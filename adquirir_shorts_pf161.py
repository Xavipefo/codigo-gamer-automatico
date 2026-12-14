"""PF-161: descubrimiento de material visual por artículo, solo revisión privada.
No concede derechos ni descarga vídeos de terceros. Conserva fuente y SHA.
"""
import concurrent.futures,hashlib,html,io,re,urllib.parse,socket,ipaddress
from PIL import Image
from adquirir_referencias_pf139 import Parser,obtener
from visuales_autorizados import _validar_url_descarga

FORT={
"https://www.destructoid.com/all-weapons-and-loot-in-fortnite-infinite-chapter-8-season-1/?rp=1&rw=c&src=recirc":{"www.destructoid.com","destructoid.com","cdn.destructoid.com"},
"https://www.destructoid.com/how-to-get-infinite-weapons-in-fortnite-chapter-8-season-1/?rp=2&rw=c&src=recirc":{"www.destructoid.com","destructoid.com","cdn.destructoid.com"},
"https://games.gg/fortnite/guides/fortnite-infinite-weapons-new-unvaulted-guns/":{"games.gg","cdn.games.gg","images.games.gg","assets.games.gg"},
"https://games.gg/fortnite/guides/fortnite-infinite-best-loadout/":{"games.gg","cdn.games.gg","images.games.gg","assets.games.gg"},
"https://www.dexerto.com/fortnite/where-to-find-all-mythic-weapons-in-fortnite-2741234/":{"www.dexerto.com","cdn.dexerto.com","editors.dexerto.com"},
"https://fortnitetracker.com/article/2450/":{"fortnitetracker.com","cdn.tracker.gg","cdn.fortnitetracker.com","trackercdn.com","cdn.trackercdn.com"},
"https://unplayed.gg/blog/fortnite-infinite-weapons":{"unplayed.gg","cdn.unplayed.gg"},
"https://fortniteinsider.gg/weapons/":{"fortniteinsider.gg","cdn.fortnite-api.com","media.fortnite-api.com","fortnite-api.com"},
"https://fninfinite.wiki/weapons-and-mythics":{"fninfinite.wiki"},
}
PS={
"https://blog.es.playstation.com/2026/12/08/revivid-vuestro-ano-de-gaming-con-playstation-wrap-up-2026-disponible-a-partir-de-esta-semana":{"blog.es.playstation.com","blog.playstation.com","i0.wp.com","i1.wp.com","i2.wp.com"},
"https://blog.latam.playstation.com/2026/12/09/revive-tu-ano-de-juego-con-el-resumen-de-2026-de-playstation-disponible-esta-semana/":{"blog.latam.playstation.com","blog.playstation.com","i0.wp.com","i1.wp.com","i2.wp.com"},
"https://blog.playstation.com/2026/12/08/relive-your-year-of-gaming-with-playstation-wrap-up-2026-available-starting-this-week/":{"blog.playstation.com","i0.wp.com","i1.wp.com","i2.wp.com"},
"https://www.pushsquare.com/news/2026/12/playstation-wrap-up-2026-available-now-share-your-year-in-gaming":{"www.pushsquare.com","images.pushsquare.com"},
"https://www.techradar.com/gaming/your-year-in-gaming-all-wrapped-up-playstation-2026-wrap-up-will-roll-out-across-the-next-few-days-to-avoid-going-down-like-last-year":{"www.techradar.com","cdn.mos.cms.futurecdn.net"},
"https://insider-gaming.com/playstation-wrap-up-2026/":{"insider-gaming.com"},
"https://www.infobae.com/tecno/2026/12/11/playstation-wrap-up-2026-como-ver-tu-resumen-anual-de-ps5-y-ps4/":{"www.infobae.com","www.infobae.com","cloudfront-us-east-1.images.arcpublishing.com","s3.amazonaws.com"},
"https://www.playstationlifestyle.net/2026/12/08/playstation-wrap-up-2026-how-to-check-gaming-stats/":{"www.playstationlifestyle.net"},
}
# PF-162: guías de diciembre verificadas, con capturas específicas de invasiones, botín y cámaras acorazadas.
for url in (
    "https://beebom.com/how-to-get-fortnite-infinite-tier-weapons/",
    "https://beebom.com/fortnite-loot-pool-vaulted-unvaulted-weapons/",
    "https://beebom.com/fortnite-infinite-vaults-towers-locations/amp/",
    "https://beebom.com/fortnite-infinite-chest-locations/",
    "https://beebom.com/fortnite-infinite-season-1-patch-notes/",
    "https://beebom.com/fortnite-december-10-hotfix-buffs-marvel-weapons/",
):
    FORT[url]={"beebom.com","cdn.beebom.com","images.beebom.com","www.beebom.com"}
for url in (
    "https://www.destructoid.com/all-infinite-vault-and-tower-locations-in-fortnite-infinite-chapter-8-season-1/",
    "https://www.destructoid.com/how-to-become-infinite-in-fortnite/",
    "https://www.destructoid.com/when-should-you-continue-your-run-in-fortnite/",
    "https://www.destructoid.com/how-to-get-infinite-weapons-in-fortnite-chapter-8-season-1/",
    "https://www.destructoid.com/all-weapons-and-loot-in-fortnite-infinite-chapter-8-season-1/",
):
    FORT[url]={"www.destructoid.com","destructoid.com","cdn.destructoid.com","www.destructoid.com/wp-content"}
FORT["https://www.gamesradar.com/fortnite-new-weapons-unvaulted/"]={"www.gamesradar.com","cdn.mos.cms.futurecdn.net"}
FORT["https://fninfinite.wiki/infinite-vaults"]={"fninfinite.wiki"}
FORT["https://fninfinite.wiki/"]={"fninfinite.wiki"}
FORT["https://fortnitechapter.org/chapter-8/season-1/weapons"]={"fortnitechapter.org"}
FORT["https://fortnitetracker.com/fortnite/articles/fortnite-chapter-8-season-1-new-weapons-stats"]={"fortnitetracker.com","cdn.tracker.gg","cdn.trackercdn.com","trackercdn.com"}
# PF-164: dominios CDN comprobados en los propios artículos.
for page,hosts in FORT.items():
    if urllib.parse.urlsplit(page).hostname=="beebom.com":
        hosts.add("static.beebom.com")
FORT.update({
    "https://beebom.com/how-to-get-fortnite-infinite-tier-weapons/amp/":{"beebom.com","static.beebom.com"},
    "https://fninfinite.wiki/infinite-royale":{"fninfinite.wiki"},
    "https://fninfinite.wiki/weapons-and-mythics":{"fninfinite.wiki"},
    "https://fninfinite.com/weapons":{"fninfinite.com","img.fninfinite.com"},
    "https://fninfinite.com/season-1/secrets":{"fninfinite.com","img.fninfinite.com"},
    "https://games.gg/fortnite/guides/fortnite-infinite-rarity-explained-how-to-get-infinite-rarity-items/":{"games.gg","assets.games.gg"},
    "https://games.gg/fortnite/guides/fortnite-all-pirate-treasure-chest-locations/":{"games.gg","assets.games.gg"},
    "https://www.technerdiness.com/fortnite/fortnite-infinite-vault-tower-locations/":{"www.technerdiness.com"},
    "https://www.technerdiness.com/fortnite/fortnite-infinite-chest-locations/":{"www.technerdiness.com"},
})
DIRECTAS=[
("https://static.beebom.com/wp-content/uploads/2026/12/Infinite-Vault-in-Fortnite.jpg?w=1024","https://beebom.com/how-to-get-fortnite-infinite-tier-weapons/","Captura de cámara Infinite con armas"),
("https://static.beebom.com/wp-content/uploads/2026/12/Player-with-Infinite-weapon-in-Fortnite.jpg?w=1024","https://beebom.com/how-to-get-fortnite-infinite-tier-weapons/","Jugador con arma Infinite dentro de cámara"),
("https://fninfinite.wiki/lpj0/infinite-royale-drop.d9ef310ddf.jpg","https://fninfinite.wiki/infinite-royale","Infinite Royale Run Continued con equipamiento"),
("https://fninfinite.wiki/lpj0/infinite-sprites-vault.a1b6bbaf77.jpg","https://fninfinite.wiki/infinite-vaults","Cofre y sprites en cámara Infinite"),
("https://www.destructoid.com/wp-content/uploads/2026/12/Fortnite-12_6_2026-7_20_58-AM-e1796531983754.png?quality=75&resize=1024%2C576&w=840","https://www.destructoid.com/how-to-get-infinite-weapons-in-fortnite-chapter-8-season-1/","Captura Infinite Invasion con inventario"),
("https://www.destructoid.com/wp-content/uploads/2026/12/Fortnite-12_6_2026-6_43_01-AM-e1796557691226.png?fit=1536%2C864","https://www.destructoid.com/all-infinite-vault-and-tower-locations-in-fortnite-infinite-chapter-8-season-1/","Captura de botín y cofre en Barrier Bay"),
("https://assets.games.gg/fortnite_infinite_rarity_explained_how_to_get_infi_inline_1_7d58eb2bb6_763bdf4ef5.webp","https://games.gg/fortnite/guides/fortnite-infinite-rarity-explained-how-to-get-infinite-rarity-items/","Invasion Level 1 Infinite Arrival"),
("https://assets.games.gg/fortnite_infinite_rarity_explained_how_to_get_infi_inline_2_cf03a5c1b8_a8e9553c12.webp","https://games.gg/fortnite/guides/fortnite-infinite-rarity-explained-how-to-get-infinite-rarity-items/","Entrada de cámara al pie de torre Infinite"),
]
# PF-167: fuentes de la edición 2026, no de resúmenes de otros años.
PS.update({
    "https://blog.es.playstation.com/2026/12/08/revivid-vuestro-ano-de-gaming-con-playstation-wrap-up-2026-disponible-a-partir-de-esta-semana/":{"blog.es.playstation.com","blog.playstation.com","i0.wp.com","i1.wp.com","i2.wp.com"},
    "https://doctorglitch.com/how-to-see-playstation-wrap-up-2026/":{"doctorglitch.com","www.doctorglitch.com","i0.wp.com"},
    "https://everytechever.com/playstation-wrap-up-2026/":{"everytechever.com","www.everytechever.com","i0.wp.com"},
    "https://mp1st.com/news/playstation-wrap-up-2026-launches-this-week":{"mp1st.com","www.mp1st.com","cdn.mp1st.com"},
    "https://www.psxnetwork.com/news/playstation-wrap-up-2026-is-live/":{"www.psxnetwork.com","psxnetwork.com"},
    "https://insider-gaming.com/playstation-wrap-up-2026-2/":{"insider-gaming.com"},
    "https://www.playstationlifestyle.net/2026/12/08/playstation-wrap-up-2026-how-to-check-gaming-stats/xwp_curated_content":{"www.playstationlifestyle.net","cdn.playstationlifestyle.net"},
})
PS_OFICIAL="https://blog.playstation.com/2026/12/08/relive-your-year-of-gaming-with-playstation-wrap-up-2026-available-starting-this-week/"
PS_DIRECTAS=[
    ("https://blog.playstation.com/tachyon/2026/12/"+n,PS_OFICIAL,"Material oficial del artículo Wrap-Up 2026")
    for n in ("796fc186abc54a2faa08bcf0836eaaf04c7ae963.png","929ee8195a1e184f8d9525dbc596f11fce6db1fb.png","1e2b7f43c1c776b9df8b9710735785225ac45a08.png")
]
PAGES={**FORT,**PS}
EPIC={"cdn1.unrealengine.com","cdn2.unrealengine.com","cdn1.epicgames.com","cdn2.epicgames.com","static-assets-prod.epicgames.com","cms-assets.unrealengine.com","fortnite-api.com","media.fortnite-api.com","cdn.fortnite-api.com"}
def permitido(url,page):
    if page not in PAGES:return False
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.username or u.password or u.port not in (443,None):return False
    if u.hostname not in PAGES[page] | (EPIC if page in FORT else set()):return False
    if u.hostname in {"i0.wp.com","i1.wp.com","i2.wp.com"} and "playstation.com/" not in u.path:return False
    if u.hostname=="s3.amazonaws.com" and not u.path.startswith("/arc-anglerfish-arc2-prod-infobae/"):return False
    return True
def credito(url,page):
    if not permitido(url,page):return None
    h=urllib.parse.urlsplit(url).hostname
    if page in PS and ("playstation.com" in h or h in {"i0.wp.com","i1.wp.com","i2.wp.com"}):
        return ("Sony Interactive Entertainment; referencia de Wrap-Up","")
    if page in FORT and h in EPIC:return ("Epic Games; referencia del juego","https://legal.epicgames.com/epicgames/fan-art-policy")
    return ("Referencia de "+urllib.parse.urlsplit(page).hostname+"; derechos pendientes","")
NO=re.compile(r"avatar|favicon|logo|placeholder|newsletter|author|profile|advert|widget|navigation|related|headshot|sponsor|social.icon",re.I)
FORT_KEYS=re.compile(r"fortnite|infinite|weapon|loadout|shotgun|rifle|pistol|mythic|barrier|loot|gameplay|screenshot|dmr|shatterpoint|last.gasp|wall.warden|stormbreaker",re.I)
PS_KEYS=re.compile(r"wrap.?up|playstation|trofe|troph|hours|statistic|gaming|resumen|horas|estad.stic|dual.sense",re.I)
def pagina(page):
    try:
        h=urllib.parse.urlsplit(page).hostname
        if any(not ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(h,443,type=socket.SOCK_STREAM)):return []
        raw=obtener(page,12_000_000).decode("utf-8",errors="replace")
        parser=Parser();parser.feed(raw)
        raw=html.unescape(raw).replace("\\/","/")
        for m in re.finditer(r'https://[^"\s<>\\]+?\.(?:png|jpe?g|webp)(?:\?[^"\s<>\\]*)?',raw,re.I):
            parser.items.append((m.group(0),""))
        candidatos={}
        keys=FORT_KEYS if page in FORT else PS_KEYS
        for url,alt in parser.items:
            url=urllib.parse.urljoin(page,html.unescape(url).strip().rstrip(");,"))
            if page in FORT and url.startswith("https://games.gg/cdn-cgi/image/"):
                match=re.search(r"https?://assets\.games\.gg/[^\s]+",urllib.parse.unquote(url))
                if match:url=match.group(0)
            if not permitido(url,page) or NO.search(url+" "+alt):continue
            u=urllib.parse.urlsplit(url)
            if not u.path.lower().endswith((".jpg",".jpeg",".png",".webp")):continue
            # Priorizar alt de la captura y no el encabezado genérico del artículo.
            score=3*bool(keys.search(alt))+2*bool(keys.search(u.path))+bool(alt.strip())
            if page in FORT:
                score+=4*bool(re.search(r"infinite|vault|chest|weapon|loadout|loot|invasion|screenshot",alt+" "+u.path,re.I))
            elif page in PS:
                score+=6*bool(re.search(r"wrap.?up|summary.card|troph|trofe|horas|hours|stats|resumen|2026.wrap",alt+" "+u.path,re.I))
                if re.search(r"202[0-5].{0,15}wrap|wrap.{0,15}202[0-5]",alt+" "+u.path,re.I):continue
            if re.search(r"-\d{2,4}x\d{2,4}\.",u.path):score-=1
            if re.search(r"resize=|width=|fit=",u.query):score-=1
            k=(u.hostname,u.path)
            if k not in candidatos or score>candidatos[k][0]:candidatos[k]=(score,url,alt[:180])
        filas=sorted(candidatos.values(),reverse=True)[:28]
        print("PF161_PAGINA",page,len(filas),flush=True)
        return [(u,page,e) for _,u,e in filas]
    except (OSError,ValueError) as e:
        print("PF161_PAGINA",page,type(e).__name__,flush=True)
        return []
def archivo(item,tema):
    u,p,e=item
    try:
        if not permitido(u,p):return None
        _validar_url_descarga(u)
        data=obtener(u,8*1024*1024)
        with Image.open(io.BytesIO(data)) as im:
            if min(im.size)<400 or im.width*im.height>18000000:return None
            im.verify()
        return ({"tema":tema,"url":u,"fuente":p,"etiqueta_fuente":e,"sha256":hashlib.sha256(data).hexdigest()},credito(u,p),data)
    except (OSError,ValueError):return None
def adquirir(tema):
    pages=FORT if "fortnite" in tema else PS
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        items=[x for l in pool.map(pagina,pages) for x in l]
        unicos={}
        if "fortnite" in tema:
            unicos.update({u:(u,p,e) for u,p,e in DIRECTAS if permitido(u,p)})
        elif "ps-wrapup" in tema:
            unicos.update({u:(u,p,e) for u,p,e in PS_DIRECTAS if permitido(u,p)})
        for u,p,e in items:
            if u not in unicos or len(e)>len(unicos[u][2]):unicos[u]=(u,p,e)
        rows=[x for x in pool.map(lambda x:archivo(x,tema),list(unicos.values())[:480]) if x]
    vistos=set();out=[]
    for r in rows:
        if r[0]["sha256"] not in vistos and r[1]:
            vistos.add(r[0]["sha256"]);out.append(r)
    print("PF161_NUEVAS_REFERENCIAS",tema,len(out),flush=True)
    return out
