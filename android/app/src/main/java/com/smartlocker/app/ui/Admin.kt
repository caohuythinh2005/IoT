package com.smartlocker.app.ui

// Admin screens: CabinetSetupPage, StatsPage, ConnectionPage and AdminLogsPage of the web app.

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.smartlocker.app.data.*
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.ceil
import kotlin.math.log10
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlinx.coroutines.launch

/** +/- control; easier than typing small grid numbers on a phone. */
@Composable private fun Stepper(label: String, value: Int, range: IntRange, onChange: (Int) -> Unit) =
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(label, Modifier.weight(1f), fontSize = 13.sp)
        TextButton({ onChange(value - 1) }, enabled = value > range.first) { Text("−", fontSize = 20.sp) }
        Text("$value", Modifier.widthIn(min = 24.dp), fontWeight = FontWeight.Bold)
        TextButton({ onChange(value + 1) }, enabled = value < range.last) { Text("+", fontSize = 20.sp) }
    }

@Composable private fun MmField(label: String, value: Double, modifier: Modifier, onChange: (Double) -> Unit) {
    var text by remember { mutableStateOf(num(value)) }
    if ((text.toDoubleOrNull() ?: 0.0) != value) text = num(value)
    Field(text, { text = it; onChange(it.toDoubleOrNull() ?: 0.0) }, label, modifier, KeyboardType.Decimal, maxLength = 6)
}

