import unittest
from unittest.mock import Mock
from filtrar_banco_rockstar_v2 import hallazgos
class TestFiltroBancoV2(unittest.TestCase):
    def test_detectado(self):
        d=Mock()
        d.detect.return_value=[{"class":"FEMALE_BREAST_EXPOSED","score":.25}]
        self.assertTrue(hallazgos(d,"archivo.jpg"))
    def test_sin_hallazgos(self):
        d=Mock()
        d.detect.return_value=[]
        self.assertFalse(hallazgos(d,"archivo.jpg"))
    def test_fallo_detector(self):
        d=Mock()
        d.detect.return_value=[{"class":"FEMALE_BREAST_EXPOSED","score":float("nan")}]
        with self.assertRaises(RuntimeError):hallazgos(d,"archivo.jpg")
