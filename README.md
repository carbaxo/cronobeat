# Cronobeat

Juego musical de línea del tiempo: escaneas el QR de una carta con el móvil, suena un
extracto de 30 s de la canción y tienes que colocarla en tu línea del tiempo según su año.

```
android/   App Android (Kotlin + Jetpack Compose)
fichas/    Mazos de canciones y generadores de cartas y cartones de Bingo en PDF
cajas/     Cajas para impresión 3D (STL) y su generador
```

## La app

- Escanea el QR con el escáner de Google Play services (no pide permiso de cámara).
- Pide a la API pública de Deezer el extracto de 30 s y lo reproduce sin mostrar el título.
- **Partida rápida**: escanear y escuchar. **Partida con marcador**: turnos, cartas y fichas por jugador.
- Necesita internet y Google Play services.

### Instalar

Descarga `Cronobeat.apk` desde [Releases](https://github.com/carbaxo/cronobeat/releases/latest)
en el móvil y ábrelo (hay que permitir "instalar apps de origen desconocido"),
o con el móvil conectado por USB y la depuración USB activada:

```bash
adb install -r Cronobeat.apk
```

### Compilar

Las herramientas están en `~/.local/android-toolchain` (JDK 17, SDK de Android y Gradle):

```bash
cd android
export JAVA_HOME=~/.local/android-toolchain/jdk ANDROID_HOME=~/.local/android-toolchain/sdk
bash gradlew assembleRelease   # -> app/build/outputs/apk/release/app-release.apk
```

El APK de release va firmado con la clave de depuración: vale para instalarlo en tus
móviles, no para publicarlo en Google Play.

## Las cartas

Cada carta lleva en el anverso un QR con `cronobeat:dz:<id de Deezer>` y en el reverso
el artista, el año y el título, con un color de fondo por década.

### Mazos

Cada mazo tiene 60 canciones y está en `fichas/mazos/<mazo>/`. No hay canciones repetidas
entre mazos, así que se pueden mezclar.

| Mazo | Carpeta | Contenido |
|---|---|---|
| Variado | `variado` | Grandes éxitos internacionales de 1957 a 2022 |
| Español | `espanol` | Artistas de España, de Marisol a Quevedo |
| Rock | `rock` | De Bill Haley a Måneskin |
| Pop | `pop` | De los Beatles a Sabrina Carpenter |
| Placeres culpables | `placeres` | Horteradas y eurodance que todos se saben |
| Fiesta de verano | `verano` | Canciones del verano y para bailar |
| Latino | `latino` | Latinoamérica y Caribe: salsa, bachata, reguetón… |

El nombre del mazo va impreso bajo el QR para separarlos después de jugar.

### Generar los PDF

```bash
cd fichas
python3 -m venv .venv && .venv/bin/pip install reportlab   # solo la primera vez

.venv/bin/python generar_fichas.py mazos/rock/canciones.csv --mazo Rock -o salida/cronobeat-rock.pdf
```

### Crear o ampliar un mazo

```bash
# 1. Escribe las canciones en mazos/<mazo>/canciones_base.csv (titulo,artista,anio)
# 2. Busca el ID de Deezer de cada una
.venv/bin/python buscar_deezer.py mazos/<mazo>/canciones_base.csv -o mazos/<mazo>/canciones.csv
# 3. Revisa en canciones.csv las columnas deezer_titulo/deezer_artista
#    (que no haya cogido versiones en directo, karaokes, regrabaciones o artista "Unknown")
# 4. Genera el PDF con generar_fichas.py
```

Opciones de `generar_fichas.py`: `--mazo` (nombre impreso bajo el QR), `--tam 65` (lado
de la carta en mm, 60 por defecto), `--pagina letter`, `--bordes` (contorno de cada carta
en el anverso).

**Imprimir:** a doble cara, volteando por el borde largo, al 100 % (sin "ajustar a página").
Las páginas alternan anversos y reversos; los reversos ya van en espejo.

**El año lo pones tú:** Deezer suele dar la fecha del recopilatorio o la remasterización,
así que `buscar_deezer.py` no rellena el año.

## Bingo de categorías

Cada jugador tiene un cartón 4×4 con condiciones ("Años 80", "Título en español",
"Grupo o banda", "Comodín"...). Quien hace de DJ escanea cartas con la app; mientras
suena, cada jugador marca una casilla que crea que la canción cumple, y al girar la
carta se comprueba. Gana quien complete el cartón. Las reglas completas van en la
primera página del PDF.

```bash
cd fichas
.venv/bin/python generar_bingo.py -o salida/cronobeat-bingo.pdf          # 12 cartones
.venv/bin/python generar_bingo.py --cartones 20 --semilla 7              # otros cartones
```

Plastificados, se pueden marcar con rotulador borrable. Las casillas de época están
elegidas para que, con los 7 mazos, cada una la cumpla entre el 10 % y el 50 % de las
canciones.

## Cajas para impresión 3D

Una caja por mazo con tapa deslizante y el nombre del mazo grabado. El cuerpo es igual
para todos los mazos: imprime `caja-cuerpo.stl` tantas veces como mazos y una
`tapa-<mazo>.stl` para cada uno. Están en `cajas/stl/`.

- Exterior 72 × 72 × 35 mm. Hueco 68 × 68 × 30 mm: 60 cartas plastificadas de 66 × 66 mm
  (cartas de 60 mm con fundas de 125 micras y 3 mm de borde) con 1 mm de holgura por lado.
- Cuerpo boca arriba y tapa plana con el texto hacia arriba; sin soportes.
- Si la tapa entra muy dura o muy floja, regenera con otra `--holgura-tapa`.

```bash
cd cajas
python3 -m venv .venv && .venv/bin/pip install manifold3d numpy matplotlib   # solo la primera vez
.venv/bin/python generar_cajas.py                       # cuerpo + 7 tapas en stl/
.venv/bin/python generar_cajas.py --holgura-tapa 0.35   # tapa más suelta
.venv/bin/python generar_cajas.py --grosor-carta 0.55   # fundas más gruesas
.venv/bin/python generar_cajas.py --vistas              # vistas previas en vistas/
```

## Reglas

1. Cada jugador empieza con una carta boca arriba: es el inicio de su línea del tiempo.
2. En tu turno, roba una carta sin mirar el reverso y escanea el QR.
3. Escucha y coloca la carta en tu línea: antes, después o entre las que ya tienes.
4. Da la vuelta a la carta. Si el año encaja, te la quedas; si no, se descarta.
5. Fichas (opcional): acierta artista y título para ganar una. Gasta una para saltar
   canción o para retar la colocación de otro jugador.
6. Gana quien complete primero su línea con las cartas acordadas (10 por defecto).
