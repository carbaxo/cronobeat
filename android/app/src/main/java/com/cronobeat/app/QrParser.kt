package com.cronobeat.app

/**
 * Interpreta el contenido de un código QR de carta.
 *
 * Formatos aceptados:
 *  - `cronobeat:dz:<id>`               (el que generan nuestras fichas PDF)
 *  - `https://www.deezer.com/track/<id>` (y variantes con idioma, p. ej. /es/track/<id>)
 *
 * Devuelve el ID de la canción en Deezer o null si el QR no es de una carta.
 */
object QrParser {
    private val propio = Regex("""^cronobeat:dz:(\d+)$""", RegexOption.IGNORE_CASE)
    private val deezerUrl = Regex("""deezer\.com/(?:[a-z]{2}/)?track/(\d+)""", RegexOption.IGNORE_CASE)

    fun deezerTrackId(raw: String?): Long? {
        val texto = raw?.trim() ?: return null
        propio.find(texto)?.let { return it.groupValues[1].toLongOrNull() }
        deezerUrl.find(texto)?.let { return it.groupValues[1].toLongOrNull() }
        return null
    }
}
