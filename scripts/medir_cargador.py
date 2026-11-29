#!/usr/bin/env python3
"""Mide el cargador por tamaño de bloque y por workers, y guarda las corridas con su procedencia.

Es el mismo experimento del benchmark de Windows (reports/benchmark_cargador_windows.json), en la
máquina donde se corra:

1. scripts/benchmark-bloques.py con el binario de cmd/cargar: bloques de 16, 64 y 128 MiB, con 1 y 4
   workers, 10 repeticiones cada uno (las fija ese script).
2. cmd/cargar -bloque 64MB -workers 1,2,4,8,12 -bench 10.

Cada corrida deja su benchmark_cargador.json (datos.MedirCarga: tiempos, mediana, speedup, huellas
de la entrada y de las salidas) en --trabajo, que no se versiona. La salida junta los cuatro tal
cual, en el formato de --agrupar de benchmark-bloques.py ({"tamanos": [...], "workers": {...}}),
pero sin quitarles la máquina, y suma "procedencia": máquina, fecha, commit, comandos y la carga de
la máquina (os.getloadavg) antes y después.

    go build -o /tmp/cargar ./cmd/cargar
    python3 scripts/medir_cargador.py --cargador /tmp/cargar --entrada data/bronze/oefa.csv \\
        --trabajo /tmp/bench-cargador --salida reports/benchmark_cargador_linux.json

Solo usa la biblioteca estándar.
"""

import argparse
import datetime as dt
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maquina import nombre_de_maquina, normalizar  # noqa: E402

BLOQUES = (16, 64, 128)
WORKERS = "1,2,4,8,12"
REPETICIONES = 10


def carga():
    return [round(x, 2) for x in os.getloadavg()]


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def correr(comando, registro):
    with registro.open("w", encoding="utf-8") as log:
        log.write("$ " + " ".join(map(str, comando)) + "\n\n")
        log.flush()
        r = subprocess.run(comando, cwd=RAIZ, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f"falló {comando[0]} (salida {r.returncode}); revisa {registro}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cargador", type=Path, required=True, help="binario de cmd/cargar")
    ap.add_argument("--entrada", type=Path, required=True, help="el CSV largo de OEFA (bronze)")
    ap.add_argument("--trabajo", type=Path, required=True, help="directorio nuevo para la evidencia cruda")
    ap.add_argument("--salida", type=Path, default=RAIZ / "reports" / "benchmark_cargador_linux.json")
    ap.add_argument("--maquina", help="nombre de máquina que se registra; por omisión, el de host normalizado (scripts/maquina.py)")
    args = ap.parse_args()
    args.trabajo.mkdir(parents=True)

    antes = carga()
    inicio = dt.datetime.now().astimezone().isoformat()
    bloques = args.trabajo / "bloques"
    medir_bloques = [sys.executable, "scripts/benchmark-bloques.py", str(args.cargador.resolve()),
                     str(args.entrada.resolve()), str(bloques), "--tamanos", ",".join(map(str, BLOQUES))]
    print("bloques de " + ", ".join(map(str, BLOQUES)) + " MiB con 1 y 4 workers…", flush=True)
    correr(medir_bloques, args.trabajo / "bloques.txt")
    workers = args.trabajo / "workers-64MiB"
    workers.mkdir()
    medir_workers = [str(args.cargador.resolve()), "-entrada", str(args.entrada.resolve()), "-bloque", "64MB",
                     "-workers", WORKERS, "-bench", str(REPETICIONES), "-silver", str(workers / "silver.csv"),
                     "-gold", str(workers / "gold.csv"), "-reports", str(workers)]
    print(f"workers {WORKERS} con bloques de 64 MiB…", flush=True)
    correr(medir_workers, args.trabajo / "workers.txt")
    despues = carga()

    leer = lambda p: json.loads(p.read_text(encoding="utf-8"))
    informe = {
        "procedencia": {
            "maquina": nombre_de_maquina(args.maquina),
            "plataforma": f"{platform.system().lower()}/{platform.machine()}",
            "cpus_logicas": os.cpu_count(),
            "inicio": inicio,
            "fin": dt.datetime.now().astimezone().isoformat(),
            "commit": git("rev-parse", "HEAD"),
            "arbol_sucio": bool(git("status", "--porcelain")),
            "comandos": [" ".join(medir_bloques), " ".join(medir_workers)],
            "carga_antes": antes,
            "carga_despues": despues,
            "nota": "carga_despues incluye la del propio cargador, que usa hasta 12 workers; carga_antes es la de la máquina antes de empezar.",
        },
        # cmd/cargar guarda os.Hostname() en host y metadatos.maquina: se normaliza igual.
        "tamanos": [normalizar(leer(bloques / f"{b}MiB" / "benchmark_cargador.json")) for b in BLOQUES],
        "workers": normalizar(leer(workers / "benchmark_cargador.json")),
    }
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"informe: {args.salida} · carga antes {antes}, después {despues}")


if __name__ == "__main__":
    main()
