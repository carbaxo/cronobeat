package com.cronobeat.app

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

data class Cancion(
    val id: Long,
    val titulo: String,
    val artista: String,
    val urlExtracto: String,
)

class ErrorCancion(mensaje: String) : Exception(mensaje)

/**
 * Cliente mínimo de la API pública de Deezer (no necesita clave ni cuenta).
 * Las URL de los extractos caducan, por eso se piden en el momento de escanear
 * en lugar de guardarlas en el QR.
 */
object DeezerApi {

    suspend fun cancion(id: Long): Cancion = withContext(Dispatchers.IO) {
        val conexion = URL("https://api.deezer.com/track/$id").openConnection() as HttpURLConnection
        conexion.connectTimeout = 10_000
        conexion.readTimeout = 10_000
        try {
            val cuerpo = try {
                conexion.inputStream.bufferedReader().use { it.readText() }
            } catch (e: IOException) {
                throw ErrorCancion("No hay conexión con Deezer. Revisa internet e inténtalo de nuevo.")
            }
            val json = JSONObject(cuerpo)
            json.optJSONObject("error")?.let {
                throw ErrorCancion("Deezer no encuentra esta canción (ID $id).")
            }
            val extracto = json.optString("preview")
            if (extracto.isNullOrBlank()) {
                throw ErrorCancion("Esta canción no tiene extracto disponible en Deezer.")
            }
            Cancion(
                id = id,
                titulo = json.optString("title"),
                artista = json.optJSONObject("artist")?.optString("name").orEmpty(),
                urlExtracto = extracto,
            )
        } finally {
            conexion.disconnect()
        }
    }
}
