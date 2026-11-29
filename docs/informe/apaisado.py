"""Pone en horizontal las páginas que el filtro marcó con `::: apaisado` (filtros/informe.lua, punto 8).

    python3 apaisado.py salida/1ACC0065_TB2_202610_Informe_*.docx

En Word, la orientación es de la sección, y una sección termina en el párrafo que lleva sus propiedades
(`w:sectPr`). El filtro deja dos párrafos marcados alrededor de cada figura ancha; este script le pone al
de inicio las propiedades de la página vertical (cierra la sección anterior) y al de fin las de una página
horizontal (cierra la sección de la figura). Las propiedades se copian de las del documento (las de
recursos/plantilla.docx, que Pandoc deja al final del cuerpo), así que el pie de página con el número
sigue igual y la numeración no se reinicia. Solo la primera sección, la de la carátula, conserva
`w:titlePg` (la primera página sin pie); en las demás se quita, para que su primera página lleve número.

Pandoc achica toda imagen al ancho del texto de la hoja vertical (16 cm), así que las imágenes de una
página horizontal se agrandan aquí, sin deformarlas, hasta el ancho del texto horizontal (ANCHO_CM) o
hasta un alto que deje lugar al pie de la figura (ALTO_CM), lo que llegue primero.

Dos `::: apaisado` seguidos, sin nada visible entre ellos, van en una sola sección horizontal, con un salto
de página entre las figuras: si no, quedaría entre los dos una sección vertical vacía, una página en blanco.

Corre después del render y antes de indice.py, que mide las páginas. Un documento sin marcas queda igual.
"""
import os
import re
import sys
import tempfile
import zipfile

MARCA = re.compile(
    r'<w:p(?:\s[^>]*)?>(?:(?!<w:p[\s>]).)*?w:name="_apaisado_(inicio|fin)_(\d+)"(?:(?!</w:p>).)*?</w:p>',
    re.S,
)
SECCION_FINAL = re.compile(r"<w:sectPr\b(?:(?!<w:sectPr\b).)*?</w:sectPr>(?=\s*</w:body>)", re.S)
TITULO = re.compile(r"\s*<w:titlePg\s*/>")
TAMANO = re.compile(r"<w:pgSz\b[^>]*/>")
EXTENSION = re.compile(r'<(wp:extent|a:ext)\s+cx="(\d+)"\s+cy="(\d+)"\s*/>')

# A4 horizontal con 2,5 cm de margen: 24,7 × 16 cm de texto. La figura es una tabla de una celda con
# 0,19 cm de margen a cada lado, y arriba va su pie.
EMU_POR_CM = 360000
ANCHO_CM = 24
ALTO_CM = 14


def agrandar(region: str) -> str:
    """Escala cada imagen de la región para que llene la hoja horizontal sin deformarse."""
    def escalar(m):
        cx, cy = int(m.group(2)), int(m.group(3))
        factor = min(ANCHO_CM * EMU_POR_CM / cx, ALTO_CM * EMU_POR_CM / cy)
        return f'<{m.group(1)} cx="{round(cx * factor)}" cy="{round(cy * factor)}"/>'
    return EXTENSION.sub(escalar, region)


SALTO = '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr><w:r><w:br w:type="page"/></w:r></w:p>'
PARRAFO = re.compile(r"<w:p(?:\s[^>]*)?>.*?</w:p>|<w:p(?:\s[^>]*)?/>", re.S)


def vacio(xml: str) -> bool:
    """Si entre dos marcas no hay nada que se vea: solo espacios o párrafos sin texto, dibujo ni tabla."""
    resto = PARRAFO.sub(lambda m: "" if not re.search(r"<w:(t|drawing|tbl|br)\b", m.group(0)) else m.group(0), xml)
    return resto.strip() == ""


def horizontal(seccion: str) -> str:
    tamano = TAMANO.search(seccion)
    if not tamano:
        raise ValueError("las propiedades de sección no tienen w:pgSz")
    ancho = re.search(r'w:w="(\d+)"', tamano.group(0)).group(1)
    alto = re.search(r'w:h="(\d+)"', tamano.group(0)).group(1)
    return TAMANO.sub(f'<w:pgSz w:w="{alto}" w:h="{ancho}" w:orient="landscape"/>', seccion, count=1)


def con_seccion(parrafo: str, seccion: str) -> str:
    if "</w:pPr>" in parrafo:
        return parrafo.replace("</w:pPr>", seccion + "</w:pPr>", 1)
    return re.sub(r"<w:p(?:\s[^>]*)?>", lambda m: m.group(0) + "<w:pPr>" + seccion + "</w:pPr>", parrafo, count=1)


def procesar(xml: str) -> tuple[str, int]:
    marcas = list(MARCA.finditer(xml))
    if not marcas:
        return xml, 0
    tipos = [m.group(1) for m in marcas]
    if tipos != ["inicio", "fin"] * (len(tipos) // 2) or len(tipos) % 2:
        raise ValueError(f"marcas de página horizontal desparejas: {tipos}")
    final = SECCION_FINAL.search(xml)
    if not final:
        raise ValueError("no se encontraron las propiedades de sección del documento")
    vertical_primera = final.group(0)
    vertical = TITULO.sub("", vertical_primera)
    apaisada = horizontal(vertical)

    # Dos páginas horizontales seguidas, sin nada entre ellas, van en una sola sección con un salto de página:
    # si no, quedaría entre las dos una sección vertical vacía, una página en blanco.
    unidas = {i for i in range(1, len(marcas) - 1, 2) if vacio(xml[marcas[i].end():marcas[i + 1].start()])}

    partes, desde = [], 0
    for i, m in enumerate(marcas):
        entre = xml[desde:m.start()]
        # Lo que hay entre una marca de inicio y la de fin es la página horizontal.
        partes.append(agrandar(entre) if m.group(1) == "fin" else entre)
        if i in unidas:
            partes.append(SALTO)
        elif i - 1 in unidas:
            partes.append(m.group(0))
        else:
            if m.group(1) == "inicio":
                seccion = vertical_primera if i == 0 else vertical
            else:
                seccion = apaisada
            partes.append(con_seccion(m.group(0), seccion))
        desde = m.end()
    partes.append(xml[desde:])
    salida = "".join(partes)
    # La última sección ya no contiene la carátula: su primera página lleva número.
    ultima = SECCION_FINAL.search(salida)
    salida = salida[:ultima.start()] + vertical + salida[ultima.end():]
    return salida, len(marcas) // 2


def main(rutas: list[str]) -> int:
    for ruta in rutas:
        with zipfile.ZipFile(ruta) as z:
            entradas = [(info, z.read(info.filename)) for info in z.infolist()]
        nuevas, n = [], 0
        for info, datos in entradas:
            if info.filename == "word/document.xml":
                xml, n = procesar(datos.decode("utf-8"))
                datos = xml.encode("utf-8")
            nuevas.append((info, datos))
        if n == 0:
            print(f"{ruta}: sin páginas horizontales")
            continue
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ruta) or ".", suffix=".docx")
        os.close(fd)
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for info, datos in nuevas:
                z.writestr(info, datos)
        os.replace(tmp, ruta)
        print(f"{ruta}: {n} página(s) horizontal(es)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
