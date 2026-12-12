#!/usr/bin/env python3
"""
Genera en STL las cajas de Cronobeat para impresión 3D: un cuerpo con tapa deslizante
para un mazo de cartas plastificadas y una tapa por mazo con su nombre grabado.

Medidas por defecto (mm), pensadas para cartas de 60 mm plastificadas con fundas de
125 micras y recortadas dejando unos 3 mm de borde:

    carta plastificada   66 × 66, unos 0,45 de grosor  -> 60 cartas = 27 mm
    hueco interior       68 × 68 × 30  (1 mm de holgura por lado y 3 mm de altura extra)

Todo se cambia con opciones; mira `--help`.

Imprime el cuerpo boca arriba y la tapa plana con el texto hacia arriba. No necesitan
soportes. Si la tapa entra muy dura o muy floja, ajusta `--holgura-tapa`.

Uso:
    python generar_cajas.py                 # cuerpo + las 7 tapas en stl/
    python generar_cajas.py --vistas        # además, PNG de vista previa en vistas/
    python generar_cajas.py --grosor-carta 0.55 --cartas 60
"""
from __future__ import annotations

import argparse
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath

MAZOS = {
    "variado": "Variado",
    "espanol": "Español",
    "rock": "Rock",
    "pop": "Pop",
    "placeres": "Placeres culpables",
    "verano": "Fiesta de verano",
    "latino": "Latino",
}

FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


@dataclass
class Medidas:
    carta: float = 66.0          # lado de la carta plastificada
    holgura_carta: float = 1.0   # por cada lado
    grosor_carta: float = 0.45
    cartas: int = 60
    altura_extra: float = 3.0    # aire por encima del mazo
    pared: float = 2.0
    suelo: float = 1.6
    tapa: float = 2.0            # grosor de la tapa
    ranura: float = 1.0          # cuánto entra la tapa en cada pared
    labio: float = 1.0           # pared por encima de la tapa
    holgura_tapa: float = 0.25   # holgura de la tapa en la ranura (lateral y vertical/2)
    radio_esquina: float = 3.0
    grabado: float = 0.6         # profundidad del texto

    @property
    def interior(self) -> float:
        return self.carta + 2 * self.holgura_carta

    @property
    def exterior(self) -> float:
        return self.interior + 2 * self.pared

    @property
    def alto_mazo(self) -> float:
        return self.cartas * self.grosor_carta + self.altura_extra

    @property
    def z_ranura(self) -> float:
        return self.suelo + self.alto_mazo

    @property
    def alto_ranura(self) -> float:
        return self.tapa + 2 * self.holgura_tapa

    @property
    def alto_total(self) -> float:
        return self.z_ranura + self.alto_ranura + self.labio


# ----------------------------------------------------------------- utilidades

def caja(x0, y0, z0, x1, y1, z1) -> Manifold:
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rectangulo_redondeado(ancho: float, largo: float, radio: float) -> CrossSection:
    r = min(radio, ancho / 2 - 0.01, largo / 2 - 0.01)
    return (CrossSection.square((ancho - 2 * r, largo - 2 * r))
            .translate((r, r))
            .offset(r, JoinType.Round, quality=48))


def texto_2d(texto: str, tam: float) -> CrossSection:
    """Contornos del texto como CrossSection, con los huecos de las letras bien orientados."""
    fuente = next((f for f in FUENTES if Path(f).exists()), None)
    prop = FontProperties(fname=fuente) if fuente else FontProperties(weight="bold")
    trazos = [np.asarray(p, dtype=float) for p in TextPath((0, 0), texto, size=tam, prop=prop).to_polygons()]
    trazos = [p[:-1] if np.allclose(p[0], p[-1]) else p for p in trazos if len(p) >= 3]
    caminos = [MplPath(p) for p in trazos]
    orientados = []
    for i, p in enumerate(trazos):
        # Profundidad de anidamiento: par = contorno exterior, impar = hueco.
        punto = p[0]
        profundidad = sum(1 for j, c in enumerate(caminos) if j != i and c.contains_point(punto))
        area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        antihorario = area > 0
        if (profundidad % 2 == 0) != antihorario:
            p = p[::-1]
        orientados.append(p)
    return CrossSection(orientados)


