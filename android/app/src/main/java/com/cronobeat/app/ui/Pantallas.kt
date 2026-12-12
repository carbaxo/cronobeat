package com.cronobeat.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.QrCodeScanner
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material.icons.filled.Replay
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.cronobeat.app.EstadoCancion
import com.cronobeat.app.EstadoJuego
import com.cronobeat.app.JuegoViewModel
import com.cronobeat.app.Jugador
import com.cronobeat.app.Pantalla

@Composable
fun App(vm: JuegoViewModel, escanear: () -> Unit) {
    val estado by vm.estado.collectAsStateWithLifecycle()

    Surface(color = Fondo, modifier = Modifier.fillMaxSize()) {
        Box(Modifier.safeDrawingPadding()) {
            when (estado.pantalla) {
                Pantalla.Inicio -> PantallaInicio(
                    alPartidaRapida = vm::partidaRapida,
                    alConMarcador = vm::irAJugadores,
                )
                Pantalla.Jugadores -> {
                    BackHandler { vm.volverAlInicio() }
                    PantallaJugadores(estado, vm)
                }
                Pantalla.Partida -> {
                    BackHandler { vm.volverAlInicio() }
                    PantallaPartida(estado, vm, escanear)
                }
            }
        }
    }

    estado.ganador?.let { nombre ->
        AlertDialog(
            onDismissRequest = vm::cerrarGanador,
            title = { Text("¡$nombre gana!") },
            text = { Text("Ha completado una línea de tiempo de ${estado.objetivo} cartas.") },
            confirmButton = { TextButton(onClick = vm::volverAlInicio) { Text("Terminar") } },
            dismissButton = { TextButton(onClick = vm::cerrarGanador) { Text("Seguir jugando") } },
        )
    }
}

// ---------------------------------------------------------------- Inicio

@Composable
private fun PantallaInicio(alPartidaRapida: () -> Unit, alConMarcador: () -> Unit) {
    var verReglas by rememberSaveable { mutableStateOf(false) }
    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Spacer(Modifier.height(32.dp))
        Disco(sonando = true, progreso = 0f, modifier = Modifier.size(180.dp))
        Spacer(Modifier.height(24.dp))
        Text(
            "Cronobeat",
            fontSize = 44.sp,
            fontWeight = FontWeight.Black,
            color = Color.White,
        )
        Text(
            "Escucha. Adivina el año. Ordena tu línea del tiempo.",
            color = TextoSuave,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(40.dp))
        BotonGrande("Partida rápida", Icons.Filled.QrCodeScanner, Rosa, alPartidaRapida)
        Spacer(Modifier.height(12.dp))
        BotonGrande("Partida con marcador", Icons.Filled.Add, Turquesa, alConMarcador, oscuro = true)
        Spacer(Modifier.height(24.dp))
        TextButton(onClick = { verReglas = !verReglas }) {
            Text(if (verReglas) "Ocultar reglas" else "¿Cómo se juega?", color = Amarillo)
        }
        AnimatedVisibility(verReglas) { Reglas() }
    }
}

@Composable
private fun Reglas() {
    Card(colors = CardDefaults.cardColors(containerColor = Superficie)) {
        Column(Modifier.padding(16.dp)) {
            val reglas = listOf(
                "Cada jugador empieza con una carta boca arriba: es el inicio de su línea del tiempo.",
                "En tu turno, roba una carta sin mirar el reverso y escanea el QR con la app.",
                "Escucha el extracto y coloca la carta en tu línea: antes, después o entre las que ya tienes.",
                "Da la vuelta a la carta. Si el año encaja en tu línea, te la quedas. Si no, se descarta.",
                "Fichas (opcional): acierta artista y título para ganar una ficha. Gasta una para saltar canción o para retar la colocación de otro jugador.",
                "Gana quien complete primero su línea del tiempo con el número de cartas acordado (10 por defecto).",
            )
            reglas.forEachIndexed { i, r ->
                Row(Modifier.padding(vertical = 4.dp)) {
                    Text("${i + 1}.", color = Rosa, fontWeight = FontWeight.Bold, modifier = Modifier.width(24.dp))
                    Text(r, color = Color.White)
                }
            }
        }
    }
}

