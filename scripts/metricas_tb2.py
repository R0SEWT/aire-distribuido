#!/usr/bin/env python3
"""Junta en un solo JSON todas las mediciones de tiempo del sistema, con la procedencia de cada una.

No mide nada: lee los informes que ya escribieron las herramientas de medición (cmd/cargar -bench,
cmd/benchmark, cmd/distribuido, cmd/smoke, cmd/carga, scripts/medir_entrenamiento.py,
scripts/medir_cargador.py, docs/informe/capturas/tb2/pruebas/medir_ws.mjs y el K-Means en GPU del
laboratorio) y escribe reports/metricas_tb2.json. Ninguna cifra se escribe a mano: todas se copian o
se calculan (medianas, cocientes) a partir de esos archivos.

Cada medición lleva:
- "fuente": el archivo y su SHA-256, para saber de qué versión salió;
- "procedencia": máquina, fecha, commit, comando, repeticiones y la carga de la máquina, tal como los
  guardó el informe. Lo que el informe no guardó va como null y "no_registrado" dice qué falta; el
  comando, cuando el informe no lo guardó, se reconstruye de sus parámetros y se marca así;
- "cifras": lo que se mide, resumido.

    python3 scripts/metricas_tb2.py            # escribe reports/metricas_tb2.json
    python3 scripts/metricas_tb2.py --revisar  # sale con 1 si el JSON versionado no está al día

Solo usa la biblioteca estándar.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maquina import normalizar  # noqa: E402

SALIDA = RAIZ / "reports" / "metricas_tb2.json"
PRUEBAS_TB2 = "docs/informe/capturas/tb2/pruebas"


def leer(ruta):
    # Por si una fuente trae el nombre de host sin normalizar (scripts/maquina.py).
    return normalizar(json.loads((RAIZ / ruta).read_text(encoding="utf-8")))


def fuente(ruta):
    return {"archivo": ruta, "sha256": hashlib.sha256((RAIZ / ruta).read_bytes()).hexdigest()}


def procedencia(maquina=None, fecha=None, commit=None, comando=None, repeticiones=None, carga=None,
                comando_reconstruido=False, **otros):
    p = {"maquina": maquina, "fecha": fecha, "commit": commit, "comando": comando,
         "repeticiones": repeticiones, "carga": carga, **otros}
    if comando_reconstruido:
        p["comando_reconstruido"] = True
    faltan = [k for k in ("maquina", "fecha", "commit", "comando", "repeticiones", "carga") if p[k] is None]
    if faltan:
        p["no_registrado"] = faltan
    return p


def redondear(x, n=3):
    return None if x is None else round(x, n)


# --- El cargador ---------------------------------------------------------------------------------

def workers_del_cargador(informe):
    return [{"workers": m["workers"], "mediana_s": redondear(m["mediana_s"], 4), "speedup": redondear(m["speedup"], 3),
             "filas_largas_por_s": round(informe["filas_largas"] / m["mediana_s"])}
            for m in informe["mediciones"]]


def bloques_del_cargador(corridas):
    out = []
    for c in corridas:
        por_w = {m["workers"]: m for m in c["mediciones"]}
        out.append({"bloque_mib": c["bloque_bytes"] // 2**20, "bloques": c["bloques"],
                    "mediana_s_1_worker": redondear(por_w[1]["mediana_s"], 4),
                    "mediana_s_4_workers": redondear(por_w[4]["mediana_s"], 4),
                    "speedup_4_workers": redondear(por_w[4]["speedup"], 3)})
    return out


def cargador_linux_workers():
    ruta = "reports/benchmark_cargador.json"
    d = leer(ruta)
    m = d["metadatos"]
    ws = ",".join(str(x["workers"]) for x in d["mediciones"])
    return {
        "id": "cargador_linux_workers",
        "que": "Carga completa del CSV de OEFA (bronze → silver y gold) por número de workers, bloques de 64 MiB",
        "fuente": fuente(ruta),
        "procedencia": procedencia(m["maquina"], m["momento"], m["commit"],
                                   f"cmd/cargar -entrada {d['entrada']} -workers {ws} -bench {d['repeticiones']}",
                                   d["repeticiones"], None, comando_reconstruido=True, plataforma=d["plataforma"],
                                   cpus_logicas=m["cpus_logicas"], arbol_sucio=m["arbol_sucio"]),
        "cifras": {"bytes": d["bytes"], "filas_largas": d["filas_largas"], "filas_anchas": d["filas_anchas"],
                   "bloque_mib": d["bloque_bytes"] // 2**20, "salidas_identicas_para_todo_w": d["identicos"],
                   "por_workers": workers_del_cargador(d)},
    }


def cargador_por_bloques(ruta, ident, que):
    d = leer(ruta)
    w = d["workers"]
    p = d.get("procedencia")
    if p:  # scripts/medir_cargador.py
        prov = procedencia(p["maquina"], p["inicio"], p["commit"], " && ".join(p["comandos"]), w["repeticiones"],
                           {"antes": p["carga_antes"], "despues": p["carga_despues"]}, plataforma=p["plataforma"],
                           cpus_logicas=p["cpus_logicas"], arbol_sucio=p["arbol_sucio"])
    else:  # el de Windows, agrupado con benchmark-bloques.py --agrupar: sin máquina ni carga
        m = w.get("metadatos", {})
        prov = procedencia(None, w.get("fecha"), m.get("commit"),
                           "scripts/benchmark-bloques.py <cargador> <entrada> <salida> && "
                           f"cmd/cargar -bloque 64MB -workers 1,2,4,8,12 -bench {w['repeticiones']}",
                           w["repeticiones"], None, comando_reconstruido=True, plataforma=w.get("plataforma"),
                           cpus_logicas=m.get("cpus_logicas"))
    return {
        "id": ident,
        "que": que,
        "fuente": fuente(ruta),
        "procedencia": prov,
        "cifras": {"bytes": w["bytes"], "filas_largas": w["filas_largas"],
                   "por_bloque": bloques_del_cargador(d["tamanos"]),
                   "por_workers_con_64_mib": workers_del_cargador(w)},
    }


# --- El K-Means ----------------------------------------------------------------------------------

def kmeans_paralelo():
    ruta = "reports/benchmark_kmeans.json"
    d = leer(ruta)
    m, p = d["metadatos"], d["protocolo"]
    filas = []
    for r in d["resumen"]:
        filas.append({"experimento": r["experimento"], "modo": r["modo"], "workers": r.get("workers"),
                      "chunk": r.get("chunk"), "iteraciones": r["iteraciones"],
                      "mediana_ms": redondear(r["mediana_ms"]), "mediana_ms_por_iteracion": redondear(r["mediana_ms_por_iteracion"], 4),
                      "speedup_medianas": redondear(r.get("speedup_medianas"), 3),
                      "speedup_ic95": None if "speedup" not in r else
                      [redondear(r["speedup"]["inferior"], 3), redondear(r["speedup"]["superior"], 3)]})
    workers = sorted({r["workers"] for r in d["resumen"] if r.get("workers")})
    return {
        "id": "kmeans_paralelo",
        "que": "K-Means de Lloyd con un worker pool por chunks sobre el gold: tiempo total y por iteración, speedup por workers y chunk",
        "fuente": fuente(ruta),
        "procedencia": procedencia(m["maquina"], m["momento"], m["commit"],
                                   f"cmd/benchmark -workers {','.join(map(str, workers))} -chunk {','.join(map(str, p['chunks']))} "
                                   f"-repes {p['repeticiones_medidas']}", p["repeticiones_medidas"], None,
                                   comando_reconstruido=True, cpus_logicas=m["cpus_logicas"], arbol_sucio=m["arbol_sucio"]),
        "cifras": {"filas": d["datos"]["n"], "determinismo": [
            {"experimento": x["experimento"], "chunk": x["chunk"], "identico_bit_a_bit_para_todo_w": x["identico_bit_a_bit_para_todo_w"]}
            for x in d["determinismo"]], "resumen": filas},
    }


def kmeans_distribuido_local():
    corridas, fuentes, prov = [], [], None
    for nombre in ("1", "2", "3", "4", "4_r10"):
        ruta = f"reports/kmeans_distribuido_local_{nombre}.json"
        d = leer(ruta)
        m = d["metadatos"]
        fuentes.append(fuente(ruta))
        prov = prov or m
        corridas.append({"nodos": d["nodos_esperados"], "replicas": d["gold"]["replicas"], "filas": d["gold"]["filas_tabla"],
                         "iteraciones": d["iteraciones"], "paro": d["paro"],
                         "ms_total": redondear(d["ms"]["total"]), "ms_carga": redondear(d["ms"]["carga"]),
                         "ms_rondas": redondear(d["ms"]["rondas"]), "ms_ronda_p50": redondear(d["ms_ronda"]["p50"], 4),
                         "ms_ronda_p95": redondear(d["ms_ronda"]["p95"], 4),
                         "dif_max_centroides_con_el_secuencial": d["referencia"]["dif_max_centroides"]})
    return {
        "id": "kmeans_distribuido_local",
        "que": "K-Means distribuido con cmd/distribuido y nodos locales (procesos en la misma máquina): una corrida por configuración",
        "fuente": fuentes,
        "procedencia": procedencia(prov["maquina"], prov["momento"], prov["commit"],
                                   "cmd/distribuido -nodos N [-replicas R] con N procesos de cmd/nodo", 1, None,
                                   comando_reconstruido=True, cpus_logicas=prov["cpus_logicas"], arbol_sucio=prov["arbol_sucio"]),
        "cifras": {"corridas": corridas},
    }


def entrenamiento_compose():
    ruta = "reports/entrenamiento_compose.json"
    return medicion_de_entrenamiento(leer(ruta), fuente(ruta))


def medicion_de_entrenamiento(d, fuente_del_informe):
    """La medición de reports/entrenamiento_compose.json. Una corrida que no terminó (abortado, o error_cliente
    si falló el pedido: scripts/medir_entrenamiento.py) puede no traer workers_por_nodo ni tiempos: no entra en
    las cifras, va en "fallidas" y no impide consolidar el resto."""
    m = d["metadatos"]
    cargas = [x for c in d["corridas"] for x in (c.get("carga_antes") or [None])[:1] + (c.get("carga_despues") or [None])[:1]
              if x is not None]
    # Los workers de cada nodo, de las corridas que los registraron; si ninguna, del pool del informe.
    workers = sorted({w for c in d["corridas"] for w in (c.get("workers_por_nodo") or {}).values()}
                     or {n["workers"] for n in d["pool"]})
    fallidas = [{"id": c.get("id"), "nodos": c["nodos"], "replicas": c["replicas"], "estado": c["estado"], "error": c.get("error")}
                for c in d["corridas"] if c["estado"] != "terminado"]
    return {
        "id": "entrenamiento_compose",
        "interpretacion": (
            f"Los nodos son contenedores en la misma máquina ({m['cpus_logicas']} CPU lógicas) y cada uno usa "
            f"{'/'.join(map(str, workers))} workers: sumar nodos no suma CPU, solo reparto y barrera. Por eso no se "
            "espera speedup con más nodos; lo que se ve es el costo del protocolo y cuánto crece el tiempo con el tamaño "
            "(réplicas). El entrenamiento con nodos en máquinas distintas no está medido en estos informes; "
            "barrera_laboratorio da la latencia de la barrera con 3 y 4 PC del laboratorio."),
        "que": "Entrenamiento distribuido por la API real del Compose (coordinador en la API, nodos en contenedores): "
               "ms_total leído de MongoDB, por nodos y réplicas, con repeticiones",
        "fuente": fuente_del_informe,
        "procedencia": procedencia(m["maquina"], m["momento"], m["commit"], m["comando"], d["parametros"]["repeticiones"],
                                   {"al_empezar": m["carga_al_empezar"], "al_terminar": m["carga_al_terminar"],
                                    "max_1min_durante": max(cargas, default=None), "por_corrida": "carga_antes y carga_despues de cada corrida, en la fuente"},
                                   cpus_logicas=m["cpus_logicas"], arbol_sucio=m["arbol_sucio"],
                                   pool=d["pool"]),
        "cifras": {"medicion": d["medicion"], "resumen": d["resumen"],
                   "terminadas": sum(c["estado"] == "terminado" for c in d["corridas"]),
                   "corridas": len(d["corridas"]),
                   "fallidas": fallidas},
    }


def kmeans_gpu():
    rutas = sorted(p.relative_to(RAIZ).as_posix() for p in (RAIZ / "reports" / "kmeans_gpu").glob("*.json"))
    equipos = []
    for ruta in rutas:
        d = leer(ruta)
        equipos.append({"equipo": d["equipo"], "dispositivo": d["dispositivo"], "mismo_gold_que_go": d["mismo_gold_que_go"],
                        "velocidad": [{k: (redondear(v, 4) if isinstance(v, float) else v) for k, v in x.items()} for x in d["velocidad"]]})
    return {
        "id": "kmeans_gpu_laboratorio",
        "que": "El mismo K-Means en las GPU del laboratorio (PyTorch, solo para comparar: no es parte del sistema)",
        "fuente": [fuente(r) for r in rutas],
        "procedencia": procedencia(", ".join(e["equipo"] for e in equipos), None, None, "notebooks / laboratorio (PyTorch)",
                                   None, None),
        "cifras": {"equipos": equipos},
    }


def barrera_laboratorio():
    corridas, fuentes = [], []
    for n in (3, 4):
        ruta = f"reports/smoke_lab_{n}.json"
        d = leer(ruta)
        fuentes.append(fuente(ruta))
        corridas.append({"nodos": d["nodos_conectados"], "rondas": d["rondas"], "duracion_s": redondear(d["duracion_s"], 4),
                         "barrera_ms": d["barrera"], "fecha": d["fecha"],
                         "maquinas": [x["nodo"] for x in d["nodos"]]})
    return {
        "id": "barrera_laboratorio",
        "que": "Barrera de red del protocolo del clúster con 3 y 4 PC físicos del laboratorio (cmd/smoke): latido de cada nodo",
        "fuente": fuentes,
        "procedencia": procedencia("PC del laboratorio (ver cifras.corridas[].maquinas)", corridas[0]["fecha"], None,
                                   f"cmd/smoke con {corridas[0]['rondas']} rondas", corridas[0]["rondas"], None,
                                   comando_reconstruido=True),
        "cifras": {"corridas": corridas},
    }


# --- La API y el tiempo real ---------------------------------------------------------------------

def latencia_api(ruta, ident, que):
    d = leer(ruta)
    m, p = d["metadatos"], d["parametros"]
    e = d.get("escrituras", {})
    duracion = sum(n["duracion_s"] for n in d["niveles"])
    escrituras = None
    if e.get("medido"):
        escrituras = {almacen: {**e[almacen], "por_lote": redondear(e[almacen]["escritas"] / e[almacen]["lotes"], 2) if e[almacen]["lotes"] else None}
                      for almacen in ("mongo", "redis")}
        escrituras["predicciones_aceptadas"] = e["predicciones_aceptadas"]
        escrituras["predicciones_por_s_durante_la_medicion"] = round(e["predicciones_aceptadas"] / duracion)
    return {
        "id": ident,
        "que": que,
        "fuente": fuente(ruta),
        "procedencia": procedencia(m["maquina"], m["momento"], m["commit"],
                                   f"cmd/carga -url {p['url']} -clientes {','.join(map(str, p['clientes']))} -pedidos {p['pedidos_por_nivel']}",
                                   p["pedidos_por_nivel"], None, comando_reconstruido=True,
                                   cpus_logicas=m["cpus_logicas"], arbol_sucio=m["arbol_sucio"], servidor=d["servidor"]),
        "cifras": {"ruta": p["ruta"], "limite_ms": p["limite_ms"], "cumple": d["cumple"],
                   "niveles": [{k: (redondear(v, 3) if isinstance(v, float) else v) for k, v in n.items()
                                if k in ("clientes", "pedidos", "errores", "pedidos_por_segundo", "p50_ms", "p95_ms", "p99_ms", "max_ms")}
                               for n in d["niveles"]],
                   "escrituras": escrituras},
    }


def websocket():
    ruta = f"{PRUEBAS_TB2}/ws_latencia.json"
    d = leer(ruta)
    m = d["metadatos"]
    return {
        "id": "websocket_entre_sesiones",
        "que": "Del POST /api/predicciones de una sesión (admin) a la llegada del estacion.regimen a otra (invitado) por el WebSocket",
        "fuente": fuente(ruta),
        "procedencia": procedencia(None, m["momento"], None, f"node {PRUEBAS_TB2}/medir_ws.mjs {m['base']}", d["lecturas"], None,
                                   comando_reconstruido=True, emisor=m["emisor"], receptor=m["receptor"]),
        "cifras": {k: d[k] for k in ("lecturas", "errores_http", "sin_evento", "finales_que_no_coinciden", "respuesta_ms", "evento_ms", "cumple")},
    }


MEDICIONES = [
    cargador_linux_workers,
    lambda: cargador_por_bloques("reports/benchmark_cargador_linux.json", "cargador_linux_bloques_y_workers",
                                 "Carga completa por tamaño de bloque (16, 64 y 128 MiB con 1 y 4 workers) y por workers con 64 MiB, en Linux"),
    lambda: cargador_por_bloques("reports/benchmark_cargador_windows.json", "cargador_windows_bloques_y_workers",
                                 "Carga completa por tamaño de bloque y por workers, en Windows"),
    kmeans_paralelo,
    kmeans_distribuido_local,
    entrenamiento_compose,
    barrera_laboratorio,
    kmeans_gpu,
    lambda: latencia_api("reports/api_latencia.json", "api_latencia_pc4",
                         "Latencia de POST /api/predicciones del lado del cliente (cmd/carga), PC4, directo a la API"),
    lambda: latencia_api(f"{PRUEBAS_TB2}/api_latencia_directa.json", "api_latencia_tb2_directa",
                         "Latencia de POST /api/predicciones (cmd/carga), TB2, directo a la API del Compose"),
    lambda: latencia_api(f"{PRUEBAS_TB2}/api_latencia_caddy.json", "api_latencia_tb2_caddy",
                         "Latencia de POST /api/predicciones (cmd/carga), TB2, por el Caddy de la UI (el camino del navegador)"),
    websocket,
]


def consolidar():
    return {
        "metadatos": {
            "generador": "scripts/metricas_tb2.py",
            "nota": ("Junta los informes de medición del repositorio sin medir nada. Las cifras se copian o se calculan "
                     "de cada fuente; su SHA-256 dice de qué versión salieron. procedencia.no_registrado lista lo que la "
                     "fuente no guardó (en las mediciones anteriores al TB2, la carga de la máquina)."),
            "maquinas": ("rosewt-lenovo es la laptop de desarrollo (14 CPU lógicas); H45-0xx, los PC del laboratorio. "
                         "Los nombres de máquina se registran normalizados (scripts/maquina.py)."),
        },
        "mediciones": [f() for f in MEDICIONES],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--revisar", action="store_true", help="no escribe: sale con 1 si reports/metricas_tb2.json no está al día")
    args = ap.parse_args()
    texto = json.dumps(consolidar(), ensure_ascii=False, indent=2) + "\n"
    if args.revisar:
        al_dia = SALIDA.exists() and SALIDA.read_text(encoding="utf-8") == texto
        print("al día" if al_dia else f"{SALIDA.relative_to(RAIZ)} no está al día: python3 scripts/metricas_tb2.py")
        sys.exit(0 if al_dia else 1)
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito: {SALIDA.relative_to(RAIZ)} ({len(consolidar()['mediciones'])} mediciones)")


if __name__ == "__main__":
    main()
