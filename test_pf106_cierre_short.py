"""PF-106: recuperación selectiva del cierre sin alterar el guion ni PF-42."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import motor_video
from preparar_contenido import CTA_SUSCRIPCION
from control_calidad import validar_ritmo_pf42
from test_control_ritmo_pf42 import informe


class CierrePF106(unittest.TestCase):
    def probar(self, duraciones):
        with tempfile.TemporaryDirectory() as carpeta:
            audio = Path(carpeta) / "cierre.wav"
            narrador = Mock()
            def narrar(texto, ruta):
                self.assertEqual(texto, CTA_SUSCRIPCION)
                self.assertFalse(ruta.exists(), "No reutilizar el WAV rechazado")
                ruta.write_bytes(b"wav de prueba")
            narrador.narrar.side_effect = narrar
            with patch.object(motor_video, "compactar_pausas_wav",
                              side_effect=duraciones):
                resultado = motor_video.narrar_cierre_short(
                    narrador, CTA_SUSCRIPCION, audio)
            self.assertTrue(audio.exists())
            return resultado, narrador.narrar.call_count

    def test_acepta_cierre_breve_sin_reintentar(self):
        self.assertEqual(self.probar([3.2]), (3.2, 1))

    def test_regenera_solo_cierre_excesivo(self):
        self.assertEqual(self.probar([10.1, 3.2]), (3.2, 2))

    def test_margen_de_video_cuenta_en_limite(self):
        self.assertEqual(self.probar([7.9, 7.7]), (7.7, 2))

    def test_detiene_tras_tres_cierres_invalidos(self):
        with self.assertRaisesRegex(RuntimeError, "tres intentos"):
            self.probar([9.0, 10.1, 11.0])

    def test_control_final_no_relajado(self):
        with self.assertRaisesRegex(ValueError, "cierre"):
            validar_ritmo_pf42(informe(duracion_cierre_segundos=9), 21)


if __name__ == "__main__":
    unittest.main()
