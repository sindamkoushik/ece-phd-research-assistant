package com.ecephd.researchassistant.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val DeepNavy = Color(0xFF0B1D3A)
val RoyalBlue = Color(0xFF1D4ED8)
val AcademicCyan = Color(0xFF06B6D4)
val SoftSurfaceLight = Color(0xFFF4F7FB)
val SlateBorder = Color(0xFFD8E1EE)
val DarkSurface = Color(0xFF0F172A)
val DarkCard = Color(0xFF1E293B)

private val LightColorScheme = lightColorScheme(
    primary = RoyalBlue,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFDBEAFE),
    onPrimaryContainer = DeepNavy,
    secondary = AcademicCyan,
    onSecondary = DeepNavy,
    background = SoftSurfaceLight,
    onBackground = DeepNavy,
    surface = Color.White,
    onSurface = DeepNavy,
    surfaceVariant = Color(0xFFEFF4FA),
    onSurfaceVariant = Color(0xFF334155),
    outline = SlateBorder
)

private val DarkColorScheme = darkColorScheme(
    primary = Color(0xFF60A5FA),
    onPrimary = DeepNavy,
    primaryContainer = Color(0xFF1E3A8A),
    onPrimaryContainer = Color.White,
    secondary = AcademicCyan,
    onSecondary = DeepNavy,
    background = DarkSurface,
    onBackground = Color(0xFFF8FAFC),
    surface = DarkCard,
    onSurface = Color(0xFFF8FAFC),
    surfaceVariant = Color(0xFF273549),
    onSurfaceVariant = Color(0xFFCBD5E1),
    outline = Color(0xFF334155)
)

@Composable
fun EcePhdTheme(
    darkTheme: Boolean,
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColorScheme else LightColorScheme,
        content = content
    )
}
