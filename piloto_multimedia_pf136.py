"""PF-136: prueba técnica real con fotos licenciadas, sin generar voz ni subir."""
import json,subprocess,tempfile,wave
from pathlib import Path
from visuales_autorizados import catalogo,descargar_imagenes
from auditoria_semantica_pf131 import auditar
from montaje_multijuego_pf130 import preparar,renderizar
from auditoria_pf126 import comprobar_mp4

def main():
    tema="pf-nav26-xbox-devkit"
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        fichas=catalogo(tema)
        fotos=descargar_imagenes(tema,base/"fotos")
        pares=[(f,p) for f,p in zip(fichas,fotos) if f["tipo_material"]=="foto_real"]
        fichas=[f for f,p in pares]
        fotos=[p for f,p in pares]
        if len(fichas)!=3 or len(fotos)!=3:
            raise RuntimeError("PF-136: prueba de tres fotografías públicas no disponible")
        items=[{"id":f"foto-{i}","juego":"xbox","tipo":"foto real de consola","contexto":"Fotografía de hardware Xbox Series X o Series S, no interfaz de desarrollo","ruta":foto[0]} for i,foto in enumerate(fotos)]
        auditar(items)
        print("PF-136: tres fotos reales aprobadas por auditor semántico",flush=True)
        try:
            auditar([{"id":"contraste","juego":"minecraft","tipo":"captura real de juego","contexto":"Frostbite en una cueva de Minecraft Deep Freeze","ruta":fotos[0][0]}])
        except RuntimeError as e:
            if "material ambiguo o no pertinente" not in str(e):
                raise
            print("PF-136: contraste negativo Xbox/Minecraft rechazado",flush=True)
        else:
            raise RuntimeError("PF-136: el auditor aceptó una fotografía Xbox como Minecraft")
        for formato in ("short","largo"):
            # Silencio PCM para fixture técnica, no narración ni producción real.
            audio=base/f"{formato}.wav"
            with wave.open(str(audio),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(b"\x00\x00"*48000*7)
            tomas=preparar(tema,{"tipo":"dato","texto":"Consolas Xbox Series X y Series S. Hardware Xbox de referencia."},formato,140,20,fotos,fichas,[],base,0,0)
            out=base/f"{formato}.mp4"
            renderizar(tomas,audio,out,formato,20,lambda args:subprocess.run(args,check=True,timeout=120))
            comprobar_mp4(out,tomas)
            print("PF-136:",formato,"render real con fotografías verificadas; sin subida",flush=True)

if __name__=="__main__":
    main()