def texto_centrado(texto: str, tam: float, ancho_max: float, cx: float, cy: float) -> CrossSection:
    seccion = texto_2d(texto, tam)
    (x0, y0), (x1, y1) = _limites(seccion)
    if x1 - x0 > ancho_max:
        seccion = texto_2d(texto, tam * ancho_max / (x1 - x0))
        (x0, y0), (x1, y1) = _limites(seccion)
    return seccion.translate((cx - (x0 + x1) / 2, cy - (y0 + y1) / 2))


def _limites(seccion: CrossSection):
    b = seccion.bounds()
    return (b[0], b[1]), (b[2], b[3])


# ----------------------------------------------------------------- piezas

def cuerpo(m: Medidas) -> Manifold:
    ext, h, p = m.exterior, m.alto_total, m.pared
    solido = rectangulo_redondeado(ext, ext, m.radio_esquina).extrude(h)

    hueco = caja(p, p, m.suelo, ext - p, ext - p, h + 1)
    # Ranuras de la tapa: entran en las paredes laterales y en la trasera, y salen por delante.
    ranura = caja(p - m.ranura, -1, m.z_ranura, ext - p + m.ranura, ext - p + m.ranura, m.z_ranura + m.alto_ranura)
    # La pared delantera se rebaja hasta la ranura para que pase la tapa.
    frente = caja(p - m.ranura, -1, m.z_ranura, ext - p + m.ranura, p + 0.01, h + 1)
    # Hueco para el pulgar en la pared delantera.
    radio_pulgar = min(13.0, m.alto_mazo * 0.45)
    pulgar = (Manifold.cylinder(p + 2, radio_pulgar, radio_pulgar, quality=64)
              .rotate((-90, 0, 0))
              .translate((ext / 2, -1, m.z_ranura)))
    return solido - hueco - ranura - frente - pulgar


def tapa(m: Medidas, nombre: str) -> Manifold:
    ancho = m.interior + 2 * m.ranura - 2 * m.holgura_tapa
    largo = m.exterior - m.pared + m.ranura - m.holgura_tapa
    placa = rectangulo_redondeado(ancho, largo, 1.5).extrude(m.tapa)

    grabados = []
    # Estrías para empujar la tapa con el pulgar, junto al borde delantero.
    for i in range(3):
        y = 3.0 + i * 2.2
        grabados.append(caja(ancho / 2 - 10, y, m.tapa - m.grabado, ancho / 2 + 10, y + 1.0, m.tapa + 1))

    margen = 6.0
    util = ancho - 2 * margen
    marca = texto_centrado("CRONOBEAT", 5.0, util * 0.6, ancho / 2, largo * 0.78)
    palabras = nombre.upper().split()
    if len(palabras) >= 2 and len(nombre) > 10:
        # Nombres largos en dos líneas, con el mismo tamaño de letra en ambas.
        mitad = (len(palabras) + 1) // 2
        lineas = [" ".join(palabras[:mitad]), " ".join(palabras[mitad:])]
        tam = 8.0
        ancho_mayor = max(_limites(texto_2d(l, tam))[1][0] - _limites(texto_2d(l, tam))[0][0] for l in lineas)
        tam = min(tam, tam * util / ancho_mayor)
        nombre_2d = (texto_centrado(lineas[0], tam, util, ancho / 2, largo * 0.50)
                     + texto_centrado(lineas[1], tam, util, ancho / 2, largo * 0.34))
    else:
        nombre_2d = texto_centrado(nombre.upper(), 11.0, util, ancho / 2, largo * 0.45)
    linea = CrossSection.square((util * 0.5, 0.8)).translate((ancho / 2 - util * 0.25, largo * 0.68))
    grafico = marca + nombre_2d + linea
    grabados.append(grafico.extrude(m.grabado + 1).translate((0, 0, m.tapa - m.grabado)))
    return placa - Manifold.batch_boolean(grabados, OpType.Add)