@Composable fun CabinetSetupScreen(cabinet: Poll<Cabinet>, lockers: List<LockerSlot>) {
    var draft by remember { mutableStateOf<CabinetLayout?>(null) }
    var version by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var saved by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    val server = cabinet.data

    // Start from the saved layout, and again after a save; a background refetch of the
    // same version must not wipe edits in progress.
    LaunchedEffect(server?.let { it.updatedAt ?: "default" }) {
        if (server != null && version != (server.updatedAt ?: "default")) {
            draft = server.layout(); version = server.updatedAt ?: "default"
        }
    }

    val layout = draft
    if (layout == null || server == null) {
        Page { item { PageHeader(t("nav.cabinet")) }; item { ErrorNote(cabinet.error) } }
        return
    }
    val max = server.maxCompartments
    val problems = validate(layout, max)
    val dirty = layout != server.layout()
    fun update(next: CabinetLayout) { saved = false; error = null; draft = next }
    fun updateSlot(index: Int, change: (Compartment) -> Compartment) =
        update(layout.copy(compartments = layout.compartments.mapIndexed { i, c -> if (i == index) change(c) else c }))
    val nextId = (1..max).firstOrNull { id -> layout.compartments.none { it.slotId == id } }

    fun addAt(row: Int, col: Int) {
        val id = nextId ?: return
        val template = layout.compartments.lastOrNull() ?: CABINET_PRESETS[0].compartments[0]
        update(layout.copy(compartments = (layout.compartments +
            template.copy(slotId = id, row = row, col = col, rowSpan = 1, colSpan = 1)).sortedBy { it.slotId }))
    }
    fun addFirstFree() {
        for (r in 0 until layout.rows) for (k in 0 until layout.columns) {
            if (layout.compartments.none { r >= it.row && r < it.row + it.rowSpan && k >= it.col && k < it.col + it.colSpan }) {
                addAt(r, k); return
            }
        }
        update(layout.copy(rows = minOf(12, layout.rows + 1)))
    }
    fun presetName(variant: String) = t("setup.presetNames.$variant").let { if (it.startsWith("setup.")) variant else it }

    Page {
        item { PageHeader(t("nav.cabinet"), t("setup.subtitle")) }
        item {
            Card {
                H2(t("setup.presets"))
                Row(Modifier.height(IntrinsicSize.Max), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    CABINET_PRESETS.filter { it.compartments.size <= max }.forEach { p ->
                        Selectable(layout.variant == p.variant, { update(p.copy(name = presetName(p.variant))) },
                            Modifier.weight(1f).fillMaxHeight()) {
                            Text(presetName(p.variant), fontWeight = FontWeight.Bold, fontSize = 13.sp)
                            Hint(t("setup.presetInfo", "rows" to p.rows, "cols" to p.columns, "count" to p.compartments.size))
                        }
                    }
                }
            }
        }
        item {
            Card {
                H2(t("setup.general"))
                Field(layout.name, { update(layout.copy(name = it, variant = "custom")) }, t("setup.name"), maxLength = 80)
                Hint(t("setup.control"))
                Choices(listOf("left" to t("setup.controlLeft"), "right" to t("setup.controlRight"), "none" to t("setup.controlNone")),
                    layout.controlColumn) { update(layout.copy(controlColumn = it)) }
                Stepper(t("setup.rows"), layout.rows, 1..12) { update(layout.copy(rows = it, variant = "custom")) }
                Stepper(t("setup.columns"), layout.columns, 1..12) { update(layout.copy(columns = it, variant = "custom")) }
            }
        }
        item {
            Card {
                H2(t("setup.preview"))
                CabinetView(layout, lockers, showGrid = true, onCellClick = ::addAt)
                problems.forEach { Callout(t(it.key, *it.params.toList().toTypedArray()), Tone.Bad) }
                Hint(server.updatedAt?.let { t("setup.savedBy", "time" to formatUtcIso(it), "user" to (server.updatedBy ?: "—")) }
                    ?: t("setup.neverSaved"))
            }
        }
        item { H2(t("setup.compartments")); Hint(t("setup.unitsHint")) }
        itemsIndexed(layout.compartments) { i, c ->
            Card {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    H2("${t("setup.slotN", "id" to c.slotId)} · ${String.format(Locale.US, "%.1f", volumeLitres(c))} L", Modifier.weight(1f))
                    IconButton({ update(layout.copy(compartments = layout.compartments.filterIndexed { j, _ -> j != i })) }) {
                        Icon(Icons.close, t("common.remove"), Modifier.size(18.dp))
                    }
                }
                Choices((1..max).map { it to "$it" }, c.slotId) { id -> updateSlot(i) { it.copy(slotId = id) } }
                // Rows and columns are 0-based in the API, 1-based on screen.
                Stepper(t("setup.colRow"), c.row + 1, 1..12) { v -> updateSlot(i) { it.copy(row = v - 1) } }
                Stepper(t("setup.colCol"), c.col + 1, 1..12) { v -> updateSlot(i) { it.copy(col = v - 1) } }
                Stepper(t("setup.colRowSpan"), c.rowSpan, 1..12) { v -> updateSlot(i) { it.copy(rowSpan = v) } }
                Stepper(t("setup.colColSpan"), c.colSpan, 1..12) { v -> updateSlot(i) { it.copy(colSpan = v) } }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    MmField(t("setup.colWidth"), c.widthMm, Modifier.weight(1f)) { v -> updateSlot(i) { it.copy(widthMm = v) } }
                    MmField(t("setup.colHeight"), c.heightMm, Modifier.weight(1f)) { v -> updateSlot(i) { it.copy(heightMm = v) } }
                    MmField(t("setup.colDepth"), c.depthMm, Modifier.weight(1f)) { v -> updateSlot(i) { it.copy(depthMm = v) } }
                }
            }
        }
        item { Ghost("+ ${t("setup.add")}", Modifier.fillMaxWidth(), enabled = nextId != null, onClick = ::addFirstFree) }
        item { Hint("${t("setup.addHint")} ${t("setup.maxReached", "max" to max)}") }
        item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                ErrorNote(error)
                if (saved) Callout(t("setup.saved"), Tone.Ok)
                if (dirty) Badge(Tone.Warn, t("setup.unsaved"))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Ghost(t("setup.revert"), Modifier.weight(1f), enabled = dirty && !busy) { update(server.layout()) }
                    Primary(t(if (busy) "setup.saving" else "setup.save"), Modifier.weight(1f),
                        enabled = dirty && problems.isEmpty() && !busy) {
                        busy = true; error = null
                        scope.launch {
                            try {
                                val result = Backend.api.saveCabinet(layout)
                                cabinet.data = result
                                draft = result.layout()
                                saved = true
                            } catch (e: Exception) {
                                error = errorMessage(e)
                            }
                            busy = false
                        }
                    }
                }
            }
        }
    }
}

