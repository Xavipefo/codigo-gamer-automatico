"""Asignación idempotente a listas existentes; nunca crea, borra ni publica vídeos."""
import json
import os
from pathlib import Path
from franquicias_pf126 import franquicia
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE=Path(__file__).resolve().parent
SCOPE="https://www.googleapis.com/auth/youtube.force-ssl"

def destinos(tema_id, formato):
    juego=franquicia(tema_id)
    claves=[]
    if juego in ("minecraft","fortnite","gta_vi","playstation","xbox","epic"):
        claves.append(juego)
    if tema_id.startswith("historia-gtavi-"):
        claves.append("historia")
    elif juego != "gta_vi" or formato == "short":
        claves.append("gaming")
    if juego=="suscripciones":
        claves.extend(["playstation","xbox"])
    if formato=="largo":
        claves.append("largos")
    return list(dict.fromkeys(claves))

def listar(api):
    nombres={}
    pagina=None
    while True:
        params=dict(part="id,snippet",mine=True,maxResults=50)
        if pagina:
            params["pageToken"]=pagina
        datos=api.playlists().list(**params).execute()
        for x in datos.get("items",[]):
            nombres.setdefault(x["snippet"]["title"],[]).append(x["id"])
        pagina=datos.get("nextPageToken")
        if not pagina:
            return nombres

def resolver(api, claves):
    cfg=json.loads((BASE/"playlists_pixel_feroz.json").read_text(encoding="utf-8"))
    listas=listar(api)
    salida={}
    for clave in claves:
        titulo=cfg[clave]
        ids=listas.get(titulo,[])
        if len(ids)!=1:
            raise RuntimeError("Lista ausente o ambigua: "+titulo)
        salida[clave]=ids[0]
    return salida

def contiene(api, lista, video):
    respuesta=api.playlistItems().list(part="id",playlistId=lista,videoId=video,maxResults=50).execute()
    return bool(respuesta.get("items"))

def asignar(api, tema_id, formato, video_id):
    listas=resolver(api,destinos(tema_id,formato))
    hechos=[]
    for clave,ident in listas.items():
        if not contiene(api,ident,video_id):
            try:
                api.playlistItems().insert(part="snippet",body={"snippet":{"playlistId":ident,"resourceId":{"kind":"youtube#video","videoId":video_id}}}).execute()
            except Exception:
                # Una respuesta ambigua no autoriza repetir la inserción.
                if not contiene(api,ident,video_id):
                    raise
        if not contiene(api,ident,video_id):
            raise RuntimeError("Inserción no verificada en "+clave)
        hechos.append(clave)
    return hechos

def cliente_listas():
    valor=os.environ.get("YOUTUBE_PLAYLIST_OAUTH_JSON","").strip()
    if not valor:
        raise RuntimeError("Falta YOUTUBE_PLAYLIST_OAUTH_JSON con permiso youtube.force-ssl")
    cred=Credentials.from_authorized_user_info(json.loads(valor),scopes=[SCOPE])
    if not cred.valid:
        cred.refresh(Request())
    if not cred.valid:
        raise RuntimeError("Credencial de listas no válida")
    return build("youtube","v3",credentials=cred,cache_discovery=False)

def completar(resultado):
    # Independiente de la subida: un error de listas no debe ocultar un MP4 ya subido.
    from subir_youtube_privado import verificar_identidad
    try:
        api=cliente_listas()
        verificar_identidad(api)
        resultado["listas_confirmadas"]=asignar(api,resultado["tema_id"],resultado["formato"],resultado["video_id"])
        resultado["listas_estado"]="confirmadas"
    except Exception as e:
        resultado["listas_estado"]="pendientes"
        # Nunca mostrar credenciales, URL firmadas o cuerpo de una respuesta HTTP.
        resultado["listas_incidencia"]=type(e).__name__
        print("::warning::Vídeo registrado en privado; asignación a listas pendiente ("+type(e).__name__+"). No volver a subir.",flush=True)
    return resultado

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--verificar",action="store_true")
    args=p.parse_args()
    if args.verificar:
        from subir_youtube_privado import cliente,verificar_identidad
        api=cliente()
        verificar_identidad(api)
        cfg=json.loads((BASE/"playlists_pixel_feroz.json").read_text(encoding="utf-8"))
        ids=resolver(api,list(cfg))
        print("Listas existentes verificadas:",", ".join(ids))
        return
    ruta=BASE/"salida/youtube_resultado.json"
    resultado=json.loads(ruta.read_text(encoding="utf-8"))
    if resultado.get("privacidad_verificada")!="private":
        raise RuntimeError("Solo se asignan las nuevas subidas privadas verificadas")
    completar(resultado)
    ruta.write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
