"""Clasificación editorial única para listas y recursos visuales."""
import re

NOMBRES = {
    "minecraft": "Minecraft",
    "fortnite": "Fortnite",
    "gta_vi": "GTA VI",
    "playstation": "PlayStation",
    "xbox": "Xbox",
    "epic": "Epic Games",
    "suscripciones": "Gaming",
    "gaming": "Gaming",
}

def franquicia(tema_id):
    ident=str(tema_id or "").lower()
    if ident.startswith("pf-nav26-"):
        resto=ident.removeprefix("pf-nav26-")
        for pref,clave in (("minecraft","minecraft"),("fortnite","fortnite"),("ps","playstation"),("xbox","xbox"),("epic","epic"),("suscripciones","suscripciones")):
            if resto.startswith(pref):
                return clave
        return "gaming"
    if re.match(r"^(gta6|historia-gtavi-|pf92-|pf109-|pf110-|pf112-|pf114-|pf115-|pf116-|pf117-)", ident):
        return "gta_vi"
    for pref,clave in (("minecraft-","minecraft"),("fortnite-","fortnite"),("epic-gratis-","epic"),("epic-free-","epic"),("playstation-","playstation"),("xbox-","xbox")):
        if ident.startswith(pref):
            return clave
    return "gaming"

def exige_capturas(tema_id):
    from editorial_pf157 import activo
    if activo(tema_id):return False
    return franquicia(tema_id) in {"minecraft","fortnite"}

def nombre(tema_id):
    return NOMBRES[franquicia(tema_id)]