private data class Series(val label: String, val color: Color, val value: (DayStats) -> Int)

private fun niceMax(value: Int): Double {
    if (value <= 4) return maxOf(2.0, ceil(value / 2.0) * 2)
    val step = 10.0.pow(kotlin.math.floor(log10(value.toDouble())))
    return listOf(1.0, 2.0, 2.5, 5.0, 10.0).map { it * step }.firstOrNull { it >= value } ?: value.toDouble()
}

private fun dayLabel(iso: String) = LocalDate.parse(iso).format(DateTimeFormatter.ofPattern(if (I18n.code == "en") "MM/dd" else "dd/MM"))

/** Grouped bars per day on one shared axis; tap a day for its numbers. */
@Composable private fun ChartCard(title: String, total: String, days: List<DayStats>, series: List<Series>) = Card {
    var table by remember { mutableStateOf(false) }
    var picked by remember(days.size) { mutableStateOf<Int?>(null) }
    val max = niceMax(days.maxOfOrNull { d -> series.maxOf { it.value(d) } } ?: 0)
    H2(title)
    Hint(total)
    TextButton({ table = !table }) { Text(t(if (table) "stats.showChart" else "stats.showTable")) }
    if (table) {
        Row { Text(t("stats.date"), Modifier.weight(1f), fontWeight = FontWeight.Bold)
            series.forEach { Text(it.label, Modifier.weight(1f), fontWeight = FontWeight.Bold) } }
        days.asReversed().forEach { d ->
            Row { Text(dayLabel(d.date), Modifier.weight(1f)); series.forEach { Text("${it.value(d)}", Modifier.weight(1f)) } }
        }
    } else {
        if (series.size > 1) Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
            series.forEach { s -> Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(10.dp).background(s.color)); Hint("  " + s.label) } }
        }
        Row {
            Column(Modifier.height(140.dp).padding(end = 6.dp), verticalArrangement = Arrangement.SpaceBetween) {
                listOf(max, max / 2, 0.0).forEach { Hint(num(it)) }
            }
            Canvas(Modifier.weight(1f).height(140.dp).pointerInput(days.size) {
                detectTapGestures { picked = (it.x / size.width * days.size).toInt().coerceIn(0, days.lastIndex) }
            }) {
                listOf(0f, .5f, 1f).forEach { drawLine(Palette.border, Offset(0f, size.height * it), Offset(size.width, size.height * it)) }
                val slot = size.width / maxOf(1, days.size)
                val bar = slot * .8f / series.size
                days.forEachIndexed { i, d ->
                    if (picked == i) drawRect(Palette.primary50, Offset(slot * i, 0f), Size(slot, size.height))
                    series.forEachIndexed { j, s ->
                        val h = (s.value(d) / max * size.height).toFloat()
                        drawRoundRect(s.color, Offset(slot * i + slot * .1f + bar * j, size.height - h), Size(bar, h), CornerRadius(2f))
                    }
                }
            }
        }
        if (days.isNotEmpty()) Row(Modifier.fillMaxWidth().padding(start = 24.dp), horizontalArrangement = Arrangement.SpaceBetween) {
            Hint(dayLabel(days.first().date)); Hint(dayLabel(days[days.size / 2].date)); Hint(dayLabel(days.last().date))
        }
        picked?.let { days.getOrNull(it) }?.let { d ->
            Callout("${dayLabel(d.date)} — " + series.joinToString(" · ") { "${it.label}: ${it.value(d)}" })
        }
    }
}

