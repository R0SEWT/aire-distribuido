#!/usr/bin/env python3
"""Mide el entrenamiento distribuido de la API real con varios nodos, réplicas y repeticiones.

Contra una API en marcha (el Compose del repo con --scale nodo=N), lanza POST /api/entrenamientos,
espera a que termine y lee GET /api/entrenamientos/{id}. Esa ruta responde desde el almacén de
entrenamientos, que en el Compose es MongoDB (api/entrenamientos.go, almacen/mongo): ms_total,
iteraciones, paro, dif_secuencial y, por ronda, ms_ronda, ms_fusion y ms_por_nodo. ms_total lo mide
la API, no este script; aquí solo se agregan.

Cada configuración (nodos × réplicas) se repite --repes veces, en orden intercalado: en cada
repetición se corren todas las configuraciones, en el orden de las listas. Antes de cada corrida se
espera a que estén libres en el pool tantos nodos como pide (después de un entrenamiento los nodos
vuelven a llamar a la API unos 2 s después) y se anota la carga de la máquina (os.getloadavg) antes y
después: la máquina es la misma en que corren la API, los nodos y este script.

Con replicas = 1 un entrenamiento que coincide con el secuencial deja activo su modelo; con más es
una medición y no lo cambia (docs/api/openapi.yaml). Por eso conviene correrlo en un Compose aparte.

    docker compose -p aire-metricas up --build -d --scale nodo=3
    ADMIN_CLAVE=… python3 scripts/medir_entrenamiento.py --api http://localhost:8080 \\
        --salida reports/entrenamiento_compose.json

La clave del admin va en ADMIN_CLAVE (y el usuario en ADMIN_USUARIO, admin por omisión), no en la
línea de comandos. Solo usa la biblioteca estándar. Sale con 1 si algún entrenamiento no terminó bien.

Un entrenamiento que no termina bien no corta la medición. Si la API lo da por abortado (un nodo se
desconectó, una ronda venció su plazo), su respuesta no trae ms_total, que la API omite a propósito: se
registra con su estado, su error y las rondas que alcanzó. Si falla el pedido mismo (un 422, un nodo que no
vuelve al pool, un plazo vencido), se registra con estado error_cliente y el motivo. En los dos casos se
sigue con la corrida siguiente, el informe se escribe igual y el resumen dice cuántas fallaron y por qué.
"""

import argparse
import datetime as dt
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maquina import nombre_de_maquina  # noqa: E402

FILAS_GOLD = 65873  # reports/estandarizacion.json: n del gold; se comprueba al empezar


class API:
    def __init__(self, base, usuario, clave):
        self.base = base.rstrip("/")
        self.token = None
        self.token = self.pedir("POST", "/api/auth/token", {"usuario": usuario, "clave": clave})["token"]

    def pedir(self, metodo, ruta, cuerpo=None, plazo=10):
        datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
        pedido = urllib.request.Request(self.base + ruta, data=datos, method=metodo)
        pedido.add_header("Content-Type", "application/json")
        if self.token:
            pedido.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(pedido, timeout=plazo) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{metodo} {ruta}: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:200]}") from None


def carga():
    return [round(x, 2) for x in os.getloadavg()]


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def esperar_nodos(api, cuantos, plazo_s=60):
    limite = time.monotonic() + plazo_s
    while True:
        libres = [n for n in api.pedir("GET", "/api/cluster/nodos") if n["libre"]]
        if len(libres) >= cuantos:
            return libres
        if time.monotonic() > limite:
            raise RuntimeError(f"pasaron {plazo_s} s y hay {len(libres)} nodos libres; se necesitan {cuantos}")
        time.sleep(0.2)


