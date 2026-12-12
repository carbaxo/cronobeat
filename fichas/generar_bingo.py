#!/usr/bin/env python3
"""
Genera los cartones del Bingo de categorías de Cronobeat en PDF.

Cada cartón tiene 4×4 casillas con condiciones ("Años 80", "Título en español",
"Grupo o banda"...). Suena una canción (se escanea una carta con la app) y cada
jugador marca UNA casilla que crea que cumple. Al dar la vuelta a la carta se
comprueba: si no la cumple, se borra la marca.

La primera página son las reglas; después van dos cartones por hoja A4. Como
las cartas, se pueden plastificar y marcar con rotulador borrable.

Uso:
    python generar_bingo.py -o salida/cronobeat-bingo.pdf
    python generar_bingo.py --cartones 20 --semilla 7
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from generar_fichas import AMARILLO, ROSA, TINTA, TURQUESA, ajustar_texto, registrar_fuentes

# ----------------------------------------------------------------- casillas

# Las de época se comprueban con el año del reverso. Con los 7 mazos, cada una
# la cumple entre el 10 % y el 50 % de las canciones (ver README).
EPOCA = [
    "Antes de 1970",
    "Antes de 1980",
    "Años 70",
    "Años 80",
    "Años 90",
    "Años 2000",
    "Años 2010",
    "Del 2000 en adelante",
    "Entre 1975 y 1989",
    "Entre 1985 y 1999",
    "Año par",
    "Año impar",
    "Año acabado en 0 a 4",
    "Año acabado en 5 a 9",
]
TITULO = [
    "Título en español",
    "Título en inglés",
    "Título de una sola palabra",
    "Título de 4 palabras o más",
    "Título con un nombre de persona",
    "Título con un número",
    "Título que habla de amor",
]
ARTISTA = [
    "Grupo o banda",
    "Solista mujer",
    "Solista hombre",
    "Dúo o colaboración",
    "Artista de un solo nombre",
    "Artista con «The» o «Los/Las»",
]
ESPECIAL = [
    "Aciertas el año exacto",
    "Cantas el estribillo",
    "Aciertas título y artista",
]
COMODIN = "COMODÍN\ncualquier canción"

COLOR_TIPO = {
    "epoca": HexColor("#FFE7A6"),
    "titulo": HexColor("#BFF5EA"),
    "artista": HexColor("#FFC9DB"),
    "especial": HexColor("#D9CCFF"),
}
NOMBRE_TIPO = {"epoca": "ÉPOCA", "titulo": "TÍTULO", "artista": "ARTISTA", "especial": "ESPECIAL"}

LADO_REJILLA = 4


def crear_carton(rng: random.Random) -> list[tuple[str, str]]:
    """16 casillas: 6 de época, 4 de título, 4 de artista, 1 especial y 1 comodín."""
    casillas = (
        [("epoca", t) for t in rng.sample(EPOCA, 6)]
        + [("titulo", t) for t in rng.sample(TITULO, 4)]
        + [("artista", t) for t in rng.sample(ARTISTA, 4)]
        + [("especial", rng.choice(ESPECIAL)), ("especial", COMODIN)]
    )
    rng.shuffle(casillas)
    return casillas


def crear_cartones(n: int, semilla: int) -> list[list[tuple[str, str]]]:
    rng = random.Random(semilla)
    cartones, vistos = [], set()
    while len(cartones) < n:
        c = crear_carton(rng)
        clave = frozenset(t for _, t in c)
        if clave not in vistos:  # ningún cartón con las mismas casillas
            vistos.add(clave)
            cartones.append(c)
    return cartones


# ----------------------------------------------------------------- dibujo

def texto_centrado_multilinea(c: Canvas, cx: float, cy: float, lineas: list[str], fuente: str, tam: float):
    alto = tam * 1.18
    y = cy + (len(lineas) - 1) * alto / 2 - tam * 0.35
    c.setFont(fuente, tam)
    for linea in lineas:
        c.drawCentredString(cx, y, linea)
        y -= alto


def dibujar_carton(c: Canvas, x: float, y: float, ancho: float, alto: float, numero: int,
                   casillas: list[tuple[str, str]], fuente: str, negrita: str) -> None:
    # Cabecera
    alto_cab = 13 * mm
    c.setFillColor(TINTA)
    c.roundRect(x, y + alto - alto_cab, ancho, alto_cab, 3 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont(negrita, 15)
    c.drawString(x + 5 * mm, y + alto - alto_cab + 4.3 * mm, "CRONOBEAT")
    c.setFillColor(AMARILLO)
    c.drawString(x + 5 * mm + c.stringWidth("CRONOBEAT ", negrita, 15), y + alto - alto_cab + 4.3 * mm, "BINGO")
    c.setFillColor(white)
    c.setFont(fuente, 10)
    c.drawRightString(x + ancho - 5 * mm, y + alto - alto_cab + 4.6 * mm, f"Cartón nº {numero:02d}")

    # Rejilla
    hueco = 1.6 * mm
    rejilla_alto = alto - alto_cab - 2 * mm
    celda_w = (ancho - hueco * (LADO_REJILLA - 1)) / LADO_REJILLA
    celda_h = (rejilla_alto - hueco * (LADO_REJILLA - 1)) / LADO_REJILLA
    for i, (tipo, texto) in enumerate(casillas):
        fila, col = divmod(i, LADO_REJILLA)
        cx0 = x + col * (celda_w + hueco)
        cy0 = y + rejilla_alto - (fila + 1) * celda_h - fila * hueco
        c.setFillColor(COLOR_TIPO[tipo])
        c.roundRect(cx0, cy0, celda_w, celda_h, 2.5 * mm, stroke=0, fill=1)
        # Etiqueta del tipo
        c.setFillColor(TINTA)
        c.setFont(negrita, 6.5)
        c.drawString(cx0 + 2.2 * mm, cy0 + celda_h - 4.2 * mm, NOMBRE_TIPO[tipo])
        # Texto de la condición
        margen = 3 * mm
        principal, _, subtitulo = texto.partition("\n")
        lineas, tam = ajustar_texto(principal, negrita, celda_w - 2 * margen, 12.5, 8, 3)
        if subtitulo:
            # Título grande y una línea pequeña debajo (p. ej. el comodín).
            texto_centrado_multilinea(c, cx0 + celda_w / 2, cy0 + celda_h / 2 + 1.5 * mm, lineas, negrita, 14)
            sub, tam_sub = ajustar_texto(subtitulo, fuente, celda_w - 2 * margen, 9, 7, 1)
            texto_centrado_multilinea(c, cx0 + celda_w / 2, cy0 + celda_h / 2 - 5 * mm, sub, fuente, tam_sub)
        else:
            texto_centrado_multilinea(c, cx0 + celda_w / 2, cy0 + celda_h / 2 - 1.2 * mm, lineas, negrita, tam)


def dibujar_reglas(c: Canvas, ancho_pag: float, alto_pag: float, fuente: str, negrita: str) -> None:
    x = 22 * mm
    y = alto_pag - 30 * mm
    c.setFillColor(TINTA)
    c.setFont(negrita, 26)
    c.drawString(x, y, "Cronobeat Bingo")
    c.setFillColor(ROSA)
    c.setFont(fuente, 12)
    c.drawString(x, y - 8 * mm, "Bingo de categorías: escucha, adivina y marca.")

    y -= 22 * mm
    c.setFillColor(TINTA)
    c.setFont(negrita, 13)
    c.drawString(x, y, "Qué necesitáis")
    y -= 7 * mm
    c.setFont(fuente, 10.5)
    for linea in [
        "• Un cartón por jugador (o por equipo) y un rotulador borrable, o fichas o monedas.",
        "• Uno o varios mazos de cartas de Cronobeat y el móvil con la app.",
    ]:
        c.drawString(x, y, linea)
        y -= 6 * mm

    y -= 4 * mm
    c.setFont(negrita, 13)
    c.drawString(x, y, "Cómo se juega")
    y -= 7 * mm
    reglas = [
        "Quien hace de DJ roba una carta sin mirar el reverso y la escanea con «Partida rápida».",
        "Mientras suena, cada jugador marca UNA casilla de su cartón que crea que la canción cumple.",
        "El DJ da la vuelta a la carta y lee artista, título y año.",
        "Si la canción no cumple la casilla marcada, se borra la marca. Si la cumple, se queda.",
        "Las casillas de época se comprueban con el año. Las de título y artista, mirando la carta.",
        "En caso de duda (¿es un grupo?, ¿habla de amor?), decide la mayoría de la mesa.",
        "Quien complete primero una fila, columna o diagonal canta «¡LÍNEA!».",
        "Gana quien complete el cartón entero y cante «¡BINGO!».",
    ]
    for i, regla in enumerate(reglas, start=1):
        lineas, _ = ajustar_texto(regla, fuente, ancho_pag - 2 * x - 8 * mm, 10.5, 10.5, 3)
        c.setFillColor(ROSA)
        c.setFont(negrita, 10.5)
        c.drawString(x, y, f"{i}.")
        c.setFillColor(TINTA)
        c.setFont(fuente, 10.5)
        for linea in lineas:
            c.drawString(x + 8 * mm, y, linea)
            y -= 5.6 * mm
        y -= 1.4 * mm

    y -= 4 * mm
    c.setFont(negrita, 13)
    c.drawString(x, y, "Tipos de casilla")
    y -= 9 * mm
    leyenda = [
        ("epoca", "Época: se comprueba con el año del reverso (década, antes/después de, par/impar...)."),
        ("titulo", "Título: idioma, número de palabras, si lleva un nombre o un número, si habla de amor..."),
        ("artista", "Artista: grupo, solista mujer u hombre, dúo o colaboración, nombre único..."),
        ("especial", "Especial: di el año exacto, título y artista, o canta el estribillo ANTES de girar la carta. "
                     "El comodín vale para cualquier canción."),
    ]
    for tipo, texto in leyenda:
        c.setFillColor(COLOR_TIPO[tipo])
        c.roundRect(x, y - 1.6 * mm, 12 * mm, 6 * mm, 1.5 * mm, stroke=0, fill=1)
        c.setFillColor(TINTA)
        c.setFont(fuente, 10)
        lineas, _ = ajustar_texto(texto, fuente, ancho_pag - 2 * x - 16 * mm, 10, 10, 3)
        for linea in lineas:
            c.drawString(x + 16 * mm, y, linea)
            y -= 5.2 * mm
        y -= 3 * mm

    y -= 4 * mm
    c.setFont(negrita, 13)
    c.drawString(x, y, "Variantes")
    y -= 7 * mm
    c.setFont(fuente, 10.5)
    for linea in [
        "• Rápida: gana la primera línea.",
        "• Arriesgada: si fallas una casilla, además pierdes otra marca que ya tuvieras.",
        "• Por mazos: usa solo un mazo (Rock, Latino...) para que la época y el idioma sean más difíciles.",
    ]:
        c.drawString(x, y, linea)
        y -= 6 * mm

    c.setStrokeColor(TURQUESA)
    c.setLineWidth(2)
    c.line(x, 18 * mm, ancho_pag - x, 18 * mm)


def generar(salida: Path, n: int, semilla: int) -> int:
    fuente, negrita = registrar_fuentes()
    ancho_pag, alto_pag = A4
    salida.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(salida), pagesize=A4)
    c.setTitle("Cronobeat Bingo - cartones")

    dibujar_reglas(c, ancho_pag, alto_pag, fuente, negrita)
    c.showPage()

    margen_x = 15 * mm
    ancho = ancho_pag - 2 * margen_x
    alto = 128 * mm
    huecos_y = (alto_pag - 2 * alto) / 3
    cartones = crear_cartones(n, semilla)
    for i, casillas in enumerate(cartones):
        arriba = i % 2 == 0
        y = huecos_y * 2 + alto if arriba else huecos_y
        dibujar_carton(c, margen_x, y, ancho, alto, i + 1, casillas, fuente, negrita)
        if not arriba or i == len(cartones) - 1:
            # línea de corte entre los dos cartones
            c.setStrokeColor(HexColor("#BBBBBB"))
            c.setDash(3, 3)
            c.setLineWidth(0.4)
            c.line(8 * mm, alto_pag / 2, ancho_pag - 8 * mm, alto_pag / 2)
            c.setDash()
            c.showPage()
    c.save()
    return len(cartones)


def main() -> None:
    p = argparse.ArgumentParser(description="Genera los cartones del Bingo de categorías de Cronobeat.")
    p.add_argument("-o", "--salida", type=Path, default=Path("salida/cronobeat-bingo.pdf"))
    p.add_argument("--cartones", type=int, default=12, help="número de cartones (por defecto 12)")
    p.add_argument("--semilla", type=int, default=2026, help="cambia la semilla para otros cartones")
    args = p.parse_args()
    n = generar(args.salida, args.cartones, args.semilla)
    print(f"{n} cartones -> {args.salida}")


if __name__ == "__main__":
    main()