@Composable fun StatsScreen() {
    var days by remember { mutableIntStateOf(30) }
    val stats = rememberPoll(days, 30_000L) { Backend.api.stats(days) }
    val data = stats.data

    fun duration(minutes: Double?) = if (minutes == null) "—" else if (minutes < 120) t("stats.minutes", "n" to minutes.roundToInt())
        else t("stats.hours", "n" to String.format(Locale.US, "%.1f", minutes / 60))

    Page {
        item { PageHeader(t("stats.title"), t("stats.subtitle")) }
        item { Choices(listOf(7 to t("stats.days7"), 30 to t("stats.days30"), 90 to t("stats.days90")), days) { days = it } }
        item { ErrorNote(stats.error) }
        if (stats.loading) item { Empty(t("common.loading")) }
        if (data == null) return@Page
        item {
            Tiles(listOf(
                TileData(t("stats.todayDeposits"), "${data.today.deposits}", Tone.Info),
                TileData(t("stats.monthDeposits"), "${data.month.deposits}", Tone.Info),
                TileData(t("stats.monthPickups"), "${data.month.pickups}", Tone.Ok),
                TileData(t("stats.uncollected"), "${data.uncollectedNow}", Tone.Warn, t("stats.uncollectedHint")),
                TileData(t("stats.connectionFailures"), "${data.month.connectionFailures}", Tone.Bad),
                TileData(t("stats.avgPickup"), duration(data.month.avgPickupMinutes), Tone.Neutral, t("stats.avgPickupHint")),
                TileData(t("stats.faults"), "${data.month.faults}", Tone.Bad),
                TileData(t("stats.cancelled"), "${data.month.cancelled}", Tone.Neutral),
            ))
        }
        item {
            ChartCard(t("stats.dailyTitle"), "${t("stats.total", "days" to data.days, "n" to data.range.deposits)} " +
                "${t("stats.deposits").lowercase()} · ${data.range.pickups} ${t("stats.pickups").lowercase()}", data.daily,
                listOf(Series(t("stats.deposits"), Palette.series1) { it.deposits }, Series(t("stats.pickups"), Palette.series2) { it.pickups }))
        }
        item {
            ChartCard(t("stats.connTitle"), t("stats.total", "days" to data.days, "n" to data.range.connectionFailures), data.daily,
                listOf(Series(t("stats.failures"), Palette.series8) { it.connectionFailures }))
        }
        item {
            Card {
                H2(t("stats.bySlot"))
                if (data.bySlot.isEmpty()) Empty(t("stats.noData"))
                val max = maxOf(1, data.bySlot.maxOfOrNull { it.deposits } ?: 1)
                data.bySlot.forEach {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text(t("slot.title", "id" to it.slotId), Modifier.width(64.dp), fontSize = 13.sp)
                        LinearProgressIndicator({ it.deposits.toFloat() / max }, Modifier.weight(1f))
                        Text("${it.deposits}", fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
        item {
            Card {
                H2(t("stats.recentConn"))
                if (data.recentConnectionEvents.isEmpty()) Empty(t("stats.noConn"))
                data.recentConnectionEvents.forEach { e ->
                    val label = t("stats.event.${e.eventType}").let { if (it.startsWith("stats.")) e.eventType else it }
                    Column {
                        Badge(if (e.eventType == "DEVICE_ONLINE") Tone.Ok else Tone.Bad, label)
                        Hint(formatUtcIso(e.timestamp) + (e.details?.let { " · $it" } ?: ""))
                    }
                }
            }
        }
        item { Hint(t("stats.historyNote")) }
    }
}

@Composable private fun LinkNode(icon: ImageVector, title: String, tone: Tone, text: String) =
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Box(Modifier.size(44.dp).background(tone.background, CircleShape), Alignment.Center) { Icon(icon, null, Modifier.size(22.dp), tone.color) }
        Text(title, Modifier.weight(1f), fontWeight = FontWeight.Bold)
        Badge(tone, text)
    }

@Composable fun ConnectionScreen() {
    val connection = rememberPoll("connection", 5000L) { Backend.api.connection() }
    val device = rememberPoll("device", 10_000L) { Backend.device() }
    val c = connection.data
    val d = device.data
    Page {
        item { PageHeader(t("nav.connection")) }
        item { ErrorNote(connection.error) }
        item {
            Card {
                H2(t("connection.status"))
                LinkNode(Icons.server, t("connection.server"),
                    if (connection.error != null) Tone.Bad else if (c != null) Tone.Ok else Tone.Neutral,
                    t(if (connection.error != null) "connection.disconnected" else "connection.connected"))
                LinkNode(Icons.wifi, t("connection.broker"),
                    if (c == null) Tone.Neutral else if (c.mqttConnected) Tone.Ok else Tone.Bad,
                    t(if (c?.mqttConnected == true) "connection.connected" else "connection.disconnected"))
                LinkNode(Icons.cabinet, t("connection.device"),
                    if (c == null) Tone.Neutral else if (c.deviceOnline) Tone.Ok else Tone.Bad,
                    t(if (c?.deviceOnline == true) "connection.online" else if (c?.lastHeartbeat != null) "connection.offline" else "connection.never"))
                HorizontalDivider()
                KeyValue(t("connection.broker"), c?.let { "${it.brokerHost}:${it.brokerPort}" } ?: "—")
                KeyValue(t("connection.tls"), c?.let { t(if (it.brokerTls) "connection.tlsOn" else "connection.tlsOff") } ?: "—")
                KeyValue(t("connection.protocol"), c?.let { t("connection.schema", "v" to it.schemaVersion) } ?: "—")
                KeyValue(t("connection.deviceId"), c?.deviceId ?: "—")
                KeyValue(t("connection.heartbeat"), formatUtcIso(c?.lastHeartbeat) +
                    (c?.heartbeatAgeS?.let { " · ${t("connection.ago", "s" to num(it))}" } ?: ""))
                KeyValue(t("connection.firmware"), d?.fwVer ?: "—")
                KeyValue(t("connection.ip"), d?.ip ?: "—")
                KeyValue(t("connection.mac"), d?.mac ?: "—")
                KeyValue(t("connection.slots"), d?.totalSlots?.toString() ?: "—")
            }
        }
        // Web Serial provisioning has no equivalent here; the text is app-specific, so it is not in the web locale files.
        item {
            Callout(if (I18n.code == "en") "USB provisioning is not available in the app. Use the web app (Chrome or Edge) or firmware/tools/provision.py."
                else "App chưa nạp cấu hình qua USB được. Hãy dùng web (Chrome hoặc Edge) hoặc firmware/tools/provision.py.")
        }
    }
}

@Composable fun LogsScreen() {
    var limit by remember { mutableIntStateOf(50) }
    val logs = rememberPoll(limit, 10_000L) { Backend.api.logs(limit) }
    Page {
        item { PageHeader(t("logs.title"), t("logs.subtitle")) }
        item { Hint(t("logs.rows")) }
        item { Choices(listOf(50, 100, 200, 500).map { it to "$it" }, limit) { limit = it } }
        item { ErrorNote(logs.error) }
        if (logs.loading) item { Empty(t("common.loading")) }
        if (logs.data?.isEmpty() == true) item { Empty(t("logs.empty")) }
        items(logs.data.orEmpty(), key = { it.id }) { l ->
            Card {
                // Unknown event types are shown as their raw code.
                Text(t("logs.kind.${l.eventType}").let { if (it.startsWith("logs.")) l.eventType else it },
                    fontWeight = FontWeight.Bold, fontSize = 13.sp)
                Hint("#${l.id} · ${formatUtcIso(l.timestamp)}" + (l.slotId?.let { " · ${t("slot.title", "id" to it)}" } ?: ""))
                l.details?.let { Text(it, fontSize = 13.sp) }
            }
        }
    }
}
