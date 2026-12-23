package com.smartlocker.app.ui

// Theme tokens and building blocks that mirror web/src/styles.css and web/src/components.

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.text.KeyboardOptions
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import com.smartlocker.app.data.Tone
import com.smartlocker.app.data.errorMessage
import com.smartlocker.app.data.t
import kotlin.coroutines.cancellation.CancellationException
import kotlinx.coroutines.delay

object Palette {
    val bg = Color(0xFFF4F6FA)
    val surface = Color.White
    val surface2 = Color(0xFFF8FAFC)
    val border = Color(0xFFE3E8EF)
    val text = Color(0xFF0F172A)
    val muted = Color(0xFF64748B)
    val primary = Color(0xFF2563EB)
    val primary50 = Color(0xFFEFF6FF)
    val side = Color(0xFF0B1220)
    val side2 = Color(0xFF121B2E)
    val sideText = Color(0xFFC7D0E0)
    val bad = Color(0xFFDC2626)
    val series1 = Color(0xFF257DE0)
    val series2 = Color(0xFFF47230)
    val series8 = Color(0xFFEC4647)
}

val Tone.color get() = when (this) {
    Tone.Ok -> Color(0xFF16A34A); Tone.Info -> Palette.primary; Tone.Warn -> Color(0xFFD97706)
    Tone.Bad -> Palette.bad; Tone.Neutral -> Palette.muted
}
val Tone.background get() = when (this) {
    Tone.Ok -> Color(0xFFE9F8EF); Tone.Info -> Color(0xFFE8F0FE); Tone.Warn -> Color(0xFFFFF4E0)
    Tone.Bad -> Color(0xFFFDECEC); Tone.Neutral -> Color(0xFFEEF2F6)
}

@Composable fun LockerTheme(content: @Composable () -> Unit) = MaterialTheme(
    colorScheme = lightColorScheme(
        primary = Palette.primary, onPrimary = Color.White, secondaryContainer = Palette.primary50,
        onSecondaryContainer = Palette.primary, background = Palette.bg, onBackground = Palette.text,
        surface = Palette.surface, onSurface = Palette.text, onSurfaceVariant = Palette.muted,
        surfaceContainer = Palette.surface, surfaceContainerHigh = Palette.surface, surfaceContainerLow = Palette.surface,
        surfaceContainerHighest = Palette.surface2, outline = Color(0xFFB7C4D6), outlineVariant = Palette.border,
        error = Palette.bad,
    ),
    content = content,
)

/** Same 24px stroke paths as web/src/components/Icon.tsx. */
object Icons {
    private fun icon(path: String) = ImageVector.Builder("icon", 24.dp, 24.dp, 24f, 24f).addPath(
        PathParser().parsePathString(path).toNodes(), stroke = SolidColor(Color.Black), strokeLineWidth = 1.8f,
        strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round,
    ).build()

    val grid = icon("M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z")
    val parcel = icon("M16.5 9.4L7.5 4.2M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7zM3.3 7L12 12l8.7-5M12 22V12")
    val list = icon("M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01")
    val cabinet = icon("M4 2h16a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1zM3 12h18M12 2v20M9 7h.01M9 17h.01M15 7h.01M15 17h.01")
    val plug = icon("M12 22v-5M9 8V2M15 8V2M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8z")
    val chart = icon("M3 3v18h18M7 16v-4M12 16V8M17 16v-7")
    val logs = icon("M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M16 13H8M16 17H8M10 9H8")
    val logout = icon("M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9")
    val check = icon("M20 6L9 17l-5-5")
    val alert = icon("M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01")
    val wifi = icon("M5 12.6a10 10 0 0 1 14 0M1.4 9a15 15 0 0 1 21.2 0M8.5 16.1a5 5 0 0 1 7 0M12 20h.01")
    val server = icon("M2 3h20v8H2zM2 13h20v8H2zM6 7h.01M6 17h.01")
    val unlock = icon("M5 11h14v11H5zM7 11V7a5 5 0 0 1 9.9-1")
    val close = icon("M18 6L6 18M6 6l12 12")
    val search = icon("M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM21 21l-4.3-4.3")
    val menu = icon("M3 6h18M3 12h18M3 18h18")
}

