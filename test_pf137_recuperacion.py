import unittest
from unittest.mock import Mock
from recuperacion_visual_pf137 import decidir,PLAN

class PF137(unittest.TestCase):
    def setUp(self):
        self.tema=PLAN[0][0]
        self.rev=self.tema+"-pf126-corregido"
        self.elegibles={x:{"formatos":["short"]} for x in (self.tema,self.rev)}
        self.estado=Mock(return_value={"privacyStatus":"private"})
        self.banco=Mock()
    def decidir(self,usados):
        return decidir(self.tema,"short",usados,self.elegibles,self.estado,self.banco)
    def test_nuevo(self):
        self.assertEqual(self.decidir({}),(self.tema,"apto_preflight"))
        self.banco.assert_called_once_with(self.tema,"short")
        self.estado.assert_not_called()
    def test_corregir_solo_privado(self):
        usados={(self.tema,"short"):{"video_id":"original"}}
        self.assertEqual(self.decidir(usados),(self.rev,"apto_preflight"))
        self.banco.assert_called_once_with(self.rev,"short")
    def test_no_tocar_programado(self):
        self.estado.return_value={"privacyStatus":"private","publishAt":"2026-12-15T18:00:00Z"}
        self.assertEqual(self.decidir({(self.tema,"short"):{"video_id":"original"}}),(None,"original_no_privado_o_programado"))
        self.banco.assert_not_called()
    def test_no_duplicar(self):
        self.assertEqual(self.decidir({(self.rev,"short"):{"video_id":"correcto"}}),(None,"version_correctiva_ya_subida"))
        self.banco.assert_not_called()
    def test_no_rehacer_auditado(self):
        self.assertEqual(self.decidir({(self.tema,"short"):{"video_id":"original","auditoria_visual":"pf131_aprobada"}}),(None,"original_ya_auditado"))
        self.banco.assert_not_called()
    def test_banco_insuficiente(self):
        self.banco.side_effect=RuntimeError("PF-127: sin recursos")
        with self.assertRaises(RuntimeError):
            self.decidir({})