// ---------------------------------------------------------------- Jugadores

@Composable
private fun PantallaJugadores(estado: EstadoJuego, vm: JuegoViewModel) {
    var nombre by rememberSaveable { mutableStateOf("") }
    val anadir = {
        vm.anadirJugador(nombre)
        nombre = ""
    }
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        BarraSuperior("Jugadores", alVolver = vm::volverAlInicio)
        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = nombre,
                onValueChange = { nombre = it.take(20) },
                label = { Text("Nombre") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(
                    capitalization = KeyboardCapitalization.Words,
                    imeAction = ImeAction.Done,
                ),
                keyboardActions = KeyboardActions(onDone = { anadir() }),
                modifier = Modifier.weight(1f),
            )
            Spacer(Modifier.width(8.dp))
            FilledIconButton(onClick = anadir, enabled = nombre.isNotBlank()) {
                Icon(Icons.Filled.Add, contentDescription = "Añadir jugador")
            }
        }
        Spacer(Modifier.height(12.dp))
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            itemsIndexed(estado.jugadores) { i, j ->
                Row(
                    Modifier
                        .fillMaxWidth()
                        .background(Superficie, RoundedCornerShape(12.dp))
                        .padding(horizontal = 16.dp, vertical = 4.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(j.nombre, Modifier.weight(1f), fontSize = 18.sp)
                    IconButton(onClick = { vm.quitarJugador(i) }) {
                        Icon(Icons.Filled.Delete, contentDescription = "Quitar", tint = TextoSuave)
                    }
                }
            }
        }
        Row(
            Modifier.fillMaxWidth().padding(vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("Cartas para ganar", Modifier.weight(1f), color = TextoSuave)
            IconButton(onClick = { vm.cambiarObjetivo(-1) }) { Icon(Icons.Filled.Remove, "Menos") }
            Text("${estado.objetivo}", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            IconButton(onClick = { vm.cambiarObjetivo(+1) }) { Icon(Icons.Filled.Add, "Más") }
        }
        Button(
            onClick = vm::empezarConMarcador,
            enabled = estado.jugadores.size >= 2,
            modifier = Modifier.fillMaxWidth().height(56.dp),
        ) {
            Text(if (estado.jugadores.size < 2) "Añade al menos 2 jugadores" else "Empezar partida", fontSize = 18.sp)
        }
    }
}

// ---------------------------------------------------------------- Partida

@Composable
private fun PantallaPartida(estado: EstadoJuego, vm: JuegoViewModel, escanear: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        BarraSuperior(
            titulo = estado.jugadorActual?.takeIf { estado.conMarcador }?.let { "Turno de ${it.nombre}" }
                ?: "Partida rápida",
            alVolver = vm::volverAlInicio,
        )
        Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
            when (val c = estado.cancion) {
                EstadoCancion.Esperando -> BotonEscanear(escanear)
                EstadoCancion.Cargando -> Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    CircularProgressIndicator(color = Turquesa)
                    Spacer(Modifier.height(16.dp))
                    Text("Buscando la canción…", color = TextoSuave)
                }
                is EstadoCancion.Error -> VistaError(c.mensaje, reintentar = escanear, cerrar = vm::descartarError)
                is EstadoCancion.Lista -> VistaCancion(
                    estado = c,
                    conMarcador = estado.conMarcador,
                    vm = vm,
                    siguiente = {
                        vm.terminarRonda(acerto = false)
                        escanear()
                    },
                )
            }
        }
        if (estado.conMarcador) {
            Marcador(estado, vm)
        }
    }
}

@Composable
private fun BotonEscanear(escanear: () -> Unit) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Button(
            onClick = escanear,
            shape = CircleShape,
            colors = ButtonDefaults.buttonColors(containerColor = Rosa),
            modifier = Modifier.size(200.dp),
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Icon(Icons.Filled.QrCodeScanner, contentDescription = null, modifier = Modifier.size(72.dp))
                Spacer(Modifier.height(8.dp))
                Text("Escanear carta", fontSize = 18.sp, fontWeight = FontWeight.Bold)
            }
        }
        Spacer(Modifier.height(16.dp))
        Text("No mires el reverso de la carta", color = TextoSuave)
    }
}

