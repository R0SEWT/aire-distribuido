"""Pruebas de scripts/medir_entrenamiento.py contra una API falsa: lo que pasa cuando un entrenamiento no termina.

    python3 -m unittest discover -s scripts -p 'test_medir_entrenamiento.py'
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import medir_entrenamiento as me  # noqa: E402

RONDA = {"iter": 1, "inercia": 1.0, "ms_ronda": 0.5, "ms_fusion": 0.01, "ms_por_nodo": {"n1": 0.4, "n2": 0.45}}
TERMINADO = {"estado": "terminado", "nodos": ["n1", "n2"], "iteraciones": 44, "paro": "tolerancia",
             "dif_secuencial": 1e-15, "ms_total": 50.0, "rondas": [RONDA] * 44}
# Como la API cuando un nodo se desconecta: sin ms_total (api/entrenamientos.go, resumir), con el error y las rondas que alcanzó.
ABORTADO = {"estado": "abortado", "nodos": ["n1", "n2"], "error": "el nodo n2 se desconectó en la ronda 3", "rondas": [RONDA] * 2}


class APIFalsa:
    """Responde los entrenamientos en el orden de la lista: un dict es la respuesta final y una excepción falla el POST."""

    def __init__(self, finales):
        self.finales = list(finales)
        self.lanzados = 0

    def pedir(self, metodo, ruta, cuerpo=None, plazo=10):
        if ruta == "/api/cluster/nodos":
            return [{"nombre": "n1", "workers": 4, "libre": True}, {"nombre": "n2", "workers": 4, "libre": True}]
        if metodo == "POST" and ruta == "/api/entrenamientos":
            final = self.finales[self.lanzados]
            self.lanzados += 1
            if isinstance(final, Exception):
                raise final
            return {"id": f"e-{self.lanzados}", "estado": "en_curso"}
        if metodo == "GET" and ruta.startswith("/api/entrenamientos/"):
            return self.finales[int(ruta.rsplit("-", 1)[1]) - 1]
        raise AssertionError(f"pedido inesperado: {metodo} {ruta}")


class SinTerminar(unittest.TestCase):
    def test_un_entrenamiento_abortado_se_registra_con_su_error_y_sin_ms_total(self):
        c = me.entrenar(APIFalsa([ABORTADO]), 2, 1, 42)
        self.assertEqual(c["estado"], "abortado")
        self.assertIsNone(c["ms_total"])
        self.assertEqual(c["error"], ABORTADO["error"])
        self.assertEqual(c["ms_rondas_suma"], 1.0)  # las dos rondas que alcanzó

    def test_la_medicion_sigue_despues_de_un_abortado_y_de_un_pedido_que_falla(self):
        api = APIFalsa([TERMINADO, ABORTADO, RuntimeError("POST /api/entrenamientos: HTTP 422 hay 1 nodo libre"), TERMINADO])
        lineas = []
        corridas = me.medir(api, [2], [1], 4, 42, lineas.append)
        self.assertEqual([c["estado"] for c in corridas], ["terminado", "abortado", "error_cliente", "terminado"])
        self.assertIn("HTTP 422", corridas[2]["error"])
        self.assertEqual(len(lineas), 4)
        self.assertIn("ms_total —", lineas[1])
        self.assertIn(ABORTADO["error"], lineas[1])

    def test_el_resumen_cuenta_las_que_no_terminaron_y_mide_solo_las_que_si(self):
        api = APIFalsa([TERMINADO, ABORTADO, RuntimeError("plazo vencido"), {**TERMINADO, "ms_total": 70.0}])
        corridas = me.medir(api, [2], [1], 4, 42, lambda _: None)
        (r,) = me.resumir(corridas, [2])
        self.assertEqual(r["repeticiones"], 4)
        self.assertEqual(r["terminadas"], 2)
        self.assertEqual([f["estado"] for f in r["fallidas"]], ["abortado", "error_cliente"])
        self.assertEqual(r["ms_total_mediana"], 60.0)
        self.assertEqual((r["ms_total_min"], r["ms_total_max"]), (50.0, 70.0))
        self.assertIn("2 de 4 sin terminar", me.linea_de_resumen(r))

    def test_si_ninguna_termina_el_resumen_no_se_cae(self):
        corridas = me.medir(APIFalsa([ABORTADO, ABORTADO]), [1, 2], [1], 1, 42, lambda _: None)
        resumen = me.resumir(corridas, [1, 2])
        for r in resumen:
            self.assertEqual(r["terminadas"], 0)
            self.assertIsNone(r["ms_total_mediana"])
            self.assertIsNone(r["speedup_total"])
            self.assertIn("ms_total mediana —", me.linea_de_resumen(r))


if __name__ == "__main__":
    unittest.main()
