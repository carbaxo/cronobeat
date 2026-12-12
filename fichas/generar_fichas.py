#!/usr/bin/env python3
"""
Genera las cartas de Cronobeat en PDF, listas para imprimir a doble cara.

Cada carta tiene:
  - Anverso: un QR con `cronobeat:dz:<id de Deezer>` que lee la app.
  - Reverso: artista, año (grande) y título, con un color según la década.

Las páginas van alternadas (anversos, reversos, anversos, ...). Los reversos
están colocados en espejo para que coincidan al imprimir a doble cara
volteando por el borde largo.

Uso:
    python generar_fichas.py canciones.csv -o salida/cartas.pdf
    python generar_fichas.py mazos/rock/canciones.csv --mazo Rock -o salida/rock.pdf
    python generar_fichas.py canciones.csv --tam 65 --pagina letter
"""
from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

# ----------------------------------------------------------------- estilo

ROSA = HexColor("#FF4F8B")
TURQUESA = HexColor("#2EE6C5")
AMARILLO = HexColor("#FFC94D")
TINTA = HexColor("#14121F")
GRIS_CORTE = HexColor("#9A9A9A")

# Colores suaves por década (gastan poca tinta).
COLOR_DECADA = {
    1950: "#FFD6A5",
    1960: "#FDFFB6",
    1970: "#CAFFBF",
    1980: "#9BF6FF",
    1990: "#A0C4FF",
    2000: "#BDB2FF",
    2010: "#FFC6FF",
    2020: "#FFADAD",
}
COLOR_OTRAS = "#E6E6E6"

FUENTES_TTF = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
]


def registrar_fuentes() -> tuple[str, str]:
    """Usa una fuente TTF con soporte Unicode si la encuentra; si no, Helvetica."""
    for normal, negrita in FUENTES_TTF:
        if Path(normal).exists() and Path(negrita).exists():
            pdfmetrics.registerFont(TTFont("CartaNormal", normal))
            pdfmetrics.registerFont(TTFont("CartaNegrita", negrita))
            return "CartaNormal", "CartaNegrita"
    return "Helvetica", "Helvetica-Bold"


# ----------------------------------------------------------------- datos

@dataclass
class Carta:
    deezer_id: str
    titulo: str
    artista: str
    anio: int

    @property
    def contenido_qr(self) -> str:
        return f"cronobeat:dz:{self.deezer_id}"


def leer_canciones(ruta: Path) -> list[Carta]:
    cartas: list[Carta] = []
    with ruta.open(newline="", encoding="utf-8-sig") as f:
        for n, fila in enumerate(csv.DictReader(f), start=2):
            dz = (fila.get("deezer_id") or "").strip()
            if not dz:
                print(f"  línea {n}: sin deezer_id, se omite ({fila.get('artista')} - {fila.get('titulo')})",
                      file=sys.stderr)
                continue
            try:
                anio = int((fila.get("anio") or "").strip())
            except ValueError:
                print(f"  línea {n}: año no válido, se omite", file=sys.stderr)
                continue
            cartas.append(Carta(dz, fila["titulo"].strip(), fila["artista"].strip(), anio))
    return cartas


# ----------------------------------------------------------------- dibujo

def ajustar_texto(texto: str, fuente: str, ancho: float, tam_max: float, tam_min: float,
                  max_lineas: int) -> tuple[list[str], float]:
    """Busca el tamaño de letra más grande con el que el texto cabe en max_lineas."""
    tam = tam_max
    while tam >= tam_min:
        lineas = simpleSplit(texto, fuente, tam, ancho)
        if len(lineas) <= max_lineas:
            return lineas, tam
        tam -= 0.5
    lineas = simpleSplit(texto, fuente, tam_min, ancho)[:max_lineas]
    ultima = lineas[-1]
    while ultima and pdfmetrics.stringWidth(ultima + "…", fuente, tam_min) > ancho:
        ultima = ultima[:-1]
    lineas[-1] = ultima.rstrip() + "…"
    return lineas, tam_min


