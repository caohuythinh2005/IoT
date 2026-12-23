package com.smartlocker.app.ui

// The cabinet drawing, its panel and compartment details (CabinetView, AppShell's panel, SlotDetail).

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.smartlocker.app.data.*
import java.util.Locale
import kotlinx.coroutines.launch

/** How the deposit screen wants a compartment drawn: best, fit, busy, nofit. */
typealias Marks = Map<Int, String>

@Composable fun CabinetView(layout: CabinetLayout, lockers: List<LockerSlot>, selected: Int? = null, marks: Marks? = null,
    showGrid: Boolean = false, onCellClick: (row: Int, col: Int) -> Unit = { _, _ -> }, onSelect: (Int) -> Unit = {}) {
    val byId = lockers.associateBy { it.slotId }
    // Keep rows at least 40dp tall so tall cabinets stay readable and tappable.
    val height = maxOf(280, layout.rows * 46).dp
    Column {
        Row(Modifier.fillMaxWidth().height(height).clip(RoundedCornerShape(12.dp))
            .background(Brush.verticalGradient(listOf(Color(0xFFE2E8F0), Color(0xFFCBD5E1))))
            .border(2.dp, Color(0xFF94A3B8), RoundedCornerShape(12.dp)).padding(8.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            if (layout.controlColumn == "left") ControlColumn()
            BoxWithConstraints(Modifier.weight(1f).fillMaxHeight()) {
                val gap = 6.dp
                val rows = layout.rows.coerceAtLeast(1)
                val columns = layout.columns.coerceAtLeast(1)
                val cellW = (maxWidth - gap * (columns - 1)) / columns
                val cellH = (maxHeight - gap * (rows - 1)) / rows
                fun cell(row: Int, col: Int, rowSpan: Int = 1, colSpan: Int = 1) = Modifier
                    .offset((cellW + gap) * col, (cellH + gap) * row)
                    .size(cellW * colSpan + gap * (colSpan - 1), cellH * rowSpan + gap * (rowSpan - 1))

                if (showGrid) for (r in 0 until rows) for (k in 0 until columns) {
                    val used = layout.compartments.any { r >= it.row && r < it.row + it.rowSpan && k >= it.col && k < it.col + it.colSpan }
                    if (!used) Box(cell(r, k).clip(RoundedCornerShape(6.dp)).background(Color.White.copy(alpha = .4f))
                        .border(1.dp, Color(0xFF94A3B8), RoundedCornerShape(6.dp)).clickable { onCellClick(r, k) },
                        contentAlignment = Alignment.Center) { Text("+", fontSize = 22.sp, color = Palette.muted) }
                }
                layout.compartments.forEach { c ->
                    // Out-of-grid drafts are reported by validation; don't draw them over the frame.
                    if (c.row < 0 || c.col < 0 || c.row + c.rowSpan > rows || c.col + c.colSpan > columns) return@forEach
                    Door(c, byId[c.slotId], selected == c.slotId, marks?.get(c.slotId),
                        cell(c.row, c.col, c.rowSpan.coerceAtLeast(1), c.colSpan.coerceAtLeast(1))) { onSelect(c.slotId) }
                }
            }
            if (layout.controlColumn == "right") ControlColumn()
        }
        Row(Modifier.fillMaxWidth().padding(horizontal = 48.dp), horizontalArrangement = Arrangement.SpaceBetween) {
            repeat(2) { Box(Modifier.size(40.dp, 8.dp).background(Color(0xFF475569), RoundedCornerShape(bottomStart = 4.dp, bottomEnd = 4.dp))) }
        }
    }
}

@Composable private fun Door(c: Compartment, slot: LockerSlot?, selected: Boolean, mark: String?, modifier: Modifier, onClick: () -> Unit) {
    val status = slot?.status ?: "UNKNOWN"
    val tone = lockerTone(status)
    val open = slot?.door == "OPEN"
    val statusColor = when (mark) { "best" -> Palette.primary; "fit" -> Tone.Ok.color; "busy" -> Tone.Warn.color; else -> tone.color }
    Box(modifier.alpha(if (mark == "nofit") .4f else if (mark == "busy") .7f else 1f).clip(RoundedCornerShape(6.dp))
        .background(if (open) Color(0xFF334155) else tone.background)
        .border(if (selected || mark == "best") 3.dp else 1.5.dp,
            if (selected || mark == "best") Palette.primary else Color(0xFF94A3B8), RoundedCornerShape(6.dp))
        .clickable(onClick = onClick)) {
        Column(Modifier.align(Alignment.Center).padding(horizontal = 10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text("${c.slotId}", fontSize = 20.sp, fontWeight = FontWeight.ExtraBold, color = if (open) Color(0xFFE2E8F0) else Color(0xFF334155))
            Text(if (mark != null) t("cabinet.mark.$mark") else t("lockerStatus.$status"), fontSize = 10.sp, lineHeight = 12.sp,
                fontWeight = FontWeight.SemiBold, color = statusColor, textAlign = TextAlign.Center, maxLines = 2)
        }
        Box(Modifier.align(Alignment.CenterEnd).padding(end = 5.dp).size(3.dp, 22.dp).alpha(if (open) .3f else 1f).background(Palette.muted))
        if (slot?.hasPackage == true) Box(Modifier.align(Alignment.BottomStart).padding(7.dp).size(14.dp, 11.dp)
            .background(Color(0xFFB45309), RoundedCornerShape(2.dp)))
        Box(Modifier.align(Alignment.BottomCenter).fillMaxWidth().height(3.dp).background(tone.color.copy(alpha = .7f)))
    }
}

@Composable private fun ControlColumn() = Column(
    Modifier.width(64.dp).fillMaxHeight().background(Color(0xFF3F4C61), RoundedCornerShape(6.dp)).padding(6.dp),
    horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(10.dp),
) {
    Text("SMART\nLOCKER", Modifier.fillMaxWidth().background(Color(0xFF9AE6B4), RoundedCornerShape(3.dp)).padding(3.dp),
        color = Color(0xFF14532D), fontSize = 9.sp, lineHeight = 11.sp, fontWeight = FontWeight.Bold,
        fontFamily = FontFamily.Monospace, textAlign = TextAlign.Center)
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        repeat(4) { Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) {
            repeat(4) { Box(Modifier.size(9.dp).background(Color(0xFFE2E8F0), RoundedCornerShape(2.dp))) }
        } }
    }
    Box(Modifier.size(9.dp).background(Color(0xFF22C55E), CircleShape))
}

