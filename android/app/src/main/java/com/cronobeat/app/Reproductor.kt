package com.cronobeat.app

import android.media.AudioAttributes
import android.media.MediaPlayer

/** Envoltorio sencillo de MediaPlayer para reproducir un extracto por URL. */
class Reproductor {
    private var player: MediaPlayer? = null
    private var preparado = false

    fun reproducir(
        url: String,
        alEmpezar: () -> Unit,
        alTerminar: () -> Unit,
        alFallar: (String) -> Unit,
    ) {
        liberar()
        val mp = MediaPlayer()
        player = mp
        try {
            mp.setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build()
            )
            mp.setDataSource(url)
            mp.setOnPreparedListener {
                if (player !== it) return@setOnPreparedListener
                preparado = true
                it.start()
                alEmpezar()
            }
            mp.setOnCompletionListener { if (player === it) alTerminar() }
            mp.setOnErrorListener { p, _, _ ->
                if (player === p) alFallar("No se pudo reproducir el extracto.")
                true
            }
            mp.prepareAsync()
        } catch (e: Exception) {
            alFallar("No se pudo reproducir el extracto.")
        }
    }

    val sonando: Boolean get() = preparado && player?.isPlaying == true

    /** Progreso de 0 a 1. */
    val progreso: Float
        get() {
            val mp = player ?: return 0f
            if (!preparado) return 0f
            val total = mp.duration
            return if (total > 0) mp.currentPosition.toFloat() / total else 0f
        }

    fun pausar() {
        if (preparado) player?.takeIf { it.isPlaying }?.pause()
    }

    fun continuar() {
        if (preparado) player?.start()
    }

    fun desdeElPrincipio() {
        if (preparado) player?.apply { seekTo(0); start() }
    }

    fun liberar() {
        player?.release()
        player = null
        preparado = false
    }
}
