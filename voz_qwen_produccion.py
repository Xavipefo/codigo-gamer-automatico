#!/usr/bin/env python3
"""Narrador local Qwen3-TTS Ryan para Píxel Feroz.

CPU, modelo público Apache-2.0, sin API de voz ni cuotas externas.
Carga los pesos UNA SOLA VEZ por vídeo (todas las escenas).
No se generan artifacts con guiones ni WAV de contenido privado.
"""
import json
import hashlib
import re
import os
import wave
from pathlib import Path

from voz_produccion import preparar_lectura, elegir_voz, NarradorGemini
from voz_qwen_libre import MODELOS
from audio_ritmo import ajustar_ritmo_wav

MODELO_LOCAL = MODELOS["ligero"]
VOZ_LOCAL = "Ryan"


class NarradorQwen:
    def __init__(self, formato, plan, motor=None):
        if formato not in ("short", "largo"):
            raise ValueError("Formato de vídeo no admitido")
        if elegir_voz(formato, plan) != VOZ_LOCAL:
            raise ValueError("El plan de Qwen requiere la voz Ryan")
        self.formato = formato
        self.proveedor = "qwen"
        self.voz = VOZ_LOCAL
        self.voz_real = f"Qwen3-TTS 0.6B / {VOZ_LOCAL}"
        self.peticiones = 0
        self.recuperados = 0
        self.segundos = 0.0
        self.max_peticiones = 12 if formato == "short" else 180
        config = json.loads(
            (Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8")
        )
        self.factor_ritmo = (
            float(config.get("velocidad_ryan_largos", 1.0))
            if formato == "largo" else 1.0
        )
        if not 1.0 <= self.factor_ritmo <= 1.20:
            raise ValueError("Velocidad de Ryan fuera de los límites seguros")
        if motor is None:
            import torch
            from qwen_tts import Qwen3TTSModel

            torch.set_num_threads(min(4, max(1, os.cpu_count() or 1)))
            torch.manual_seed(2026)
            print(
                "Cargando Qwen3-TTS 0.6B en CPU una sola vez para el vídeo.",
                flush=True,
            )
            motor = Qwen3TTSModel.from_pretrained(
                MODELO_LOCAL,
                device_map="cpu",
                dtype=torch.float32,
                attn_implementation="sdpa",
            )
        self.motor = motor
        print(
            "Narrador Qwen local:", VOZ_LOCAL,
            "| formato:", formato, "| sin API de audio", flush=True,
        )

    @staticmethod
    def fragmentos(texto, limite=28):
        """Conservar todas las palabras y preferir cortes en puntuación."""
        palabras=texto.split()
        partes=[]
        while len(palabras)>limite:
            candidatos=[i for i in range(max(1,limite//2),limite+1)
                        if re.search(r'[.!?;:,]
        import numpy as np
        import soundfile as sf

        if not isinstance(texto, str) or not 10 <= len(texto) <= 1400:
            raise ValueError("Texto fuera del límite permitido")
        ruta = Path(ruta)
        if self.formato == "largo":
            return self._narrar_largo(texto,ruta)
        esperado_minimo = max(2.0, len(texto.split()) / 5.0)
        recuperado = NarradorGemini._recuperar_wav(ruta, esperado_minimo)
        if recuperado is not None:
            self.recuperados += 1
            self.segundos += recuperado
            return recuperado
        ruta.unlink(missing_ok=True)

        if self.peticiones >= self.max_peticiones:
            raise RuntimeError("Máximo de bloques Qwen por vídeo agotado")
        self.peticiones += 1
        print(
            "Qwen local: bloque", self.peticiones,
            "| palabras", len(texto.split()), flush=True,
        )
        muestras, frecuencia = self.motor.generate_custom_voice(
            text=preparar_lectura(texto),
            language="Spanish",
            speaker=VOZ_LOCAL,
        )
        if len(muestras) != 1 or frecuencia <= 0:
            raise RuntimeError("Qwen no generó un único bloque de voz")
        audio = np.asarray(muestras[0])
        if audio.ndim != 1 or not np.isfinite(audio).all():
            raise RuntimeError("Qwen devolvió audio inválido")
        segundos = len(audio) / frecuencia
        if not esperado_minimo <= segundos <= 90:
            raise RuntimeError(
                "Qwen generó un bloque incompleto o demasiado largo. "
                "No se subirá ningún vídeo con voz truncada."
            )
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        try:
            sf.write(
                str(temporal), audio, frecuencia, format="WAV", subtype="PCM_16"
            )
            with wave.open(str(temporal), "rb") as wav:
                if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                    raise RuntimeError("Qwen no generó PCM mono de 16 bits")
            temporal.replace(ruta)
        finally:
            temporal.unlink(missing_ok=True)

        if self.factor_ritmo > 1.0:
            segundos = ajustar_ritmo_wav(ruta, self.factor_ritmo)
            print(
                "Ryan: velocidad final", self.factor_ritmo,
                "x, tono conservado (atempo).", flush=True
            )
        self.segundos += segundos
        if self.segundos > (180 if self.formato == "short" else 1200):
            raise RuntimeError("Duración total de narración fuera de límite")
        return segundos
,palabras[i-1])]
            corte=candidatos[-1] if candidatos else limite
            if len(palabras)-corte<5:corte=max(1,len(palabras)//2)
            partes.append(" ".join(palabras[:corte]))
            palabras=palabras[corte:]
        if palabras:partes.append(" ".join(palabras))
        return partes

    def _sintetizar_fragmento(self, texto, intento=0):
        import numpy as np
        n=len(texto.split())
        minimo=max(.45,n/5.0)
        maximo=max(4.0,n/1.15+3)
        # 12.5 códigos acústicos/s. Rechazar si llega al límite, no truncar.
        limite=int(maximo*12.5)+2
        if self.peticiones>=self.max_peticiones:
            raise RuntimeError("Máximo de bloques Qwen por vídeo agotado")
        self.peticiones+=1
        print("Qwen local: fragmento",self.peticiones,"palabras",n,"intento",intento+1,flush=True)
        muestras,frecuencia=self.motor.generate_custom_voice(
            text=preparar_lectura(texto),language="Spanish",speaker=VOZ_LOCAL,
            max_new_tokens=limite, temperature=.7 if intento==0 else .5)
        audio=np.asarray(muestras[0]) if len(muestras)==1 else np.asarray([])
        segundos=len(audio)/frecuencia if frecuencia>0 and audio.ndim==1 else 0
        if (audio.ndim==1 and np.isfinite(audio).all() and minimo<=segundos<maximo
                and float(np.max(np.abs(audio)))>.0001):
            return audio,frecuencia
        if intento==0:
            return self._sintetizar_fragmento(texto,1)
        if n>=10:
            mitades=self.fragmentos(texto,max(5,n//2))
            partes=[self._sintetizar_fragmento(x) for x in mitades]
            f=partes[0][1]
            if any(f!=fr for _,fr in partes):raise RuntimeError("Frecuencia Qwen inconsistente")
            return np.concatenate([a for a,_ in partes]),f
        raise RuntimeError("Qwen no produjo un fragmento completo tras recuperación; se bloquea el vídeo")

    def _narrar_largo(self,texto,ruta):
        import numpy as np
        import soundfile as sf
        # Recuperación local únicamente: el hash impide reutilizar otro guion.
        carpeta=ruta.parent/(".qwen-fragmentos-"+ruta.stem)
        carpeta.mkdir(parents=True,exist_ok=True)
        partes=[];frecuencia=None
        for i,fragmento in enumerate(self.fragmentos(texto)):
            clave=hashlib.sha256(("qwen-v2|Ryan|"+fragmento).encode()).hexdigest()[:20]
            p=carpeta/f"{i:03d}-{clave}.wav"
            audio=None
            if p.is_file():
                try:
                    a,f=sf.read(str(p),dtype="float32")
                    n=len(fragmento.split())
                    if a.ndim==1 and f>0 and np.isfinite(a).all() and max(.45,n/5)<=len(a)/f<max(4,n/1.15+3) and np.max(np.abs(a))>.0001:
                        audio=a;self.recuperados+=1
                except (OSError,ValueError,RuntimeError):pass
            if audio is None:
                audio,f=self._sintetizar_fragmento(fragmento)
                temporal=p.with_suffix(".tmp")
                try:
                    sf.write(str(temporal),audio,f,format="WAV",subtype="PCM_16")
                    temporal.replace(p)
                finally:temporal.unlink(missing_ok=True)
            if frecuencia is None:frecuencia=f
            if frecuencia!=f:raise RuntimeError("Frecuencia Qwen inconsistente")
            partes.append(audio)
        # Pausa breve natural entre fragmentos, sin eliminar palabras.
        pausa=np.zeros(int(frecuencia*.10),dtype=np.float32)
        combinado=np.concatenate([a for i,x in enumerate(partes) for a in ((pausa,x) if i else (x,))])
        segundos=len(combinado)/frecuencia
        if not max(2,len(texto.split())/5)<=segundos<=90:
            raise RuntimeError("Duración del bloque unido fuera de rango")
        temporal=ruta.with_suffix(".tmp.wav")
        try:
            sf.write(str(temporal),combinado,frecuencia,format="WAV",subtype="PCM_16")
            if self.factor_ritmo>1:
                segundos=ajustar_ritmo_wav(temporal,self.factor_ritmo)
            with wave.open(str(temporal),"rb") as wav:
                if wav.getnchannels()!=1 or wav.getsampwidth()!=2:raise RuntimeError("WAV inválido")
                segundos=wav.getnframes()/wav.getframerate()
            if self.segundos+segundos>1200:raise RuntimeError("Duración total de narración fuera de límite")
            temporal.replace(ruta)
        finally:temporal.unlink(missing_ok=True)
        self.segundos+=segundos
        print("Qwen bloque unido:",round(segundos,2),"s",len(partes),"fragmentos",flush=True)
        return segundos

    def narrar(self, texto, ruta):
        import numpy as np
        import soundfile as sf

        if not isinstance(texto, str) or not 10 <= len(texto) <= 1400:
            raise ValueError("Texto fuera del límite permitido")
        ruta = Path(ruta)
        esperado_minimo = max(2.0, len(texto.split()) / 5.0)
        recuperado = NarradorGemini._recuperar_wav(ruta, esperado_minimo)
        if recuperado is not None:
            self.recuperados += 1
            self.segundos += recuperado
            return recuperado
        ruta.unlink(missing_ok=True)

        if self.peticiones >= self.max_peticiones:
            raise RuntimeError("Máximo de bloques Qwen por vídeo agotado")
        self.peticiones += 1
        print(
            "Qwen local: bloque", self.peticiones,
            "| palabras", len(texto.split()), flush=True,
        )
        muestras, frecuencia = self.motor.generate_custom_voice(
            text=preparar_lectura(texto),
            language="Spanish",
            speaker=VOZ_LOCAL,
        )
        if len(muestras) != 1 or frecuencia <= 0:
            raise RuntimeError("Qwen no generó un único bloque de voz")
        audio = np.asarray(muestras[0])
        if audio.ndim != 1 or not np.isfinite(audio).all():
            raise RuntimeError("Qwen devolvió audio inválido")
        segundos = len(audio) / frecuencia
        if not esperado_minimo <= segundos <= 90:
            raise RuntimeError(
                "Qwen generó un bloque incompleto o demasiado largo. "
                "No se subirá ningún vídeo con voz truncada."
            )
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        try:
            sf.write(
                str(temporal), audio, frecuencia, format="WAV", subtype="PCM_16"
            )
            with wave.open(str(temporal), "rb") as wav:
                if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                    raise RuntimeError("Qwen no generó PCM mono de 16 bits")
            temporal.replace(ruta)
        finally:
            temporal.unlink(missing_ok=True)

        if self.factor_ritmo > 1.0:
            segundos = ajustar_ritmo_wav(ruta, self.factor_ritmo)
            print(
                "Ryan: velocidad final", self.factor_ritmo,
                "x, tono conservado (atempo).", flush=True
            )
        self.segundos += segundos
        if self.segundos > (180 if self.formato == "short" else 1200):
            raise RuntimeError("Duración total de narración fuera de límite")
        return segundos
