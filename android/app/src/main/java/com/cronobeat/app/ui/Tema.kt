package com.cronobeat.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val Fondo = Color(0xFF14121F)
val Superficie = Color(0xFF221F33)
val Rosa = Color(0xFFFF4F8B)
val Turquesa = Color(0xFF2EE6C5)
val Amarillo = Color(0xFFFFC94D)
val TextoSuave = Color(0xFFB9B4D0)

private val esquema = darkColorScheme(
    primary = Rosa,
    onPrimary = Color.White,
    secondary = Turquesa,
    onSecondary = Fondo,
    tertiary = Amarillo,
    onTertiary = Fondo,
    background = Fondo,
    onBackground = Color.White,
    surface = Superficie,
    onSurface = Color.White,
    surfaceVariant = Superficie,
    onSurfaceVariant = TextoSuave,
    error = Color(0xFFFF6B6B),
)

@Composable
fun CronobeatTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = esquema, content = content)
}