/** The dark "connected cabinet" panel from the web sidebar. */
@Composable fun CabinetPanel(cabinet: Cabinet?, lockers: List<LockerSlot>, selected: Int?, marks: Marks? = null,
    onSelect: (Int) -> Unit) {
    val now = rememberNow()
    val live = lockers.any { !isStale(it, now) }
    Surface(Modifier.fillMaxWidth(), shape = RoundedCornerShape(14.dp), color = Palette.side2) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(t("panel.connectedCabinet").uppercase(), color = Color(0xFF7D8AA3), fontSize = 11.sp)
                    Text(cabinet?.name ?: t("common.loading"), color = Color.White, fontWeight = FontWeight.Bold)
                }
                Box(Modifier.size(8.dp).background(if (live) Color(0xFF22C55E) else Color(0xFFEF4444), CircleShape))
                Text("  " + t(if (live) "panel.online" else "panel.offline"), color = Palette.sideText, fontSize = 12.sp)
            }
            if (cabinet != null) CabinetView(cabinet.layout(), lockers, selected, marks, onSelect = onSelect)
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                listOf(Tone.Ok to "legendEmpty", Tone.Info to "legendOccupied", Tone.Warn to "legendBusy", Tone.Bad to "legendFault")
                    .forEach { (tone, key) ->
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                            Box(Modifier.size(10.dp).background(tone.color, RoundedCornerShape(3.dp)))
                            Text(t("panel.$key"), color = Palette.sideText, fontSize = 11.sp)
                        }
                    }
            }
        }
    }
}

/** Telemetry of one compartment and, for admins, the force-open action. */
@Composable fun SlotDetail(slotId: Int, slot: LockerSlot?, compartment: Compartment?, isAdmin: Boolean, onSent: () -> Unit) {
    var asking by remember(slotId) { mutableStateOf(false) }
    var reason by remember(slotId) { mutableStateOf("") }
    var busy by remember(slotId) { mutableStateOf(false) }
    var error by remember(slotId) { mutableStateOf<String?>(null) }
    var sent by remember(slotId) { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    val status = slot?.status ?: "UNKNOWN"
    val stale = isStale(slot, rememberNow())

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            H2(t("slot.title", "id" to slotId))
            Badge(lockerTone(status), t("lockerStatus.$status"))
        }
        KeyValue(t("slot.door"), slot?.let { t(if (it.door == "OPEN") "slot.doorOpen" else "slot.doorClosed") } ?: "—")
        KeyValue(t("slot.lock"), slot?.let { t(if (it.lock == "UNLOCKED") "slot.unlocked" else "slot.locked") } ?: "—")
        KeyValue(t("slot.parcel"), slot?.let { t(if (it.hasPackage) "common.yes" else "common.no") } ?: "—")
        compartment?.let { KeyValue(t("slot.inner"), "${formatMm(it)} · ${String.format(Locale.US, "%.1f", volumeLitres(it))} L") }
        KeyValue(t("slot.updated"), formatEpoch(slot?.lastUpdate) + if (slot != null && stale) " · ${t("common.stale")}" else "")
        if (status == "DEPOSITING" && slot?.door == "CLOSED" && !slot.hasPackage) Hint(t("slot.waitingParcel"))
        if (isAdmin) {
            if (asking) {
                Field(reason, { reason = it }, t("slot.reason"))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Primary(t("slot.send"), enabled = !busy, color = Palette.bad) {
                        busy = true; error = null
                        scope.launch {
                            try {
                                val res = Backend.api.forceOpen(slotId, ForceOpenRequest(reason.trim().ifEmpty { "Admin service opening" }))
                                sent = res.commandId.take(8); asking = false; reason = ""
                                onSent()
                            } catch (e: Exception) {
                                error = errorMessage(e)
                            }
                            busy = false
                        }
                    }
                    Ghost(t("common.cancel")) { asking = false }
                }
            } else {
                Ghost(t("slot.forceOpen"), color = Palette.bad) { asking = true; sent = null; error = null }
            }
        }
        ErrorNote(error)
        sent?.let { Hint(t("slot.sent", "id" to it)) }
    }
}
