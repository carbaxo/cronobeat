#!/usr/bin/env python3
"""
Rellena la columna deezer_id de un CSV de canciones buscando en la API pública de Deezer.

Entrada: CSV con columnas titulo,artista,anio (deezer_id opcional).
Salida:  CSV con deezer_id rellenado y dos columnas de control (deezer_titulo,
         deezer_artista) para que revises que ha encontrado la versión correcta.

El año NO se toma de Deezer: allí suele ser la fecha del recopilatorio o la
remasterización. Escribe tú el año original de cada canción.

Uso:
    python buscar_deezer.py canciones_base.csv -o canciones.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.deezer.com/search"
CAMPOS = ["deezer_id", "titulo", "artista", "anio", "deezer_titulo", "deezer_artista"]


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return "".join(ch for ch in sin_tildes.lower() if ch.isalnum())


def pedir(params: dict) -> list[dict]:
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r).get("data", [])


def buscar(titulo: str, artista: str) -> dict | None:
    intentos = [
        {"q": f'artist:"{artista}" track:"{titulo}"'},
        {"q": f"{artista} {titulo}"},
    ]
    art_norm = normalizar(artista)
    tit_norm = normalizar(titulo)
    for params in intentos:
        resultados = [r for r in pedir(params) if r.get("preview")]
        # Preferimos el mismo artista y un título que empiece igual (evita karaokes y versiones).
        for r in resultados:
            a = normalizar(r["artist"]["name"])
            t = normalizar(r["title"])
            if (art_norm in a or a in art_norm) and t.startswith(tit_norm[:12]):
                return r
        for r in resultados:
            a = normalizar(r["artist"]["name"])
            if art_norm in a or a in art_norm:
                return r
        time.sleep(0.2)
    return None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("entrada", type=Path)
    p.add_argument("-o", "--salida", type=Path, default=Path("canciones.csv"))
    args = p.parse_args()

    with args.entrada.open(newline="", encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))

    sin_encontrar = 0
    for fila in filas:
        if (fila.get("deezer_id") or "").strip():
            continue
        r = buscar(fila["titulo"], fila["artista"])
        time.sleep(0.2)  # la API permite ~50 peticiones cada 5 s
        if r:
            fila["deezer_id"] = str(r["id"])
            fila["deezer_titulo"] = r["title"]
            fila["deezer_artista"] = r["artist"]["name"]
            print(f"OK   {fila['artista']} - {fila['titulo']}  ->  {r['artist']['name']} - {r['title']}")
        else:
            sin_encontrar += 1
            print(f"FALTA {fila['artista']} - {fila['titulo']}")

    with args.salida.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, extrasaction="ignore")
        w.writeheader()
        for fila in filas:
            w.writerow({k: fila.get(k, "") for k in CAMPOS})

    print(f"\n{len(filas) - sin_encontrar}/{len(filas)} encontradas -> {args.salida}")
    if sin_encontrar:
        print("Para las que faltan, busca la canción en deezer.com y copia el número de la URL /track/<id>.")


if __name__ == "__main__":
    main()