@Composable
private fun VistaCancion(
    estado: EstadoCancion.Lista,
    conMarcador: Boolean,
    vm: JuegoViewModel,
    siguiente: () -> Unit,
) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Disco(
            sonando = estado.sonando,
            progreso = estado.progreso,
            modifier = Modifier.fillMaxWidth(0.7f).aspectRatio(1f),
        )
        Spacer(Modifier.height(16.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = vm::repetir, modifier = Modifier.size(56.dp)) {
                Icon(Icons.Filled.Replay, "Desde el principio", Modifier.size(32.dp), tint = TextoSuave)
            }
            Spacer(Modifier.width(16.dp))
            FilledIconButton(onClick = vm::alternarPausa, modifier = Modifier.size(72.dp)) {
                Icon(
                    if (estado.sonando) Icons.Filled.Pause else Icons.Filled.PlayArrow,
                    contentDescription = if (estado.sonando) "Pausar" else "Reproducir",
                    modifier = Modifier.size(40.dp),
                )
            }
            Spacer(Modifier.width(72.dp))
        }
        Spacer(Modifier.height(16.dp))

        if (!estado.revelada) {
            OutlinedButton(onClick = vm::revelar) {
                Icon(Icons.Filled.Visibility, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Revelar canción")
            }
        } else {
            Card(
                colors = CardDefaults.cardColors(containerColor = Superficie),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(
                        estado.cancion.titulo,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                        textAlign = TextAlign.Center,
                    )
                    Text(estado.cancion.artista, color = Turquesa, fontSize = 18.sp, textAlign = TextAlign.Center)
                    Spacer(Modifier.height(4.dp))
                    Text("El año está en el reverso de la carta", color = TextoSuave, fontSize = 13.sp)
                }
            }
        }
        Spacer(Modifier.height(16.dp))

        if (conMarcador) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(
                    onClick = { vm.terminarRonda(acerto = false) },
                    colors = ButtonDefaults.buttonColors(containerColor = Superficie, contentColor = Color.White),
                    modifier = Modifier.weight(1f).height(52.dp),
                ) {
                    Icon(Icons.Filled.Close, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text("Falló")
                }
                Button(
                    onClick = { vm.terminarRonda(acerto = true) },
                    colors = ButtonDefaults.buttonColors(containerColor = Turquesa, contentColor = Fondo),
                    modifier = Modifier.weight(1f).height(52.dp),
                ) {
                    Icon(Icons.Filled.Check, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text("Acertó")
                }
            }
        } else {
            Button(onClick = siguiente, modifier = Modifier.fillMaxWidth().height(52.dp)) {
                Icon(Icons.Filled.QrCodeScanner, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Siguiente carta")
            }
        }
    }
}

@Composable
private fun VistaError(mensaje: String, reintentar: () -> Unit, cerrar: () -> Unit) {
    Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.padding(16.dp)) {
        Text("Vaya…", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = Rosa)
        Spacer(Modifier.height(8.dp))
        Text(mensaje, textAlign = TextAlign.Center)
        Spacer(Modifier.height(24.dp))
        Button(onClick = reintentar) { Text("Escanear otra vez") }
        TextButton(onClick = cerrar) { Text("Cerrar", color = TextoSuave) }
    }
}

@Composable
private fun Marcador(estado: EstadoJuego, vm: JuegoViewModel) {
    Column(
        Modifier
            .fillMaxWidth()
            .background(Superficie, RoundedCornerShape(16.dp))
            .padding(12.dp)
    ) {
        Row(Modifier.fillMaxWidth().padding(bottom = 4.dp)) {
            Text("Jugador", Modifier.weight(1f), color = TextoSuave, fontSize = 12.sp)
            Text("Cartas / ${estado.objetivo}", Modifier.width(120.dp), color = TextoSuave, fontSize = 12.sp, textAlign = TextAlign.Center)
            Text("Fichas", Modifier.width(104.dp), color = TextoSuave, fontSize = 12.sp, textAlign = TextAlign.Center)
        }
        LazyColumn(Modifier.heightIn(max = 200.dp)) {
            itemsIndexed(estado.jugadores) { i, j ->
                FilaJugador(j, esTurno = i == estado.turno, vm = vm, indice = i)
            }
        }
    }
}