def percentil(valores, q):
    """Rango más cercano, como cmd/carga."""
    v = sorted(valores)
    if not v:
        return None
    k = max(1, -(-len(v) * q // 1))  # techo de q·n, al menos 1
    return v[int(min(k, len(v))) - 1]


def entrenar(api, nodos, replicas, semilla, plazo_s=300):
    libres = esperar_nodos(api, nodos)
    antes = carga()
    t0 = time.monotonic()
    aceptado = api.pedir("POST", "/api/entrenamientos", {"nodos": nodos, "replicas": replicas, "semilla": semilla})
    ident = aceptado["id"]
    while True:
        e = api.pedir("GET", f"/api/entrenamientos/{ident}")
        if e["estado"] != "en_curso":
            break
        if time.monotonic() - t0 > plazo_s:
            raise RuntimeError(f"{ident}: sigue en curso después de {plazo_s} s")
        time.sleep(0.05)
    segundos_cliente = time.monotonic() - t0
    despues = carga()
    rondas = e.get("rondas") or []
    ms_ronda = [r["ms_ronda"] for r in rondas]
    por_nodo = {}
    for r in rondas:
        for nombre, ms in r["ms_por_nodo"].items():
            por_nodo.setdefault(nombre, []).append(ms)
    return {
        "id": ident,
        "nodos": nodos,
        "replicas": replicas,
        "filas": FILAS_GOLD * replicas,
        "estado": e["estado"],
        "error": e.get("error"),
        "nodos_usados": e.get("nodos"),
        "workers_por_nodo": {n["nombre"]: n["workers"] for n in libres},
        "iteraciones": e.get("iteraciones"),
        "paro": e.get("paro"),
        "dif_secuencial": e.get("dif_secuencial"),
        "modelo_id": e.get("modelo_id"),
        "ms_total": e.get("ms_total"),
        "ms_rondas_suma": round(sum(ms_ronda), 6),
        "ms_ronda_p50": percentil(ms_ronda, 0.5),
        "ms_ronda_p95": percentil(ms_ronda, 0.95),
        "ms_fusion_suma": round(sum(r["ms_fusion"] for r in rondas), 6),
        "ms_por_nodo_p50": {n: percentil(v, 0.5) for n, v in sorted(por_nodo.items())},
        "segundos_cliente": round(segundos_cliente, 4),
        "carga_antes": antes,
        "carga_despues": despues,
    }


def resumir(corridas, lista_nodos):
    def mediana(xs):
        xs = [x for x in xs if x is not None]
        return statistics.median(xs) if xs else None

    grupos = {}
    for c in corridas:
        grupos.setdefault((c["nodos"], c["replicas"]), []).append(c)
    resumen = []
    for (nodos, replicas), cs in sorted(grupos.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        ok = [c for c in cs if c["estado"] == "terminado"]
        # Un entrenamiento terminado siempre trae ms_total; se filtra igual, por si una respuesta no lo trae.
        totales = [c["ms_total"] for c in ok if c["ms_total"] is not None]
        resumen.append({
            "nodos": nodos,
            "replicas": replicas,
            "filas": FILAS_GOLD * replicas,
            "repeticiones": len(cs),
            "terminadas": len(ok),
            "fallidas": [{"id": c.get("id"), "estado": c["estado"], "error": c.get("error")} for c in cs if c["estado"] != "terminado"],
            "iteraciones": sorted({c["iteraciones"] for c in ok}),
            "ms_total_mediana": mediana(totales),
            "ms_total_min": min(totales) if totales else None,
            "ms_total_max": max(totales) if totales else None,
            "ms_rondas_mediana": mediana([c["ms_rondas_suma"] for c in ok]),
            "ms_ronda_p50_mediana": mediana([c["ms_ronda_p50"] for c in ok]),
            "ms_fuera_de_rondas_mediana": mediana([c["ms_total"] - c["ms_rondas_suma"] for c in ok if c["ms_total"] is not None]),
            "dif_secuencial_max": max((c["dif_secuencial"] for c in ok), default=None),
            "carga_1min_max": max(max(c["carga_antes"][0], c["carga_despues"][0]) for c in cs),
        })
    base = {r["replicas"]: r for r in resumen if r["nodos"] == min(lista_nodos)}
    for r in resumen:
        b = base.get(r["replicas"])
        for campo, nombre in (("ms_total_mediana", "speedup_total"), ("ms_rondas_mediana", "speedup_rondas")):
            r[nombre] = (b[campo] / r[campo]) if b and b[campo] and r[campo] else None
    return resumen


def cifra(valor, formato):
    """Un número con su formato, o una raya si no hay: un entrenamiento abortado no trae ms_total."""
    return "—" if valor is None else format(valor, formato)


def linea_de_corrida(c):
    linea = (f"rep {c['repeticion']} · {c['nodos']} nodo(s) · {c['replicas']:>3} réplicas · {c['estado']} · "
             f"{cifra(c.get('iteraciones'), 'd')} it · ms_total {cifra(c.get('ms_total'), '.1f')} · "
             f"rondas {cifra(c.get('ms_rondas_suma'), '.1f')} ms · carga {c['carga_antes'][0]}")
    return linea if c["estado"] == "terminado" else f"{linea} · {c.get('error') or 'sin motivo'}"


def linea_de_resumen(r):
    linea = (f"{r['replicas']:>3} réplicas · {r['nodos']} nodo(s): ms_total mediana {cifra(r['ms_total_mediana'], '.1f')} "
             f"(speedup {cifra(r['speedup_total'], '.2f')}×), rondas {cifra(r['ms_rondas_mediana'], '.1f')} ms "
             f"(speedup {cifra(r['speedup_rondas'], '.2f')}×)")
    fallidas = r.get("fallidas") or []
    return linea if not fallidas else f"{linea} · {len(fallidas)} de {r['repeticiones']} sin terminar"


def medir(api, lista_nodos, lista_replicas, repes, semilla, avisar=print):
    """Corre todas las configuraciones, en orden intercalado. Una corrida que falla queda registrada y se sigue."""
    corridas = []
    for repeticion in range(1, repes + 1):
        for replicas in lista_replicas:
            for nodos in lista_nodos:
                try:
                    c = entrenar(api, nodos, replicas, semilla)
                except (RuntimeError, OSError, KeyError, ValueError) as e:
                    ahora = carga()
                    c = {"id": None, "nodos": nodos, "replicas": replicas, "filas": FILAS_GOLD * replicas,
                         "estado": "error_cliente", "error": f"{type(e).__name__}: {e}", "ms_total": None,
                         "carga_antes": ahora, "carga_despues": ahora}
                c["repeticion"] = repeticion
                c["orden"] = len(corridas) + 1
                corridas.append(c)
                avisar(linea_de_corrida(c))
    return corridas


def enteros(valor):
    return [int(x) for x in valor.split(",")]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--api", required=True, help="la URL de la API, por ejemplo http://localhost:8080")
    ap.add_argument("--nodos", type=enteros, default=[1, 2, 3])
    ap.add_argument("--replicas", type=enteros, default=[1, 10, 50])
    ap.add_argument("--repes", type=int, default=5)
    ap.add_argument("--semilla", type=int, default=42)
    ap.add_argument("--salida", type=Path, default=RAIZ / "reports" / "entrenamiento_compose.json")
    ap.add_argument("--maquina", help="nombre de máquina que se registra; por omisión, el de host normalizado (scripts/maquina.py)")
    args = ap.parse_args()
    clave = os.environ.get("ADMIN_CLAVE")
    if not clave:
        ap.error("falta ADMIN_CLAVE: la clave de una cuenta admin de la API")

    estandarizacion = json.loads((RAIZ / "reports" / "estandarizacion.json").read_text(encoding="utf-8"))
    if estandarizacion.get("n") != FILAS_GOLD:
        ap.error(f"reports/estandarizacion.json dice n = {estandarizacion.get('n')}, no {FILAS_GOLD}")

    api = API(args.api, os.environ.get("ADMIN_USUARIO", "admin"), clave)
    salud = api.pedir("GET", "/api/salud")
    pool = api.pedir("GET", "/api/cluster/nodos")
    if len(pool) < max(args.nodos):
        ap.error(f"hay {len(pool)} nodos en el pool y se piden hasta {max(args.nodos)}")

    metadatos = {
        "momento": dt.datetime.now().astimezone().isoformat(),
        "maquina": nombre_de_maquina(args.maquina),
        "plataforma": f"{platform.system().lower()}/{platform.machine()}",
        "cpus_logicas": os.cpu_count(),
        "commit": git("rev-parse", "HEAD"),
        "arbol_sucio": bool(git("status", "--porcelain")),
        "python": platform.python_version(),
        "comando": "python3 scripts/medir_entrenamiento.py " + " ".join(sys.argv[1:]),
        "carga_al_empezar": carga(),
    }
    print(f"{metadatos['maquina']} · {len(pool)} nodos en el pool · carga {metadatos['carga_al_empezar']}", flush=True)

    corridas = medir(api, args.nodos, args.replicas, args.repes, args.semilla, lambda linea: print(linea, flush=True))

    informe = {
        "metadatos": {**metadatos, "carga_al_terminar": carga()},
        "parametros": {"api": args.api, "nodos": args.nodos, "replicas": args.replicas, "repeticiones": args.repes,
                       "semilla": args.semilla, "filas_gold": FILAS_GOLD,
                       "orden": "intercalado: en cada repetición, cada réplica con cada número de nodos"},
        "servidor": salud,
        "pool": [{"nombre": n["nombre"], "workers": n["workers"]} for n in pool],
        "medicion": ("ms_total, iteraciones, paro, dif_secuencial y las rondas salen de GET /api/entrenamientos/{id}, "
                     "que la API lee de MongoDB; ms_total lo mide la API desde que reparte el trabajo hasta que termina. "
                     "ms_rondas_suma es la suma de ms_ronda (la barrera de cada iteración: cómputo de los nodos más red); "
                     "ms_fuera_de_rondas = ms_total − ms_rondas_suma (carga del gold en los nodos, fusión y cierre). "
                     "speedup_* es el cociente de medianas contra el menor número de nodos con las mismas réplicas. "
                     "La API, los nodos, MongoDB, Redis y este script corren en la misma máquina."),
        "corridas": corridas,
        "resumen": resumir(corridas, args.nodos),
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"informe: {args.salida}")
    for r in informe["resumen"]:
        print(linea_de_resumen(r))
    sys.exit(0 if all(c["estado"] == "terminado" for c in corridas) else 1)


if __name__ == "__main__":
    main()
