package com.shikaraw.nekoclick.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val NekoBlue = Color(0xFF1565C0)
val NekoBlueDark = Color(0xFF0D47A1)

private val LightColors = lightColorScheme(
    primary = NekoBlue,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFD6E3FF),
    onPrimaryContainer = Color(0xFF001B3F),
    secondary = Color(0xFF4A6572),
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFD3E5F0),
    onSecondaryContainer = Color(0xFF071E28),
    tertiary = Color(0xFF00696E),
    onTertiary = Color.White,
    background = Color(0xFFF7F9FC),
    onBackground = Color(0xFF171C22),
    surface = Color(0xFFFBFCFE),
    onSurface = Color(0xFF171C22),
    surfaceVariant = Color(0xFFE0E5EC),
    onSurfaceVariant = Color(0xFF41474D),
    outline = Color(0xFF71787E),
    error = Color(0xFFB3261E),
    onError = Color.White,
    errorContainer = Color(0xFFF9DEDC),
    onErrorContainer = Color(0xFF410E0B)
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFF90CAF9),
    onPrimary = Color(0xFF003258),
    primaryContainer = Color(0xFF0D47A1),
    onPrimaryContainer = Color(0xFFD6E3FF),
    secondary = Color(0xFFB1CBD8),
    onSecondary = Color(0xFF1C343E),
    secondaryContainer = Color(0xFF334B56),
    onSecondaryContainer = Color(0xFFCDE7F4),
    tertiary = Color(0xFF4DD0D6),
    onTertiary = Color(0xFF003739),
    background = Color(0xFF101418),
    onBackground = Color(0xFFE1E3E8),
    surface = Color(0xFF171C22),
    onSurface = Color(0xFFE1E3E8),
    surfaceVariant = Color(0xFF41474D),
    onSurfaceVariant = Color(0xFFC1C7CE),
    outline = Color(0xFF8B9197),
    error = Color(0xFFF2B8B5),
    onError = Color(0xFF601410),
    errorContainer = Color(0xFF8C1D18),
    onErrorContainer = Color(0xFFF9DEDC)
)

@Composable
fun NekoClickTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        content = content
    )
}
