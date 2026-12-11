"""Restricciones de titulares verificadas para la producción automática."""
from banco_multimedia_pf127 import normalizar_id

# Team Salvato, política de IP, sección Use of AI (revisada 2026-12-11).
# No enviar activos oficiales a servicios de IA generativa. No monetizar
# obras de fans creadas principalmente mediante IA generativa.
FUENTE_DDLC="https://teamsalvato.com/ip-guidelines"

def comprobar_produccion_ia(tema_id):
    ident=normalizar_id(tema_id).casefold()
    if ident=="pf-nav26-xbox-gamepass-dic" or "doki-doki" in ident or "ddlc" in ident:
        raise RuntimeError("PF-138: tema incluye DDLC; requiere flujo editorial manual sin IA generativa o autorización específica")
    return True