def dibujar_anverso(c: Canvas, x: float, y: float, lado: float, carta: Carta, fuente_negrita: str,
                    mazo: str = "") -> None:
    cx, cy = x + lado / 2, y + lado / 2
    # Anillos de "vinilo" alrededor del QR.
    # El anillo interior queda fuera de la esquina de la zona blanca del QR.
    for color, radio in ((ROSA, 0.475), (TURQUESA, 0.435), (AMARILLO, 0.395)):
        c.setStrokeColor(color)
        c.setLineWidth(lado * 0.02)
        c.circle(cx, cy, lado * radio, stroke=1, fill=0)

    # QR con zona blanca alrededor (unos 4 módulos, lo que piden los lectores).
    tam_qr = lado * 0.40
    c.setFillColor(white)
    margen = lado * 0.06
    c.rect(cx - tam_qr / 2 - margen, cy - tam_qr / 2 - margen, tam_qr + 2 * margen, tam_qr + 2 * margen,
           stroke=0, fill=1)
    qr = QrCodeWidget(carta.contenido_qr, barLevel="M")
    qr.barBorder = 0
    bx1, by1, bx2, by2 = qr.getBounds()
    ancho_qr, alto_qr = bx2 - bx1, by2 - by1
    d = Drawing(tam_qr, tam_qr, transform=[tam_qr / ancho_qr, 0, 0, tam_qr / alto_qr, 0, 0])
    d.add(qr)
    renderPDF.draw(d, c, cx - tam_qr / 2, cy - tam_qr / 2)

    # Nombre del mazo bajo el QR, dentro del anillo interior (no destripa nada).
    if mazo:
        ancho_max = lado * 0.42
        lineas, tam = ajustar_texto(mazo.upper(), fuente_negrita, ancho_max, lado * 0.045, lado * 0.03, 1)
        c.setFillColor(ROSA)
        c.setFont(fuente_negrita, tam)
        c.drawCentredString(cx, cy - tam_qr / 2 - margen - tam * 1.05, lineas[0])


def dibujar_reverso(c: Canvas, x: float, y: float, lado: float, carta: Carta,
                    fuente: str, fuente_negrita: str) -> None:
    decada = carta.anio // 10 * 10
    c.setFillColor(HexColor(COLOR_DECADA.get(decada, COLOR_OTRAS)))
    c.rect(x, y, lado, lado, stroke=0, fill=1)

    c.setFillColor(TINTA)
    margen = lado * 0.08
    ancho = lado - 2 * margen
    cx = x + lado / 2

    # Artista arriba.
    lineas, tam = ajustar_texto(carta.artista, fuente_negrita, ancho, lado * 0.085, lado * 0.05, 2)
    yy = y + lado - margen - tam * 0.8
    c.setFont(fuente_negrita, tam)
    for linea in lineas:
        c.drawCentredString(cx, yy, linea)
        yy -= tam * 1.15

    # Año en el centro.
    tam_anio = lado * 0.27
    c.setFont(fuente_negrita, tam_anio)
    c.drawCentredString(cx, y + lado / 2 - tam_anio * 0.35, str(carta.anio))

    # Título abajo.
    lineas, tam = ajustar_texto(carta.titulo, fuente, ancho, lado * 0.075, lado * 0.045, 3)
    yy = y + margen + (len(lineas) - 1) * tam * 1.15
    c.setFont(fuente, tam)
    for linea in lineas:
        c.drawCentredString(cx, yy, linea)
        yy -= tam * 1.15


