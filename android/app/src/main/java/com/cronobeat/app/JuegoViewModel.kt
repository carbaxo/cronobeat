package com.cronobeat.app

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

enum class Pantalla { Inicio, Jugadores, Partida }

data class Jugador(val nombre: String, val cartas: Int = 1, val fichas: Int = 2)

sealed interface EstadoCancion {
    data object Esperando : EstadoCancion
    data object Cargando : EstadoCancion
    data class Lista(
        val cancion: Cancion,
        val sonando: Boolean,
        val progreso: Float,
        val revelada: Boolean,
    ) : EstadoCancion
    data class Error(val mensaje: String) : EstadoCancion
}

data class EstadoJuego(
    val pantalla: Pantalla = Pantalla.Inicio,
    /** true = partida con marcador y turnos; false = solo escanear y escuchar. */
    val conMarcador: Boolean = false,
    val jugadores: List<Jugador> = emptyList(),
    val turno: Int = 0,
    val objetivo: Int = 10,
    val cancion: EstadoCancion = EstadoCancion.Esperando,
    val ganador: String? = null,
) {
    val jugadorActual: Jugador? get() = jugadores.getOrNull(turno)
}

class JuegoViewModel : ViewModel() {

    private val _estado = MutableStateFlow(EstadoJuego())
    val estado: StateFlow<EstadoJuego> = _estado.asStateFlow()

    private val reproductor = Reproductor()
    private var cargaJob: Job? = null
    private var progresoJob: Job? = null

    // ---------- Navegación ----------

    fun partidaRapida() {
        _estado.update { it.copy(pantalla = Pantalla.Partida, conMarcador = false) }
    }

    fun irAJugadores() {
        _estado.update { it.copy(pantalla = Pantalla.Jugadores) }
    }

    fun volverAlInicio() {
        pararCancion()
        _estado.update { it.copy(pantalla = Pantalla.Inicio, ganador = null) }
    }

    // ---------- Configuración de jugadores ----------

    fun anadirJugador(nombre: String) {
        val limpio = nombre.trim()
        if (limpio.isEmpty()) return
        _estado.update { it.copy(jugadores = it.jugadores + Jugador(limpio)) }
    }

    fun quitarJugador(indice: Int) {
        _estado.update { e ->
            e.copy(jugadores = e.jugadores.filterIndexed { i, _ -> i != indice })
        }
    }

    fun cambiarObjetivo(delta: Int) {
        _estado.update { it.copy(objetivo = (it.objetivo + delta).coerceIn(3, 30)) }
    }

    fun empezarConMarcador() {
        if (_estado.value.jugadores.size < 2) return
        _estado.update { e ->
            e.copy(
                pantalla = Pantalla.Partida,
                conMarcador = true,
                turno = 0,
                ganador = null,
                // Cada jugador empieza con una carta boca arriba en su línea de tiempo.
                jugadores = e.jugadores.map { Jugador(it.nombre) },
                cancion = EstadoCancion.Esperando,
            )
        }
    }

    /** Ajuste manual de cartas o fichas desde el marcador. */
    fun ajustarJugador(indice: Int, deltaCartas: Int = 0, deltaFichas: Int = 0) {
        _estado.update { e ->
            val nuevos = e.jugadores.mapIndexed { i, j ->
                if (i == indice) j.copy(
                    cartas = (j.cartas + deltaCartas).coerceAtLeast(0),
                    fichas = (j.fichas + deltaFichas).coerceIn(0, 5),
                ) else j
            }
            e.copy(jugadores = nuevos, ganador = ganadorEn(nuevos, e.objetivo) ?: e.ganador)
        }
    }

    // ---------- Canción ----------

    fun alEscanear(contenido: String?) {
        val id = QrParser.deezerTrackId(contenido)
        if (id == null) {
            _estado.update {
                it.copy(cancion = EstadoCancion.Error("Este QR no es una carta de Cronobeat."))
            }
            return
        }
        cargar(id)
    }

    private fun cargar(id: Long) {
        pararCancion()
        _estado.update { it.copy(cancion = EstadoCancion.Cargando) }
        cargaJob = viewModelScope.launch {
            try {
                val cancion = DeezerApi.cancion(id)
                _estado.update {
                    it.copy(cancion = EstadoCancion.Lista(cancion, sonando = false, progreso = 0f, revelada = false))
                }
                reproductor.reproducir(
                    url = cancion.urlExtracto,
                    alEmpezar = { refrescarReproduccion(); seguirProgreso() },
                    alTerminar = { refrescarReproduccion(progresoFinal = 1f) },
                    alFallar = { msg -> _estado.update { it.copy(cancion = EstadoCancion.Error(msg)) } },
                )
            } catch (e: ErrorCancion) {
                _estado.update { it.copy(cancion = EstadoCancion.Error(e.message ?: "Error")) }
            } catch (e: Exception) {
                _estado.update { it.copy(cancion = EstadoCancion.Error("Respuesta inesperada de Deezer.")) }
            }
        }
    }

    fun alternarPausa() {
        if (reproductor.sonando) reproductor.pausar() else reproductor.continuar()
        refrescarReproduccion()
        seguirProgreso()
    }

    fun repetir() {
        reproductor.desdeElPrincipio()
        refrescarReproduccion()
        seguirProgreso()
    }

    fun revelar() {
        _estado.update { e ->
            val c = e.cancion
            if (c is EstadoCancion.Lista) e.copy(cancion = c.copy(revelada = true)) else e
        }
    }

    fun mostrarError(mensaje: String) {
        _estado.update { it.copy(cancion = EstadoCancion.Error(mensaje)) }
    }

    fun descartarError() {
        _estado.update { it.copy(cancion = EstadoCancion.Esperando) }
    }

    /** Cierra la ronda. En partida con marcador suma la carta si acertó y pasa el turno. */
    fun terminarRonda(acerto: Boolean) {
        pararCancion()
        _estado.update { e ->
            if (!e.conMarcador || e.jugadores.isEmpty()) {
                return@update e.copy(cancion = EstadoCancion.Esperando)
            }
            val nuevos = e.jugadores.mapIndexed { i, j ->
                if (i == e.turno && acerto) j.copy(cartas = j.cartas + 1) else j
            }
            e.copy(
                jugadores = nuevos,
                turno = (e.turno + 1) % nuevos.size,
                cancion = EstadoCancion.Esperando,
                ganador = ganadorEn(nuevos, e.objetivo),
            )
        }
    }

    fun cerrarGanador() {
        _estado.update { it.copy(ganador = null) }
    }

    // ---------- Internos ----------

    private fun ganadorEn(jugadores: List<Jugador>, objetivo: Int): String? =
        jugadores.firstOrNull { it.cartas >= objetivo }?.nombre

    private fun pararCancion() {
        cargaJob?.cancel()
        progresoJob?.cancel()
        reproductor.liberar()
        _estado.update { it.copy(cancion = EstadoCancion.Esperando) }
    }

    private fun refrescarReproduccion(progresoFinal: Float? = null) {
        _estado.update { e ->
            val c = e.cancion
            if (c is EstadoCancion.Lista) {
                e.copy(
                    cancion = c.copy(
                        sonando = reproductor.sonando,
                        progreso = progresoFinal ?: reproductor.progreso,
                    )
                )
            } else e
        }
    }

    private fun seguirProgreso() {
        progresoJob?.cancel()
        progresoJob = viewModelScope.launch {
            while (isActive && reproductor.sonando) {
                refrescarReproduccion()
                delay(200)
            }
            refrescarReproduccion()
        }
    }

    override fun onCleared() {
        reproductor.liberar()
    }
}