// --- data loading -----------------------------------------------------------

class Poll<T> {
    var data by mutableStateOf<T?>(null)
    var error by mutableStateOf<String?>(null)
    var loading by mutableStateOf(true)
    var version by mutableIntStateOf(0)
    fun refresh() { version++ }
}

/** The backend has no push channel, so the app polls like the web, and only while visible.
 *  intervalMs = null loads once. */
@Composable fun <T> rememberPoll(key: Any?, intervalMs: Long?, fetch: suspend () -> T): Poll<T> {
    val poll = remember(key) { Poll<T>() }
    val owner = LocalLifecycleOwner.current
    val current by rememberUpdatedState(fetch)
    LaunchedEffect(poll, poll.version) {
        owner.lifecycle.repeatOnLifecycle(Lifecycle.State.STARTED) {
            while (true) {
                try {
                    poll.data = current()
                    poll.error = null
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    poll.error = errorMessage(e)
                }
                poll.loading = false
                if (intervalMs == null) break
                delay(intervalMs)
            }
        }
    }
    return poll
}

/** Current time in seconds, ticking. Staleness must be re-evaluated even when polls return
 *  identical data (a silent device), because equal data does not recompose. */
@Composable fun rememberNow(): Double {
    var now by remember { mutableDoubleStateOf(System.currentTimeMillis() / 1000.0) }
    LaunchedEffect(Unit) {
        while (true) {
            now = System.currentTimeMillis() / 1000.0
            delay(3000)
        }
    }
    return now
}

// --- building blocks --------------------------------------------------------

@Composable fun Page(content: LazyListScope.() -> Unit) = LazyColumn(
    modifier = Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp),
    verticalArrangement = Arrangement.spacedBy(14.dp), content = content,
)

@Composable fun PageHeader(title: String, subtitle: String? = null) = Column {
    Text(title, fontSize = 24.sp, fontWeight = FontWeight.Bold)
    if (subtitle != null) Hint(subtitle)
}

@Composable fun Card(modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) = Surface(
    modifier.fillMaxWidth(), shape = RoundedCornerShape(14.dp), color = Palette.surface,
    border = BorderStroke(1.dp, Palette.border), shadowElevation = 1.dp,
) { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp), content = content) }

@Composable fun H2(text: String, modifier: Modifier = Modifier) = Text(text, modifier, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)

@Composable fun Hint(text: String, modifier: Modifier = Modifier, color: Color = Palette.muted) =
    Text(text, modifier, color = color, fontSize = 12.5.sp, lineHeight = 17.sp)

@Composable fun Empty(text: String) = Text(text, Modifier.fillMaxWidth().padding(vertical = 20.dp), color = Palette.muted,
    textAlign = androidx.compose.ui.text.style.TextAlign.Center)