def marcas_de_corte(c: Canvas, x0: float, y0: float, columnas: int, filas: int, lado: float) -> None:
    """Pequeñas líneas fuera de la rejilla que marcan por dónde cortar."""
    largo = 5 * mm
    hueco = 1.5 * mm
    c.setStrokeColor(GRIS_CORTE)
    c.setLineWidth(0.3)
    ancho_total, alto_total = columnas * lado, filas * lado
    for i in range(columnas + 1):
        x = x0 + i * lado
        c.line(x, y0 - hueco, x, y0 - hueco - largo)
        c.line(x, y0 + alto_total + hueco, x, y0 + alto_total + hueco + largo)
    for j in range(filas + 1):
        y = y0 + j * lado
        c.line(x0 - hueco, y, x0 - hueco - largo, y)
        c.line(x0 + ancho_total + hueco, y, x0 + ancho_total + hueco + largo, y)


def generar_pdf(cartas: list[Carta], salida: Path, lado_mm: float, pagina, bordes: bool,
                mazo: str = "") -> int:
    fuente, fuente_negrita = registrar_fuentes()
    ancho_pag, alto_pag = pagina
    lado = lado_mm * mm
    margen_min = 12 * mm  # deja sitio a las marcas de corte y al margen de la impresora
    columnas = int((ancho_pag - 2 * margen_min) // lado)
    filas = int((alto_pag - 2 * margen_min) // lado)
    if columnas < 1 or filas < 1:
        raise SystemExit("Las cartas son demasiado grandes para el papel elegido.")
    por_hoja = columnas * filas
    x0 = (ancho_pag - columnas * lado) / 2
    y0 = (alto_pag - filas * lado) / 2

    salida.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(salida), pagesize=pagina)
    c.setTitle(f"Cronobeat - {mazo}" if mazo else "Cronobeat - cartas")

    def posicion(indice: int, espejo: bool) -> tuple[float, float]:
        col, fila = indice % columnas, indice // columnas
        if espejo:
            col = columnas - 1 - col
        return x0 + col * lado, y0 + (filas - 1 - fila) * lado

    hojas = [cartas[i:i + por_hoja] for i in range(0, len(cartas), por_hoja)]
    for hoja in hojas:
        # Anversos
        for i, carta in enumerate(hoja):
            x, y = posicion(i, espejo=False)
            dibujar_anverso(c, x, y, lado, carta, fuente_negrita, mazo)
            if bordes:
                c.setStrokeColor(GRIS_CORTE)
                c.setLineWidth(0.2)
                c.rect(x, y, lado, lado, stroke=1, fill=0)
        marcas_de_corte(c, x0, y0, columnas, filas, lado)
        c.showPage()
        # Reversos (en espejo)
        for i, carta in enumerate(hoja):
            x, y = posicion(i, espejo=True)
            dibujar_reverso(c, x, y, lado, carta, fuente, fuente_negrita)
        marcas_de_corte(c, x0, y0, columnas, filas, lado)
        c.showPage()
    c.save()
    return len(hojas)


def main() -> None:
    p = argparse.ArgumentParser(description="Genera las cartas de Cronobeat en PDF.")
    p.add_argument("csv", type=Path, help="CSV con columnas deezer_id,titulo,artista,anio")
    p.add_argument("-o", "--salida", type=Path, default=Path("salida/cartas.pdf"))
    p.add_argument("--tam", type=float, default=60, help="lado de la carta en mm (por defecto 60)")
    p.add_argument("--pagina", choices=["a4", "letter"], default="a4")
    p.add_argument("--bordes", action="store_true", help="dibuja el contorno de cada carta en el anverso")
    p.add_argument("--mazo", default="", help="nombre del mazo, impreso bajo el QR (p. ej. \"Rock\")")
    args = p.parse_args()

    cartas = leer_canciones(args.csv)
    if not cartas:
        raise SystemExit("No hay cartas válidas en el CSV.")
    pagina = A4 if args.pagina == "a4" else letter
    hojas = generar_pdf(cartas, args.salida, args.tam, pagina, args.bordes, args.mazo)
    print(f"{len(cartas)} cartas en {hojas} hojas ({hojas * 2} páginas) -> {args.salida}")
    print("Imprime a doble cara, volteando por el borde largo, y al 100 % (sin 'ajustar a página').")


if __name__ == "__main__":
    main()
