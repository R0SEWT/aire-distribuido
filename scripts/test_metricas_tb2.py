"""Pruebas de scripts/metricas_tb2.py, sobre los informes reales del repositorio.

    python3 -m unittest discover -s scripts -p 'test_metricas_tb2.py'
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metricas_tb2 as m  # noqa: E402

CAMPOS = ("maquina", "fecha", "commit", "comando", "repeticiones", "carga")


def fuentes_de(medicion):
    f = medicion["fuente"]
    return f if isinstance(f, list) else [f]


class Consolidado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = m.consolidar()
        cls.por_id = {x["id"]: x for x in cls.c["mediciones"]}

    def test_cada_medicion_tiene_fuente_procedencia_y_cifras(self):
        self.assertEqual(len(self.por_id), len(self.c["mediciones"]), "ids repetidos")
        for x in self.c["mediciones"]:
            with self.subTest(x["id"]):
                for f in fuentes_de(x):
                    ruta = m.RAIZ / f["archivo"]
                    self.assertTrue(ruta.is_file(), f["archivo"])
                    self.assertEqual(f["sha256"], hashlib.sha256(ruta.read_bytes()).hexdigest())
                p = x["procedencia"]
                for campo in CAMPOS:
                    self.assertIn(campo, p)
                # Lo que la fuente no guardó se dice, y solo eso.
                self.assertEqual([k for k in CAMPOS if p[k] is None], p.get("no_registrado", []))
                self.assertTrue(x["cifras"])

    def test_las_mediciones_del_tb2_declaran_la_carga_de_la_maquina(self):
        for ident in ("cargador_linux_bloques_y_workers", "entrenamiento_compose"):
            with self.subTest(ident):
                p = self.por_id[ident]["procedencia"]
                self.assertIsNotNone(p["carga"])
                self.assertIsNotNone(p["maquina"])
                self.assertIsNotNone(p["commit"])
                self.assertNotIn("comando_reconstruido", p)

    def test_las_cifras_salen_de_su_fuente(self):
        d = json.loads((m.RAIZ / "reports/benchmark_cargador.json").read_text(encoding="utf-8"))
        por_w = self.por_id["cargador_linux_workers"]["cifras"]["por_workers"]
        self.assertEqual([x["workers"] for x in por_w], [x["workers"] for x in d["mediciones"]])
        self.assertEqual([x["speedup"] for x in por_w], [round(x["speedup"], 3) for x in d["mediciones"]])

        e = json.loads((m.RAIZ / "reports/entrenamiento_compose.json").read_text(encoding="utf-8"))
        self.assertEqual(self.por_id["entrenamiento_compose"]["cifras"]["resumen"], e["resumen"])

        w = json.loads((m.RAIZ / m.PRUEBAS_TB2 / "ws_latencia.json").read_text(encoding="utf-8"))
        self.assertEqual(self.por_id["websocket_entre_sesiones"]["cifras"]["evento_ms"], w["evento_ms"])

    def test_el_entrenamiento_compose_mide_cada_configuracion_con_repeticiones(self):
        e = json.loads((m.RAIZ / "reports/entrenamiento_compose.json").read_text(encoding="utf-8"))
        p = e["parametros"]
        self.assertGreaterEqual(p["repeticiones"], 3)
        self.assertEqual(len(e["corridas"]), len(p["nodos"]) * len(p["replicas"]) * p["repeticiones"])
        for r in e["resumen"]:
            self.assertEqual(r["terminadas"], p["repeticiones"])
            self.assertLess(r["dif_secuencial_max"], 1e-9)

    def test_el_json_versionado_esta_al_dia(self):
        texto = json.dumps(self.c, ensure_ascii=False, indent=2) + "\n"
        self.assertEqual(m.SALIDA.read_text(encoding="utf-8"), texto, "python3 scripts/metricas_tb2.py")


class CorridasQueNoTerminaron(unittest.TestCase):
    """medir_entrenamiento.py registra las corridas que no terminan; el consolidador no se cae con ellas."""

    def informe_con_fallidas(self, quitar_workers_de_todas=False):
        d = json.loads((m.RAIZ / "reports/entrenamiento_compose.json").read_text(encoding="utf-8"))
        base = d["corridas"][0]
        # Como las guarda medir(): un pedido que falla, sin workers_por_nodo ni tiempos…
        d["corridas"].append({"id": None, "nodos": 3, "replicas": 50, "filas": base["filas"] * 50, "estado": "error_cliente",
                              "error": "RuntimeError: POST /api/entrenamientos: HTTP 422", "ms_total": None,
                              "carga_antes": [1.0, 1.0, 1.0], "carga_despues": [1.0, 1.0, 1.0]})
        # …y un abortado, que la API da sin ms_total.
        d["corridas"].append({**base, "id": "e-abortado", "estado": "abortado", "error": "el nodo n2 se desconectó",
                              "ms_total": None, "iteraciones": None, "dif_secuencial": None})
        if quitar_workers_de_todas:
            for c in d["corridas"]:
                c.pop("workers_por_nodo", None)
        return d

    def test_una_corrida_sin_workers_por_nodo_no_impide_consolidar(self):
        d = self.informe_con_fallidas()
        x = m.medicion_de_entrenamiento(d, {"archivo": "reports/entrenamiento_compose.json", "sha256": "0" * 64})
        terminadas = sum(c["estado"] == "terminado" for c in d["corridas"])
        self.assertEqual(x["cifras"]["terminadas"], terminadas)
        self.assertEqual(x["cifras"]["corridas"], terminadas + 2)
        self.assertEqual([f["estado"] for f in x["cifras"]["fallidas"]], ["error_cliente", "abortado"])
        self.assertIn("HTTP 422", x["cifras"]["fallidas"][0]["error"])
        self.assertEqual(x["cifras"]["resumen"], d["resumen"])  # las cifras siguen siendo las del medidor

    def test_sin_workers_en_ninguna_corrida_usa_los_del_pool(self):
        d = self.informe_con_fallidas(quitar_workers_de_todas=True)
        x = m.medicion_de_entrenamiento(d, {"archivo": "reports/entrenamiento_compose.json", "sha256": "0" * 64})
        workers = sorted({n["workers"] for n in d["pool"]})
        self.assertIn(f"cada uno usa {'/'.join(map(str, workers))} workers", x["interpretacion"])

    def test_con_los_datos_actuales_no_hay_fallidas(self):
        x = next(x for x in m.consolidar()["mediciones"] if x["id"] == "entrenamiento_compose")
        self.assertEqual(x["cifras"]["fallidas"], [])


class NombreDeMaquina(unittest.TestCase):
    """scripts/maquina.py: la etiqueta de inventario del equipo del trabajo no va al repo."""

    def test_una_etiqueta_de_inventario_se_registra_como_la_laptop(self):
        import maquina

        self.assertEqual(maquina.normalizar_nombre("A123456"), maquina.LAPTOP)
        for otro in ("H45-022", "gorgo", "rosewt-lenovo", "A12345", "BA123456", None):
            self.assertEqual(maquina.normalizar_nombre(otro), otro)
        self.assertEqual(maquina.nombre_de_maquina("explicito"), "explicito")

    def test_normaliza_los_campos_de_maquina_en_cualquier_nivel(self):
        import maquina

        crudo = {"host": "A123456", "metadatos": {"maquina": "A123456", "otro": "A123456"}, "lista": [{"maquina": "H45-022"}]}
        self.assertEqual(maquina.normalizar(crudo), {"host": maquina.LAPTOP, "metadatos": {"maquina": maquina.LAPTOP, "otro": "A123456"},
                                                     "lista": [{"maquina": "H45-022"}]})

    def test_ningun_informe_versionado_tiene_una_etiqueta_de_inventario(self):
        import maquina

        def campos(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k in maquina.CAMPOS:
                        yield v
                    yield from campos(v)
            elif isinstance(x, list):
                for v in x:
                    yield from campos(v)

        for ruta in ("reports/metricas_tb2.json", "reports/entrenamiento_compose.json", "reports/benchmark_cargador_linux.json"):
            with self.subTest(ruta):
                d = json.loads((m.RAIZ / ruta).read_text(encoding="utf-8"))
                for v in campos(d):
                    self.assertFalse(isinstance(v, str) and maquina.ETIQUETA_DE_INVENTARIO.match(v), f"{ruta}: {v}")


if __name__ == "__main__":
    unittest.main()