@Composable
private fun FilaJugador(j: Jugador, esTurno: Boolean, vm: JuegoViewModel, indice: Int) {
    Row(
        Modifier
            .fillMaxWidth()
            .then(if (esTurno) Modifier.border(1.dp, Rosa, RoundedCornerShape(8.dp)) else Modifier)
            .padding(horizontal = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            j.nombre,
            Modifier.weight(1f),
            fontWeight = if (esTurno) FontWeight.Bold else FontWeight.Normal,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Contador(j.cartas, Modifier.width(120.dp), Turquesa,
            menos = { vm.ajustarJugador(indice, deltaCartas = -1) },
            mas = { vm.ajustarJugador(indice, deltaCartas = +1) })
        Contador(j.fichas, Modifier.width(104.dp), Amarillo,
            menos = { vm.ajustarJugador(indice, deltaFichas = -1) },
            mas = { vm.ajustarJugador(indice, deltaFichas = +1) })
    }
}

@Composable
private fun Contador(valor: Int, modifier: Modifier, color: Color, menos: () -> Unit, mas: () -> Unit) {
    Row(modifier, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.Center) {
        IconButton(onClick = menos, modifier = Modifier.size(32.dp)) {
            Icon(Icons.Filled.Remove, "Restar", Modifier.size(16.dp), tint = TextoSuave)
        }
        Text("$valor", color = color, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        IconButton(onClick = mas, modifier = Modifier.size(32.dp)) {
            Icon(Icons.Filled.Add, "Sumar", Modifier.size(16.dp), tint = TextoSuave)
        }
    }
}

// ---------------------------------------------------------------- Comunes

@Composable
private fun BarraSuperior(titulo: String, alVolver: () -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
        IconButton(onClick = alVolver) {
            Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Volver")
        }
        Text(titulo, fontSize = 20.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun BotonGrande(texto: String, icono: ImageVector, color: Color, alPulsar: () -> Unit, oscuro: Boolean = false) {
    Button(
        onClick = alPulsar,
        colors = ButtonDefaults.buttonColors(containerColor = color, contentColor = if (oscuro) Fondo else Color.White),
        shape = RoundedCornerShape(16.dp),
        modifier = Modifier.fillMaxWidth().height(60.dp),
    ) {
        Icon(icono, contentDescription = null)
        Spacer(Modifier.width(10.dp))
        Text(texto, fontSize = 18.sp, fontWeight = FontWeight.Bold)
    }
}

/** Vinilo que gira mientras suena, con un anillo de progreso alrededor. */
@Composable
fun Disco(sonando: Boolean, progreso: Float, modifier: Modifier = Modifier) {
    val giro = remember { Animatable(0f) }
    LaunchedEffect(sonando) {
        while (sonando) {
            giro.animateTo(giro.value + 360f, tween(durationMillis = 2400, easing = LinearEasing))
        }
    }
    Box(modifier, contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            val grosor = size.minDimension * 0.035f
            val radio = size.minDimension / 2 - grosor
            drawCircle(Color.White.copy(alpha = 0.08f), radius = radio, style = Stroke(grosor))
            drawArc(
                color = Turquesa,
                startAngle = -90f,
                sweepAngle = 360f * progreso.coerceIn(0f, 1f),
                useCenter = false,
                topLeft = Offset(center.x - radio, center.y - radio),
                size = Size(radio * 2, radio * 2),
                style = Stroke(grosor, cap = StrokeCap.Round),
            )
        }
        Canvas(Modifier.fillMaxSize(0.84f).rotate(giro.value)) {
            val r = size.minDimension / 2
            drawCircle(Color(0xFF0B0A12), radius = r)
            for (k in 1..6) {
                drawCircle(Color.White.copy(alpha = 0.06f), radius = r * (0.45f + k * 0.08f), style = Stroke(1.5f))
            }
            drawCircle(
                Brush.sweepGradient(listOf(Rosa, Amarillo, Turquesa, Rosa)),
                radius = r * 0.36f,
            )
            // Marca para que se note el giro.
            drawCircle(Fondo, radius = r * 0.06f, center = Offset(center.x, center.y - r * 0.24f))
            drawCircle(Fondo, radius = r * 0.05f)
        }
    }
}
