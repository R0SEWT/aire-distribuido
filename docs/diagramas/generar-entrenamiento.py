"""Genera pipeline-entrenamiento.drawio y secuencia-entrenamiento.drawio en la carpeta que se le pasa.

    python3 generar-entrenamiento.py .
    drawio -x -f png -e -b 12 -s 2 -o pipeline-entrenamiento.png pipeline-entrenamiento.drawio
    drawio -x -f png -e -b 12 -s 2 -o secuencia-entrenamiento.png secuencia-entrenamiento.drawio

Los dos son para una hoja horizontal. Cuentan un entrenamiento distribuido tal como lo hace el código:
el handler de POST /api/entrenamientos (api/entrenamientos.go), la goroutine correr del coordinador,
el pool de nodos en :7070 (cluster/pool.go, cluster/reunir.go), la ronda con una goroutine por nodo y
un WaitGroup (protocolo/coordinador.go), la fusión y el cierre de la iteración (cluster/lloyd.go,
kmeans/), el nodo (cmd/nodo, cluster/nodo.go, kmeans/nodo.go) y lo que se guarda y se avisa en cada
ronda y al final. Si el código cambia, hay que revisar los textos.

El .drawio se puede editar a mano en draw.io; este script solo evita calcular las posiciones.
"""
import sys
from html import escape
from pathlib import Path

DEST = Path(sys.argv[1])


class Diagrama:
    def __init__(self):
        self.celdas = []
        self.n = 0

    def _id(self, prefijo):
        self.n += 1
        return f"{prefijo}{self.n}"

    def caja(self, x, y, w, h, valor, estilo):
        ident = self._id("c")
        self.celdas.append(f'<mxCell id="{ident}" value="{escape(valor, quote=True)}" style="{estilo}" vertex="1" parent="1">'
                           f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return ident

    def flecha(self, origen, destino, estilo, valor="", puntos=(), pos=0):
        ident = self._id("e")
        pts = ""
        if puntos:
            pts = '<Array as="points">' + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in puntos) + "</Array>"
        self.celdas.append(f'<mxCell id="{ident}" value="{escape(valor, quote=True)}" style="{estilo}" edge="1" parent="1" '
                           f'source="{origen}" target="{destino}"><mxGeometry x="{pos}" relative="1" as="geometry">{pts}</mxGeometry></mxCell>')
        return ident

    def linea(self, x1, y1, x2, y2, estilo, valor=""):
        """Una flecha entre dos puntos, sin cajas: los mensajes de la secuencia y las líneas de vida."""
        ident = self._id("l")
        self.celdas.append(f'<mxCell id="{ident}" value="{escape(valor, quote=True)}" style="{estilo}" edge="1" parent="1">'
                           f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/>'
                           f'<mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')
        return ident

    def xml(self):
        return ('<mxGraphModel adaptiveColors="auto" grid="0" page="0">\n  <root>\n    <mxCell id="0"/>\n    <mxCell id="1" parent="0"/>\n    '
                + "\n    ".join(self.celdas) + "\n  </root>\n</mxGraphModel>\n")


FONDO = "swimlane;html=1;startSize=30;fontStyle=1;fontSize=15;fillColor=#ffffff;strokeColor=#555555;strokeWidth=2;swimlaneFillColor=#ffffff;"
TEXTO = "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=14;fontColor=#333333;"
ETIQUETA = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;fontSize=13;fontColor=#222222;"
            "labelBackgroundColor=#ffffff;strokeColor=#444444;strokeWidth=1.5;")
VERDE = ("#e3f1e5", "#2e7d32", "#1b3d1f")
ROJO = ("#fbe9e7", "#c62828", "#5e1512")
AZUL = ("#e6eef9", "#1f5fa8", "#13355e")
AZUL_OSCURO = ("#d4e2f6", "#13355e", "#0c2340")
GRIS = ("#f1f1f1", "#666666", "#222222")
AMARILLO = ("#fdf6e0", "#c9a227", "#3d3000")
CIL = "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=12;"


