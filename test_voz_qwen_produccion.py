"""Ryan real para vídeos privados: pruebas sin descargar Qwen ni usar API."""
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

from voz_produccion import elegir_voz
from voz_qwen_produccion import NarradorQwen, MODELO_LOCAL, VOZ_LOCAL


class TestQwenProduccion(unittest.TestCase):
    def test_qwen_asigna_ryan_a_ambos_formatos(self):
        with patch.dict(os.environ, {"PF_TTS_PROVIDER": "qwen"}):
            self.assertEqual(elegir_voz("short"), "Ryan")
            self.assertEqual(elegir_voz("largo"), "Ryan")
        self.assertEqual(VOZ_LOCAL, "Ryan")
        self.assertIn("0.6B-CustomVoice", MODELO_LOCAL)

    def test_ryan_es_voz_principal_sin_forzar_variable(self):
        with patch.dict(os.environ, {"PF_TTS_PROVIDER": ""}):
            self.assertEqual(elegir_voz("short"), "Ryan")
            self.assertEqual(elegir_voz("largo"), "Ryan")

    def test_qwen_no_necesita_credenciales_de_tts(self):
        motor = MagicMock()
        with patch.dict(os.environ, {
            "PF_TTS_PROVIDER": "qwen",
            "GEMINI_API_KEY": "",
            "AZURE_SPEECH_KEY": "",
        }):
            narrador = NarradorQwen(
                "short",
                {"formato": "short", "narrador_voz": "Ryan"},
                motor=motor,
            )
        self.assertEqual(narrador.proveedor, "qwen")
        self.assertEqual(narrador.voz_real, "Qwen3-TTS 0.6B / Ryan")

    def test_rechaza_voz_de_analista_descartada(self):
        with patch.dict(os.environ, {"PF_TTS_PROVIDER": "qwen"}):
            with self.assertRaises(ValueError):
                NarradorQwen(
                    "largo",
                    {"formato": "largo", "narrador_voz": "Aiden"},
                    motor=MagicMock(),
                )

    def test_qwen_sintetiza_y_reutiliza_wav_privado(self):
        try:
            import numpy as np
            import soundfile
        except ImportError:
            self.skipTest("numpy y soundfile no instalados en este entorno")
        motor = MagicMock()
        motor.generate_custom_voice.return_value = (
            [np.zeros(24000 * 8, dtype=np.float32)], 24000
        )
        texto = "Una noticia original y verificada sobre videojuegos para Píxel Feroz."
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, {"PF_TTS_PROVIDER": "qwen"}
        ):
            destino = Path(tmp) / "voz_000.wav"
            narrador = NarradorQwen(
                "short",
                {"formato": "short", "narrador_voz": "Ryan"},
                motor=motor,
            )
            duracion = narrador.narrar(texto, destino)
            self.assertEqual(duracion, 8.0)
            with wave.open(str(destino), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
            self.assertEqual(
                motor.generate_custom_voice.call_args.kwargs["speaker"], "Ryan"
            )
            recuperada = narrador.narrar(texto, destino)
            self.assertEqual(recuperada, 8.0)
            self.assertEqual(motor.generate_custom_voice.call_count, 1)
            self.assertEqual(narrador.recuperados, 1)


    def test_largo_utiliza_fragmentador_y_short_no(self):
        with patch.dict(os.environ, {"PF_TTS_PROVIDER":"qwen"}):
            n=NarradorQwen("largo", {"formato":"largo","narrador_voz":"Ryan"}, motor=MagicMock())
            with patch.object(n,"_narrar_largo",return_value=9.0) as nuevo:
                ruta=Path("voz.wav")
                self.assertEqual(n.narrar("Una narración de prueba.",ruta),9.0)
                nuevo.assert_called_once_with("Una narración de prueba.",ruta)

    def test_fragmentar_sin_perder_palabras(self):
        texto=" ".join("palabra"+str(i)+("." if i%12==0 else "") for i in range(93))
        partes=NarradorQwen.fragmentos(texto)
        self.assertEqual(" ".join(partes),texto)
        self.assertTrue(all(1<=len(x.split())<=28 for x in partes))

    def test_recuperar_fragmento_excesivo_y_conservar_ryan(self):
        try:
            import numpy as np
            import soundfile
        except ImportError:
            self.skipTest("Dependencias de audio no instaladas")
        motor=MagicMock()
        motor.generate_custom_voice.side_effect=[
            ([np.ones(24000*40,dtype=np.float32)*.1],24000),
            ([np.ones(24000*4,dtype=np.float32)*.1],24000),
        ]
        with patch.dict(os.environ,{"PF_TTS_PROVIDER":"qwen"}):
            n=NarradorQwen("largo",{"formato":"largo","narrador_voz":"Ryan"},motor=motor)
            a,f=n._sintetizar_fragmento("La ciudad de Leonida muestra varias zonas diferentes.")
        self.assertEqual(f,24000)
        self.assertEqual(len(a),24000*4)
        self.assertEqual(n.peticiones,2)
        self.assertTrue(all(c.kwargs["speaker"]=="Ryan" and "max_new_tokens" in c.kwargs for c in motor.generate_custom_voice.call_args_list))

    def test_largo_divide_y_recupera_fragmentos(self):
        try:
            import numpy as np
            import soundfile
        except ImportError:
            self.skipTest("Dependencias de audio no instaladas")
        motor=MagicMock()
        def sintetizar(**kwargs):
            s=max(2,len(kwargs["text"].split())//3)
            return [np.ones(24000*s,dtype=np.float32)*.1],24000
        motor.generate_custom_voice.side_effect=sintetizar
        texto=" ".join(["Una historia de videojuegos con imágenes verificadas."]*10)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"PF_TTS_PROVIDER":"qwen"}):
            n=NarradorQwen("largo",{"formato":"largo","narrador_voz":"Ryan"},motor=motor)
            n.factor_ritmo=1
            ruta=Path(tmp)/"bloque.wav"
            d=n.narrar(texto,ruta)
            llamadas=motor.generate_custom_voice.call_count
            self.assertGreater(llamadas,1)
            ruta.unlink()
            self.assertAlmostEqual(n.narrar(texto,ruta),d)
            self.assertEqual(motor.generate_custom_voice.call_count,llamadas)


if __name__ == "__main__":
    unittest.main()