@Composable fun Badge(tone: Tone, text: String) = Row(
    Modifier.clip(CircleShape).background(tone.background).padding(horizontal = 9.dp, vertical = 2.dp),
    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp),
) {
    Box(Modifier.size(6.dp).background(tone.color, CircleShape))
    Text(text, color = tone.color, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
}

@Composable fun Callout(text: String, tone: Tone? = null) = Row(
    Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(tone?.background ?: Palette.surface2)
        .border(1.dp, tone?.color?.copy(alpha = .3f) ?: Palette.border, RoundedCornerShape(10.dp)).padding(12.dp),
    horizontalArrangement = Arrangement.spacedBy(10.dp),
) {
    if (tone != null) Icon(if (tone == Tone.Ok) Icons.check else Icons.alert, null, Modifier.size(18.dp), tone.color)
    Text(text, fontSize = 13.sp)
}

@Composable fun ErrorNote(error: String?) { if (error != null) Callout(error, Tone.Bad) }

@Composable fun Primary(text: String, modifier: Modifier = Modifier, enabled: Boolean = true, color: Color = Palette.primary,
    onClick: () -> Unit) = Button(onClick, modifier, enabled, RoundedCornerShape(10.dp),
    ButtonDefaults.buttonColors(containerColor = color)) { Text(text) }

@Composable fun Ghost(text: String, modifier: Modifier = Modifier, enabled: Boolean = true, color: Color = Palette.text,
    onClick: () -> Unit) = OutlinedButton(onClick, modifier, enabled, RoundedCornerShape(10.dp),
    ButtonDefaults.outlinedButtonColors(contentColor = color)) { Text(text) }

@Composable fun Field(value: String, onChange: (String) -> Unit, label: String, modifier: Modifier = Modifier.fillMaxWidth(),
    keyboard: KeyboardType = KeyboardType.Text, maxLength: Int = 300, placeholder: String? = null) = OutlinedTextField(
    value, { if (it.length <= maxLength) onChange(it) }, modifier, singleLine = true, label = { Text(label) },
    placeholder = placeholder?.let { { Text(it) } }, shape = RoundedCornerShape(10.dp),
    keyboardOptions = KeyboardOptions(keyboardType = keyboard, autoCorrectEnabled = false),
    visualTransformation = if (keyboard == KeyboardType.Password) PasswordVisualTransformation() else VisualTransformation.None,
)

/** A label/value list (the web's `dl.kv`). */
@Composable fun KeyValue(key: String, value: String, keyColor: Color = Palette.muted, valueColor: Color = Palette.text) = Row {
    Text(key, Modifier.width(120.dp), color = keyColor, fontSize = 13.sp)
    Text(value, Modifier.weight(1f), color = valueColor, fontSize = 13.sp)
}

/** Summary tiles, two per row. Each entry: label, value, tone, optional note. */
data class TileData(val label: String, val value: String, val tone: Tone, val note: String? = null)

@Composable fun Tiles(tiles: List<TileData>) = Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
    tiles.chunked(2).forEach { pair ->
        Row(Modifier.height(IntrinsicSize.Max), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            pair.forEach { tile ->
                Surface(Modifier.weight(1f).fillMaxHeight(), shape = RoundedCornerShape(14.dp), border = BorderStroke(1.dp, Palette.border)) {
                    Column {
                        Box(Modifier.fillMaxWidth().height(3.dp).background(tile.tone.color))
                        Column(Modifier.padding(12.dp)) {
                            Hint(tile.label)
                            Text(tile.value, fontSize = 28.sp, fontWeight = FontWeight.Bold)
                            tile.note?.let { Hint(it) }
                        }
                    }
                }
            }
        }
    }
}

/** A row of mutually exclusive choices. */
@Composable fun <T> Choices(options: List<Pair<T, String>>, selected: T, onSelect: (T) -> Unit) =
    SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
        options.forEachIndexed { i, (value, label) ->
            SegmentedButton(value == selected, { onSelect(value) }, SegmentedButtonDefaults.itemShape(i, options.size)) {
                Text(label, fontSize = 13.sp, maxLines = 1)
            }
        }
    }

@Composable fun Selectable(selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true,
    content: @Composable ColumnScope.() -> Unit) = Column(
    modifier.clip(RoundedCornerShape(11.dp)).background(if (selected) Palette.primary50 else Palette.surface2)
        .border(if (selected) 2.dp else 1.dp, if (selected) Palette.primary else Palette.border, RoundedCornerShape(11.dp))
        .clickable(enabled = enabled, onClick = onClick).padding(12.dp),
    verticalArrangement = Arrangement.spacedBy(4.dp), content = content,
)

@Composable fun LanguageSwitch(tint: Color = Palette.primary) {
    val code = com.smartlocker.app.data.I18n.code
    TextButton({ com.smartlocker.app.data.I18n.set(if (code == "vi") "en" else "vi") }) {
        Text("${t("common.language")}: ${code.uppercase()}", color = tint)
    }
}
