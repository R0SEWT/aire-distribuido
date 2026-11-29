"""El nombre de máquina que se versiona en los informes de medición.

La laptop de desarrollo aparece en el repositorio como rosewt-lenovo (PR #116): su nombre de host es
la etiqueta de inventario del equipo del trabajo, que no va al repo. nombre_de_maquina() devuelve el
nombre que se registra: el que se pida explícitamente o, si no, el de host, con una etiqueta de
inventario (una A y seis dígitos) cambiada por rosewt-lenovo. normalizar() aplica la misma regla a
los campos de máquina (maquina, host) de un informe ya armado, como los que escriben las
herramientas de Go con os.Hostname().
"""

import re
import socket

LAPTOP = "rosewt-lenovo"
ETIQUETA_DE_INVENTARIO = re.compile(r"^A\d{6}$")
CAMPOS = ("maquina", "host")


def nombre_de_maquina(explicito=None):
    if explicito:
        return explicito
    return normalizar_nombre(socket.gethostname())


def normalizar_nombre(nombre):
    return LAPTOP if isinstance(nombre, str) and ETIQUETA_DE_INVENTARIO.match(nombre) else nombre


def normalizar(dato):
    """Devuelve una copia con los campos de máquina normalizados, en cualquier nivel del JSON."""
    if isinstance(dato, dict):
        return {k: (normalizar_nombre(v) if k in CAMPOS else normalizar(v)) for k, v in dato.items()}
    if isinstance(dato, list):
        return [normalizar(v) for v in dato]
    return dato
