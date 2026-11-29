"""Las métricas del TB2 en el informe (docs/informe/tablas.py, metricas_tb2) cuando hay corridas que no terminaron.

El medidor (scripts/medir_entrenamiento.py) registra las corridas abortadas o con error del pedido y no las cuenta
en las medianas; el consolidador (scripts/metricas_tb2.py) las lista en cifras.fallidas. El informe tiene que
decirlo y no romperse, aunque una configuración no tenga ninguna corrida terminada.

    uv run --with "pandas>=2" --with "matplotlib>=3.8" python -m unittest discover -s scripts -p 'test_tablas_metricas.py'
"""

import copy
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import medir_entrenamiento as medidor  # noqa: E402
import metricas_tb2 as consolidador  # noqa: E402


def cargar_modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


tablas = cargar_modulo("tablas", RAIZ / "docs/informe/tablas.py")
CON_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


def problemas(informe):
    """Los problemas del informe. Sin matplotlib, tablas.py no dibuja y avisa que la carpeta de figuras de la prueba
    no tiene las de este consolidado: ese aviso es el esperado y no cuenta."""
    return [p for p in informe.problemas if CON_MATPLOTLIB or "no es de este consolidado" not in p]


class MetricasConCorridasFallidas(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.ruta = Path(self.temporal.name)
        for carpeta in ("reports", "tablas", "graficos"):
            (self.ruta / carpeta).mkdir()
        self.entrenamiento = json.loads((RAIZ / "reports/entrenamiento_compose.json").read_text(encoding="utf-8"))
        self.metricas = json.loads((RAIZ / "reports/metricas_tb2.json").read_text(encoding="utf-8"))
        graficos = RAIZ / "docs/informe/generado/graficos"
        self.versionados = {p.name: p.read_bytes() for p in graficos.iterdir()}

    def tearDown(self):
        # Las pruebas escriben sus figuras en su carpeta temporal: las versionadas no se tocan.
        graficos = RAIZ / "docs/informe/generado/graficos"
        self.assertEqual(self.versionados, {p.name: p.read_bytes() for p in graficos.iterdir()})

    def informe_con(self, fallan):
        """El informe con las corridas de `fallan` ({(nodos, réplicas): cuántas}) abortadas, rearmado con el medidor y el
        consolidador como lo harían ellos."""
        d = copy.deepcopy(self.entrenamiento)
        pendientes = dict(fallan)
        for c in d["corridas"]:
            clave = (c["nodos"], c["replicas"])
            if pendientes.get(clave):
                pendientes[clave] -= 1
                c.update({"estado": "abortado", "error": "el nodo no respondió a tiempo", "ms_total": None,
                          "ms_rondas_suma": None, "ms_ronda_p50": None, "dif_secuencial": None, "modelo_id": None})
        d["resumen"] = medidor.resumir(d["corridas"], d["parametros"]["nodos"])
        crudo = json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8")
        (self.ruta / "reports/entrenamiento_compose.json").write_bytes(crudo)
        fuente = {"archivo": "reports/entrenamiento_compose.json", "sha256": hashlib.sha256(crudo).hexdigest()}
        metricas = copy.deepcopy(self.metricas)
        metricas["mediciones"] = [consolidador.medicion_de_entrenamiento(d, fuente) if x["id"] == "entrenamiento_compose" else x
                                  for x in metricas["mediciones"]]
        (self.ruta / "reports/metricas_tb2.json").write_text(json.dumps(metricas, ensure_ascii=False), encoding="utf-8")
        informe = tablas.Informe(self.ruta, self.ruta / "tablas", self.ruta / "reports")
        informe.graficos = self.ruta / "graficos"
        informe.metricas_tb2()
        return informe

    def tabla(self):
        return (self.ruta / "tablas/entrenamiento_compose.md").read_text(encoding="utf-8")

    def test_una_configuracion_toda_fallida_no_rompe_el_informe(self):
        informe = self.informe_con({(3, 50): 5})
        self.assertEqual(problemas(informe), [])
        self.assertEqual(informe.faltantes, [])
        tabla = self.tabla()
        self.assertIn("| 50 | 3\u00a0293\u00a0650 | 3 | sin corridas terminadas (0 de 5) | — | — | — | — |", tabla)
        self.assertIn("terminaron 40 de 45 (no terminaron: 5 con estado «abortado»)", tabla)
        self.assertNotIn("todas terminadas", tabla)
        # La diferencia con el secuencial y los extremos salen de las corridas que sí terminaron.
        self.assertIn("la mayor diferencia con el K-Means secuencial fue", tabla)
        self.assertNotEqual(informe.cifras["metricas"]["ent_fuera_min"], "—")
        self.assertNotEqual(informe.cifras["metricas"]["ent_cociente_max"], "—")

    def test_corridas_fallidas_en_parte_se_cuentan(self):
        informe = self.informe_con({(2, 10): 1})
        self.assertEqual(problemas(informe), [])
        tabla = self.tabla()
        self.assertIn("; 4 de 5 terminadas |", tabla)
        self.assertIn("terminaron 44 de 45 (no terminaron: 1 con estado «abortado»)", tabla)
        self.assertIn("la menor de sus dos corridas centrales", tabla)

    @unittest.skipUnless(CON_MATPLOTLIB, "sin matplotlib, tablas.py no dibuja las figuras")
    def test_la_figura_se_dibuja_aunque_falte_una_configuracion(self):
        self.informe_con({(3, 50): 5, (2, 10): 1})
        self.assertTrue((self.ruta / "graficos/entrenamiento_compose.png").stat().st_size > 0)

    def test_sin_fallidas_la_tabla_es_la_de_siempre(self):
        informe = self.informe_con({})
        self.assertEqual(problemas(informe), [])
        tabla = self.tabla()
        self.assertIn("Mediana de 5 repeticiones por configuración, todas terminadas, con 44 iteraciones", tabla)
        self.assertNotIn("terminadas |", tabla)


if __name__ == "__main__":
    unittest.main()
