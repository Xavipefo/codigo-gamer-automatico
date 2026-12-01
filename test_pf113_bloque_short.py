import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from motor_video import narrar_bloque_short

class TestPF113(unittest.TestCase):
    def probar(self, duraciones, fotos=6):
        with tempfile.TemporaryDirectory() as carpeta:
            audio = Path(carpeta) / "bloque.wav"
            narrador = Mock()
            texto = "Estas diez palabras deben conservarse intactas durante toda la narración"
            def narrar(t, ruta):
                self.assertEqual(t, texto)
                self.assertFalse(ruta.exists())
                ruta.write_bytes(b"wav")
            narrador.narrar.side_effect = narrar
            with patch("motor_video.compactar_pausas_wav", side_effect=duraciones):
                valor = narrar_bloque_short(narrador, texto, audio, fotos)
            return valor, narrador.narrar.call_count

    def test_recupera_bloque_anomalo(self):
        self.assertEqual(self.probar([30.0, 5.0]), (5.0, 2))

    def test_bloque_normal(self):
        self.assertEqual(self.probar([5.0]), (5.0, 1))

    def test_respeta_capacidad_visual(self):
        self.assertEqual(self.probar([8.0, 3.0], fotos=1), (3.0, 2))

    def test_rechaza_tres_intentos(self):
        with self.assertRaisesRegex(RuntimeError, "tres intentos"):
            self.probar([30.0, 25.0, 29.0])

if __name__ == "__main__":
    unittest.main()
