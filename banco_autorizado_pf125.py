"""PF-125: bancos de material autorizado reutilizables, con asignación expresa.
La configuración permanece en PF_IMAGENES_JSON (Secret). No descarga nada ni
deduce derechos de una URL oficial. Se mantiene el formato antiguo por tema.
"""
from datetime import date
from urllib.parse import urlsplit

def seleccionar(datos,tema):
    if tema.startswith("historia-gtavi-"):
        return datos.get(tema,[])
    asignaciones=datos.get("__asignaciones__",{})
    bancos=datos.get("__bancos__",{})
    if not isinstance(asignaciones,dict) or not isinstance(bancos,dict):
        raise ValueError("PF-125: bancos/asignaciones no válidos")
    if tema not in asignaciones:
        return datos.get(tema,[])
    if tema in datos:
        raise ValueError("PF-125: asignación ambigua (tema y banco)")
    a=asignaciones[tema]
    if not isinstance(a,dict) or not isinstance(a.get("banco"),str):
        raise ValueError("PF-125: asignación inválida")
    banco=bancos.get(a["banco"])
    if not isinstance(banco,dict) or not isinstance(banco.get("juego"),str) or not banco["juego"].strip():
        raise ValueError("PF-125: banco sin juego o plataforma")
    recursos=banco.get("recursos")
    ids=a.get("recursos")
    if not isinstance(recursos,dict) or not isinstance(ids,list) or not 1<=len(ids)<=10 or not all(isinstance(x,str) for x in ids) or len(set(ids))!=len(ids):
        raise ValueError("PF-125: selección explícita de recursos inválida")
    salida=[]
    for ident in ids:
        f=recursos.get(ident)
        if not isinstance(f,dict) or f.get("derechos_confirmados") is not True:
            raise ValueError("PF-125: recurso sin derechos confirmados")
        if f.get("origen") not in ("propio","licenciado","oficial_autorizado") or f.get("uso_comercial") is not True:
            raise ValueError("PF-125: se exige permiso para uso comercial")
        if f.get("juego")!=banco["juego"]:
            raise ValueError("PF-125: recurso de otro juego o plataforma")
        permitidos=f.get("temas_autorizados")
        if not isinstance(permitidos,list) or tema not in permitidos:
            raise ValueError("PF-125: tema no autorizado para el recurso")
        permiso=urlsplit(f.get("evidencia_permiso",""))
        if permiso.scheme!="https" or not permiso.hostname or permiso.username or permiso.password:
            raise ValueError("PF-125: referencia del permiso ausente")
        vence=f.get("vigente_hasta")
        if vence and date.fromisoformat(vence)<date.today():
            raise ValueError("PF-125: permiso caducado")
        salida.append(f.copy())
    return salida