def bloque(d, x, y, w, h, titulo, lineas, color, forma="rounded=0;", tam=14, alinear="center", vertical="middle"):
    relleno, borde, texto = color
    valor = (f"<b>{titulo}</b><br>" if titulo else "") + "<br>".join(lineas)
    return d.caja(x, y, w, h, valor, f"{forma}whiteSpace=wrap;html=1;fillColor={relleno};strokeColor={borde};"
                                     f"fontColor={texto};fontSize={tam};align={alinear};verticalAlign={vertical};spacing=8;")


def pipeline():
    """Un entrenamiento de punta a punta, en horizontal: unas 2 260 unidades de ancho por 1 000 de alto."""
    d = Diagrama()
    e = ETIQUETA

    spa = bloque(d, 20, 220, 230, 200, "SPA · pantalla Entrenamiento",
                 ["el admin elige nodos,", "réplicas y semilla", "y lanza el entrenamiento", "", "sigue cada ronda", "por el WebSocket"], GRIS)

    d.caja(440, 20, 1060, 770, "proceso api · cmd/api (una sola máquina)", FONDO)
    handler = bloque(d, 465, 70, 330, 250, "handler iniciarEntrenamiento",
                     ["net/http en :8080 · JWT con rol admin", "valida el pedido (400)", "semáforo: un entrenamiento a la vez (409)",
                      "pool.Tomar(K): K nodos libres (422)", "crea el entrenamiento en MongoDB", "go correr(…) y responde 202 {id}"],
                     AZUL, alinear="left")
    coord = bloque(d, 850, 70, 625, 450, "coordinador · goroutine correr(), una por entrenamiento", [
        "1. CARGAR a los K nodos a la vez; espera cada LISTO (plazo de 30 s)",
        "2. por ronda t, protocolo.Ronda: una goroutine por nodo escribe ITERAR {t, centroides} en su socket "
        "y lee su PARCIAL con plazo de 10 s; un sync.WaitGroup espera a todas: la barrera",
        "3. kmeans.Fusionar: suma los parciales en orden de nodo 1…K, no de llegada",
        "4. CerrarIteracion: actualiza los centroides; si se movieron más que la tolerancia y quedan iteraciones, ronda t+1",
        "5. una pasada más con los centroides finales",
        "6. FIN a cada nodo y cierra las conexiones; los nodos vuelven a llamar",
        "7. compuerta: con 1 réplica y a ≤ 10⁻⁹ del K-Means secuencial, ActivarModelo",
        "",
        "<i>Si un nodo no responde a tiempo: ERROR a los nodos, entrenamiento abortado y sin modelo.</i>"],
        AZUL_OSCURO, alinear="left")
    hub = bloque(d, 465, 380, 330, 130, "hub del WebSocket · /ws",
                 ["canales de alta, baja y difusión", "eventos entrenamiento.ronda", "y entrenamiento.fin"], AZUL)
    activo = bloque(d, 465, 570, 330, 150, "modelo activo, en memoria",
                    ["ActivarModelo: Store en un atomic.Pointer", "las predicciones lo leen sin lock", "y no pasan por el clúster"], AZUL)
    pool = bloque(d, 950, 580, 470, 140, "pool de nodos · net.Listen(\"tcp\", \":7070\")",
                  ["Accept en un bucle; go saludar(conn):", "espera el HOLA (5 s)",
                   "latido PING / PONG cada 5 s a los nodos libres"], AZUL, alinear="left")

    d.caja(1700, 20, 560, 770, "nodos · K procesos cmd/nodo, cada uno en su contenedor o su PC", FONDO)
    n1 = bloque(d, 1720, 65, 520, 470, "nodo 1 · cmd/nodo", [], AZUL, tam=15, vertical="top")
    d.caja(1735, 105, 490, 140,
           "net.Dialer.DialContext(\"tcp\", \"api:7070\"), y se presenta: HOLA {versión, nodo, workers}<br>"
           "CARGAR: lee su rango [desde, hasta) del gold local y comprueba su sha256 (la huella) → LISTO<br>"
           "ITERAR {t, centroides} → kmeans.ParcialesPorChunks:", TEXTO)
    canal = bloque(d, 1740, 270, 130, 80, "canal", ["índices de chunk"], AMARILLO, tam=13)
    gs = [bloque(d, 1905, 250 + 52 * i, 130, 42, "", [f"goroutine {w}"], VERDE, "rounded=1;", tam=13) for i, w in enumerate(("1", "2", "W"))]
    partes = bloque(d, 2070, 270, 140, 80, "P[b]", ["un parcial", "por chunk"], AMARILLO, tam=13)
    suma = bloque(d, 1740, 435, 470, 85, "", ["sync.WaitGroup: espera los C chunks; suma en orden de chunk",
                                              "→ PARCIAL {t, sumas k×D, conteos k, inercia}"], VERDE, tam=13)
    fina = e.replace("strokeWidth=1.5", "strokeWidth=1.2").replace("fontSize=13", "fontSize=12")
    for g in gs:
        d.flecha(canal, g, fina + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
        d.flecha(g, partes, fina + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
    d.flecha(partes, suma, fina + "exitX=0.5;exitY=1;entryX=0.85;entryY=0;")
    n2 = bloque(d, 1720, 565, 520, 90, "nodo 2 · cmd/nodo", ["lo mismo, sobre su rango"], AZUL)
    nk = bloque(d, 1720, 675, 520, 90, "nodo K · cmd/nodo", ["lo mismo, sobre su rango [nₖ₋₁, N)"], AZUL)

    mongo = bloque(d, 745, 840, 330, 150, "MongoDB", ["entrenamientos: el pedido, cada ronda y el cierre", "modelos: el modelo activado"], VERDE, CIL)
    redis = bloque(d, 1120, 840, 330, 150, "Redis", ["entrenamiento:{id}:punto: los centroides", "de cada ronda · modelo:activo"], ROJO, CIL)
    d.caja(1700, 820, 560, 175,
           "<b>TCP: un objeto JSON por línea</b> (bufio + encoding/json), con plazos de lectura y escritura del socket.<br>"
           "API → nodo: CARGAR, ITERAR, FIN (ERROR si se aborta)<br>"
           "nodo → API: HOLA, LISTO, PARCIAL<br>"
           "Entre procesos, sockets TCP; dentro de cada proceso, goroutines, canales y sync.WaitGroup.", TEXTO)

    d.flecha(spa, handler, e + "exitX=1;exitY=0.2;entryX=0;entryY=0.76;", "POST /api/entrenamientos<br>JWT admin · 202 {id}")
    d.flecha(handler, coord, e + "exitX=1;exitY=0.4;entryX=0;entryY=0.222;")
    d.flecha(coord, hub, e + "exitX=0;exitY=0.833;entryX=1;entryY=0.5;")
    d.flecha(hub, spa, e + "exitX=0;exitY=0.5;entryX=0.5;entryY=1;", "WebSocket", puntos=[(135, 445)])
    d.flecha(pool, coord, e + "exitX=0.5;exitY=0;entryX=0.536;entryY=1;", "los K enlaces TCP")
    d.flecha(coord, n1, e + "exitX=1;exitY=0.25;entryX=0;entryY=0.2494;", "TCP :7070<br>CARGAR · ITERAR · FIN")
    d.flecha(n1, coord, e + "exitX=0;exitY=0.604;entryX=1;entryY=0.62;", "LISTO · PARCIAL")
    d.flecha(n2, pool, e + "exitX=0;exitY=0.5;entryX=1;entryY=0.3;", "Dial api:7070 · HOLA")
    d.flecha(nk, pool, e + "exitX=0;exitY=0.5;entryX=1;entryY=0.75;")
    d.flecha(coord, activo, e + "exitX=0.032;exitY=1;entryX=1;entryY=0.5;", puntos=[(870, 645)])
    d.flecha(coord, mongo, e + "exitX=0.096;exitY=1;entryX=0.5;entryY=0;", "cada ronda (por un canal) · el cierre · el modelo", pos=0.62)
    d.flecha(coord, redis, e + "exitX=0.96;exitY=1;entryX=0.5;entryY=0;", "el punto de cada ronda · modelo:activo",
             puntos=[(1450, 805), (1285, 805)], pos=0.55)
    return d.xml()


def secuencia():
    """Una corrida completa entre la SPA, el coordinador y los nodos, en horizontal."""
    d = Diagrama()
    ancho_caja, alto_caja, y0 = 200, 56, 20
    actores = [("SPA (admin)", 120, GRIS), ("MongoDB", 380, VERDE), ("Redis", 620, ROJO),
               ("API · coordinador", 920, AZUL_OSCURO), ("nodo 1", 1320, AZUL), ("nodo K", 1700, AZUL)]
    x = {nombre: cx for nombre, cx, _ in actores}
    msg = ("html=1;endArrow=block;endFill=1;fontSize=14;fontColor=#222222;labelBackgroundColor=#ffffff;"
           "strokeColor=#333333;strokeWidth=1.5;verticalAlign=bottom;")
    vuelta = msg.replace("endArrow=block;endFill=1;", "endArrow=open;endFill=0;dashed=1;")
    nota = "rounded=0;whiteSpace=wrap;html=1;fillColor=#fdf6e0;strokeColor=#c9a227;fontColor=#3d3000;fontSize=13;spacing=4;"
    marco = ("rounded=0;whiteSpace=wrap;html=1;fillColor=none;dashed=1;strokeColor=#1f5fa8;strokeWidth=1.5;"
             "align=left;verticalAlign=top;fontColor=#13355e;fontSize=13;spacingLeft=8;")

    y = y0 + alto_caja + 40
    pasos = []

    def mensaje(a, b, texto, punteado=False):
        nonlocal y
        pasos.append(("m", a, b, texto, punteado, y))
        y += 38

    def anotar(a, b, texto, alto=44):
        nonlocal y
        pasos.append(("n", a, b, texto, alto, y))
        y += alto + 14

    anotar("nodo 1", "nodo K", "antes: cada nodo marca con net.Dialer.DialContext(\"tcp\", \"api:7070\"); el pool hace Accept "
                               "y una goroutine por conexión espera su HOLA (5 s)", 56)
    mensaje("nodo 1", "API · coordinador", "HOLA {versión, nodo, workers}")
    mensaje("nodo K", "API · coordinador", "HOLA {versión, nodo, workers}")
    mensaje("SPA (admin)", "API · coordinador", "POST /api/entrenamientos {nodos, réplicas, semilla} · JWT admin")
    anotar("API · coordinador", "API · coordinador", "valida (400) · semáforo (409) · pool.Tomar(K) (422)")
    mensaje("API · coordinador", "MongoDB", "crea el entrenamiento (en curso)")
    mensaje("API · coordinador", "SPA (admin)", "202 {id} · go correr()", punteado=True)
    mensaje("API · coordinador", "nodo 1", "CARGAR {rango [0, n₁), huella}")
    mensaje("API · coordinador", "nodo K", "CARGAR {rango [nₖ₋₁, N), huella}")
    mensaje("nodo 1", "API · coordinador", "LISTO {n, huella}", punteado=True)
    mensaje("nodo K", "API · coordinador", "LISTO {n, huella}", punteado=True)
    inicio_bucle = y
    y += 40
    anotar("API · coordinador", "nodo K", "una goroutine por nodo: escribe ITERAR en su socket y lee el PARCIAL con plazo de 10 s")
    mensaje("API · coordinador", "nodo 1", "ITERAR {t, centroides k×D}")
    mensaje("API · coordinador", "nodo K", "ITERAR {t, centroides k×D}")
    anotar("nodo 1", "nodo K", "kmeans.ParcialesPorChunks: canal de chunks → W goroutines → sync.WaitGroup → suma en orden de chunk", 56)
    mensaje("nodo 1", "API · coordinador", "PARCIAL {t, sumas, conteos, inercia}", punteado=True)
    mensaje("nodo K", "API · coordinador", "PARCIAL {t, sumas, conteos, inercia}", punteado=True)
    anotar("API · coordinador", "nodo K", "<b>barrera</b>: WaitGroup.Wait() · Fusionar en orden de nodo 1…K, no de llegada · "
                                          "CerrarIteracion: actualiza los centroides · ¿convergió?", 56)
    mensaje("API · coordinador", "MongoDB", "la ronda (entrenamientos)")
    mensaje("API · coordinador", "Redis", "entrenamiento:{id}:punto")
    mensaje("API · coordinador", "SPA (admin)", "WebSocket · entrenamiento.ronda")
    fin_bucle = y
    y += 30
    anotar("API · coordinador", "nodo K", "una pasada más con los centroides finales (ITERAR → PARCIAL)")
    mensaje("API · coordinador", "nodo 1", "FIN · cierra la conexión")
    mensaje("API · coordinador", "nodo K", "FIN · cierra la conexión")
    mensaje("nodo K", "API · coordinador", "vuelve a llamar: Dial + HOLA", punteado=True)
    anotar("API · coordinador", "API · coordinador", "compuerta: 1 réplica y ≤ 10⁻⁹ del secuencial → ActivarModelo (atomic.Pointer)", 56)
    mensaje("API · coordinador", "MongoDB", "el modelo (modelos) y el cierre del entrenamiento")
    mensaje("API · coordinador", "Redis", "modelo:activo")
    mensaje("API · coordinador", "SPA (admin)", "WebSocket · entrenamiento.fin")
    anotar("API · coordinador", "nodo K", "si vence un plazo: ERROR a los nodos, entrenamiento abortado y sin modelo; los nodos vuelven a llamar")
    alto_total = y + 10

    # Líneas de vida primero, para que queden detrás.
    for nombre, cx, color in actores:
        relleno, borde, texto = color
        d.linea(cx, y0 + alto_caja, cx, alto_total, f"endArrow=none;html=1;strokeColor={borde};strokeWidth=2;")
        d.caja(cx - ancho_caja / 2, y0, ancho_caja, alto_caja, f"<b>{nombre}</b>",
               f"rounded=0;whiteSpace=wrap;html=1;fillColor={relleno};strokeColor={borde};fontColor={texto};fontSize=16;")
    izq = min(x.values()) - ancho_caja / 2 - 10
    der = max(x.values()) + ancho_caja / 2 + 10
    d.caja(x["MongoDB"] - 120, inicio_bucle, der - x["MongoDB"] + 120 - 10, fin_bucle - inicio_bucle,
           "<b>loop</b> [ronda t, hasta converger o max_iter]", marco)
    for tipo, a, b, texto, extra, yy in pasos:
        if tipo == "m":
            d.linea(x[a], yy + 30, x[b], yy + 30, vuelta if extra else msg, texto)
        else:
            xa, xb = min(x[a], x[b]), max(x[a], x[b])
            if xa == xb:
                xa, xb = xa - 230, xa + 230
            else:
                xa, xb = xa - 90, xb + 90
            d.caja(xa, yy, xb - xa, extra, texto, nota)
    _ = izq
    return d.xml()


(DEST / "pipeline-entrenamiento.drawio").write_text(pipeline(), encoding="utf-8")
print("escrito", DEST / "pipeline-entrenamiento.drawio")
(DEST / "secuencia-entrenamiento.drawio").write_text(secuencia(), encoding="utf-8")
print("escrito", DEST / "secuencia-entrenamiento.drawio")