# ----------------------------------------------------------------- salida

def guardar_stl(pieza: Manifold, ruta: Path, nombre: str) -> None:
    malla = pieza.to_mesh()
    v = np.asarray(malla.vert_properties, dtype=np.float32)[:, :3]
    t = np.asarray(malla.tri_verts, dtype=np.int64)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    datos = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("attr", "<u2")])
    datos["n"], datos["a"], datos["b"], datos["c"] = n, a, b, c
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("wb") as f:
        f.write(nombre.encode("ascii", "replace")[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(datos.tobytes())


def guardar_vista(piezas: list[tuple[Manifold, str]], ruta: Path, titulo: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig = plt.figure(figsize=(9, 5), dpi=110)
    for i, (pieza, color) in enumerate(piezas):
        ax = fig.add_subplot(1, len(piezas), i + 1, projection="3d")
        # Triángulos pequeños para que matplotlib los ordene bien al pintar.
        malla = pieza.refine_to_length(2.5).to_mesh()
        v = np.asarray(malla.vert_properties)[:, :3]
        t = np.asarray(malla.tri_verts)
        tri = v[t]
        normales = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        normales /= np.maximum(np.linalg.norm(normales, axis=1, keepdims=True), 1e-12)
        luz = np.clip(normales @ np.array([0.3, -0.5, 0.8]) * 0.5 + 0.55, 0.15, 1)
        base = np.array(matplotlib.colors.to_rgb(color))
        coleccion = Poly3DCollection(tri, facecolors=base * luz[:, None], edgecolor="none")
        ax.add_collection3d(coleccion)
        mn, mx = v.min(0), v.max(0)
        centro, r = (mn + mx) / 2, (mx - mn).max() / 2
        ax.set_xlim(centro[0] - r, centro[0] + r)
        ax.set_ylim(centro[1] - r, centro[1] + r)
        ax.set_zlim(centro[2] - r, centro[2] + r)
        ax.view_init(elev=35, azim=-60)
        ax.set_axis_off()
    fig.suptitle(titulo)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    m = Medidas()
    p = argparse.ArgumentParser(description="Genera las cajas de Cronobeat en STL.")
    p.add_argument("--carta", type=float, default=m.carta, help="lado de la carta plastificada (mm)")
    p.add_argument("--holgura-carta", type=float, default=m.holgura_carta)
    p.add_argument("--grosor-carta", type=float, default=m.grosor_carta, help="grosor de una carta plastificada (mm)")
    p.add_argument("--cartas", type=int, default=m.cartas)
    p.add_argument("--holgura-tapa", type=float, default=m.holgura_tapa)
    p.add_argument("--salida", type=Path, default=Path(__file__).parent / "stl")
    p.add_argument("--vistas", action="store_true", help="guarda también vistas previas en PNG")
    args = p.parse_args()
    m = Medidas(carta=args.carta, holgura_carta=args.holgura_carta, grosor_carta=args.grosor_carta,
                cartas=args.cartas, holgura_tapa=args.holgura_tapa)

    c = cuerpo(m)
    assert c.status().name == "NoError" and c.genus() >= 0
    guardar_stl(c, args.salida / "caja-cuerpo.stl", "Cronobeat caja cuerpo")
    print(f"cuerpo: {m.exterior:.1f} × {m.exterior:.1f} × {m.alto_total:.1f} mm, "
          f"hueco {m.interior:.0f} × {m.interior:.0f} × {m.alto_mazo:.1f} mm  -> caja-cuerpo.stl")
    for clave, nombre in MAZOS.items():
        t = tapa(m, nombre)
        guardar_stl(t, args.salida / f"tapa-{clave}.stl", f"Cronobeat tapa {clave}")
        if args.vistas:
            guardar_vista([(c, "#2EE6C5"), (t, "#FF4F8B")], Path(__file__).parent / "vistas" / f"{clave}.png",
                          f"Cronobeat · {nombre}")
    print(f"tapas: {len(MAZOS)} -> tapa-<mazo>.stl en {args.salida}")


if __name__ == "__main__":
    main()
