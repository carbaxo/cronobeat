# Cronobeat

Juego musical de línea del tiempo: escaneas el QR de una carta con el móvil, suena un
extracto de 30 s de la canción y tienes que colocarla en tu línea del tiempo según su año.

```
android/   App Android (Kotlin + Jetpack Compose)
fichas/    Generador de cartas en PDF y lista de canciones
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

```bash
cd fichas
python3 -m venv .venv && .venv/bin/pip install reportlab   # solo la primera vez

# 1. Escribe tus canciones en canciones_base.csv (titulo,artista,anio)
# 2. Busca el ID de Deezer de cada una
.venv/bin/python buscar_deezer.py canciones_base.csv -o canciones.csv
# 3. Revisa en canciones.csv las columnas deezer_titulo/deezer_artista
#    (que no haya cogido versiones en directo, karaokes o regrabaciones)
# 4. Genera el PDF
.venv/bin/python generar_fichas.py canciones.csv -o salida/cartas.pdf
```

Opciones de `generar_fichas.py`: `--tam 65` (lado de la carta en mm, 60 por defecto),
`--pagina letter`, `--bordes` (contorno de cada carta en el anverso).

**Imprimir:** a doble cara, volteando por el borde largo, al 100 % (sin "ajustar a página").
Las páginas alternan anversos y reversos; los reversos ya van en espejo.

**El año lo pones tú:** Deezer suele dar la fecha del recopilatorio o la remasterización,
así que `buscar_deezer.py` no rellena el año.

## Reglas

1. Cada jugador empieza con una carta boca arriba: es el inicio de su línea del tiempo.
2. En tu turno, roba una carta sin mirar el reverso y escanea el QR.
3. Escucha y coloca la carta en tu línea: antes, después o entre las que ya tienes.
4. Da la vuelta a la carta. Si el año encaja, te la quedas; si no, se descarta.
5. Fichas (opcional): acierta artista y título para ganar una. Gasta una para saltar
   canción o para retar la colocación de otro jugador.
6. Gana quien complete primero su línea con las cartas acordadas (10 por defecto).
