package com.smartlocker.app.ui

// Screens every shipper has: LoginPage, OverviewPage, DepositPage and ShipmentsPage of the web app.

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.smartlocker.app.data.*
import kotlin.math.roundToInt
import kotlinx.coroutines.launch

@Composable fun LoginScreen(onLogin: (Me) -> Unit) {
    var username by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    Column(Modifier.fillMaxSize().background(Palette.bg).verticalScroll(rememberScrollState()).imePadding()) {
        Column(Modifier.fillMaxWidth().background(Palette.side).statusBarsPadding().padding(24.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Icon(Icons.cabinet, null, Modifier.size(44.dp), Color(0xFF60A5FA))
            Text(t("app.name"), color = Color.White, fontSize = 28.sp, fontWeight = FontWeight.Bold)
            Text(t("login.hero"), color = Palette.sideText, fontSize = 14.sp)
            listOf<Pair<ImageVector, String>>(Icons.parcel to "login.f1", Icons.cabinet to "login.f2").forEach { (icon, key) ->
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Icon(icon, null, Modifier.size(18.dp), Palette.sideText)
                    Text(t(key), color = Palette.sideText, fontSize = 13.sp)
                }
            }
        }
        Column(Modifier.padding(24.dp).navigationBarsPadding(), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(t("login.title"), Modifier.weight(1f), fontSize = 22.sp, fontWeight = FontWeight.Bold)
                LanguageSwitch()
            }
            Hint(t("login.hint"))
            Field(username, { username = it }, t("login.username"))
            Field(password, { password = it }, t("login.password"), keyboard = KeyboardType.Password)
            ErrorNote(error)
            Primary(t(if (busy) "login.submitting" else "login.submit"), Modifier.fillMaxWidth(),
                enabled = !busy && username.isNotBlank() && password.isNotEmpty()) {
                busy = true; error = null
                scope.launch {
                    try {
                        Backend.token = Backend.api.login(LoginRequest(username.trim(), password)).accessToken
                        onLogin(Backend.api.me())
                    } catch (e: Exception) {
                        error = errorMessage(e)
                    }
                    busy = false
                }
            }
        }
    }
}

@Composable fun OverviewScreen(lockers: Poll<List<LockerSlot>>, shipments: Poll<List<Shipment>>, cabinet: Poll<Cabinet>,
    onSelect: (Int) -> Unit, onDeposit: () -> Unit, onSeeAll: () -> Unit) {
    val slots = lockers.data.orEmpty()
    val active = shipments.data.orEmpty()
    val now = rememberNow()
    val lastUpdate = slots.maxOfOrNull { it.lastUpdate } ?: 0.0
    Page {
        item { PageHeader(t("nav.overview"), t("overview.subtitle", "time" to formatEpoch(lastUpdate))) }
        item { ErrorNote(lockers.error ?: cabinet.error) }
        item {
            Tiles(listOf(
                TileData(t("overview.empty"), "${slots.count { it.status == "EMPTY" }}", Tone.Ok),
                TileData(t("overview.occupied"), "${slots.count { it.status == "OCCUPIED" }}", Tone.Info),
                TileData(t("overview.active"), "${active.size}", Tone.Neutral),
                // A fault shipment needs an admin even when the device reports the compartment as empty.
                TileData(t("overview.attention"), "${slots.count { it.status == "FAULT" || it.status == "EXPIRED" } +
                    active.count { it.state == "fault" }}", Tone.Bad),
            ))
        }
        item { Primary(t("nav.deposit"), Modifier.fillMaxWidth(), onClick = onDeposit) }
        item {
            val c = cabinet.data
            if (c != null) CabinetPanel(c, slots, null, onSelect = onSelect)
        }
        item {
            Card {
                H2(t("overview.compartments"))
                cabinet.data?.compartments?.forEach { c ->
                    val slot = slots.find { it.slotId == c.slotId }
                    val status = slot?.status ?: "UNKNOWN"
                    Selectable(false, { onSelect(c.slotId) }, Modifier.fillMaxWidth()) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(t("slot.title", "id" to c.slotId), Modifier.weight(1f), fontWeight = FontWeight.Bold)
                            Badge(lockerTone(status), t("lockerStatus.$status"))
                        }
                        Hint(formatMm(c))
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            Hint(t(if (slot?.door == "OPEN") "overview.doorOpen" else "overview.doorClosed"))
                            Hint(t(if (slot?.hasPackage == true) "overview.parcel" else "overview.noParcel"))
                            if (slot != null && isStale(slot, now)) Badge(Tone.Warn, t("common.staleData"))
                        }
                        active.find { it.slotId == c.slotId }?.let { Hint(t("overview.order", "state" to t("shipmentState.${it.state}"))) }
                    }
                }
            }
        }
        item {
            Card {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    H2(t("overview.recent"), Modifier.weight(1f))
                    TextButton(onSeeAll) { Text(t("overview.seeAll")) }
                }
                ErrorNote(shipments.error)
                if (active.isEmpty()) Empty(t("overview.noShipments"))
                active.take(5).forEach { ShipmentRow(it, detailed = false) { onSelect(it.slotId) } }
            }
        }
    }
}

@Composable private fun ShipmentRow(s: Shipment, detailed: Boolean, onClick: () -> Unit) =
    Selectable(false, onClick, Modifier.fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(t("slot.title", "id" to s.slotId), Modifier.weight(1f), fontWeight = FontWeight.Bold)
            Badge(shipmentTone(s.state), t("shipmentState.${s.state}"))
        }
        if (detailed) t("shipmentHint.${s.state}").takeIf { it.isNotEmpty() }?.let { Hint(it) }
        Text(s.receiverEmail ?: s.receiverPhone ?: "—", fontSize = 13.sp)
        if (detailed && s.receiverEmail != null) s.receiverPhone?.let { Hint(it) }
        Hint("${t("table.expires")}: ${formatEpoch(s.expiresAt)}")
        if (detailed) Text("${t("table.id")}: ${s.shipmentId.take(8)}", color = Palette.muted, fontSize = 12.sp, fontFamily = FontFamily.Monospace)
    }

@Composable fun ShipmentsScreen(shipments: Poll<List<Shipment>>, onSelect: (Int) -> Unit) {
    var query by remember { mutableStateOf("") }
    val q = query.trim().lowercase()
    val rows = shipments.data.orEmpty().filter { s ->
        q.isEmpty() || listOfNotNull(s.receiverEmail, s.receiverPhone, "${s.slotId}", s.shipmentId).any { q in it.lowercase() }
    }
    Page {
        item { PageHeader(t("nav.shipments"), t("shipments.subtitle")) }
        item { ErrorNote(shipments.error) }
        item { Field(query, { query = it }, t("shipments.search")) }
        item { Hint(t("shipments.count", "count" to rows.size)) }
        if (shipments.loading) item { Empty(t("common.loading")) }
        else if (rows.isEmpty()) item { Empty(t("shipments.none")) }
        items(rows, key = { it.shipmentId }) { ShipmentRow(it, detailed = true) { onSelect(it.slotId) } }
    }
}

@Composable private fun Step(number: Int, title: String, hint: String) = Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
    Box(Modifier.size(28.dp).background(Palette.primary, RoundedCornerShape(9.dp)), Alignment.Center) {
        Text("$number", color = Color.White, fontWeight = FontWeight.Bold)
    }
    Column { H2(title); Hint(hint) }
}

/** The deposit response carries NO pickup code and does not mean the door opened. */
@Composable private fun Tracker(deposit: DepositResponse, onNew: () -> Unit, onSeeAll: () -> Unit) {
    var resolved by remember(deposit.commandId) { mutableStateOf<CommandResult?>(null) }
    // Stop asking once the device has answered.
    val command = rememberPoll(deposit.commandId, 3000L) {
        resolved ?: Backend.api.command(deposit.commandId).also { if (it.result != "unknown_or_pending") resolved = it }
    }
    // Follow this shipment past completion: it leaves the active list once collected.
    val tracked = rememberPoll(deposit.shipmentId, 3000L) { Backend.api.shipment(deposit.shipmentId) }
    val shipment = tracked.data
    val result = command.data?.result ?: "unknown_or_pending"
    val tone = commandTone(result)
    val accepted = result == "accepted"
    val inside = shipment != null && shipment.state in setOf("ready", "reserved", "opening", "completed")
    val waiting = shipment == null || shipment.state == "pending"

    Page {
        item { PageHeader(t("deposit.granted", "id" to deposit.slotId)) }
        item { ErrorNote(command.error) }
        item { ErrorNote(tracked.error) }
        item {
            Card {
                TimelineStep(true,false, t("deposit.tlGranted")) { Hint(t("deposit.tlGrantedText", "id" to deposit.slotId)) }
                TimelineStep(accepted, !accepted, t("deposit.tlUnlock")) {
                    Badge(tone ?: Tone.Neutral, if (tone != null) t("commandResult.$result") else result)
                }
                TimelineStep(inside, accepted && waiting, t("deposit.tlPlace")) { Hint(t("deposit.tlPlaceText", "id" to deposit.slotId)) }
                TimelineStep(inside, false, t("deposit.tlCode")) {
                    if (shipment != null) {
                        Badge(shipmentTone(shipment.state), t("shipmentState.${shipment.state}"))
                        Hint(t("shipmentHint.${shipment.state}"))
                    }
                }
            }
        }
        item { Hint(t("deposit.footer")) }
        item { Primary(t("deposit.another"), Modifier.fillMaxWidth(), onClick = onNew) }
        item { Ghost(t("deposit.seeShipments"), Modifier.fillMaxWidth(), onClick = onSeeAll) }
    }
}

@Composable private fun TimelineStep(done: Boolean, active: Boolean, title: String, content: @Composable ColumnScope.() -> Unit) =
    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        val color = if (done) Tone.Ok.color else if (active) Palette.primary else Color(0xFFCBD5E1)
        Box(Modifier.padding(top = 2.dp).size(18.dp).background(color, RoundedCornerShape(9.dp)).padding(if (done) 0.dp else 3.dp)) {
            if (!done) Box(Modifier.fillMaxSize().background(Color.White, RoundedCornerShape(9.dp)))
        }
        Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(title, fontWeight = FontWeight.SemiBold)
            content()
        }
    }

@Composable fun DepositScreen(lockers: Poll<List<LockerSlot>>, shipments: Poll<List<Shipment>>, cabinet: Poll<Cabinet>,
    onSeeAll: () -> Unit) {
    var item by remember { mutableStateOf<String?>(null) }
    var length by remember { mutableStateOf("") }
    var width by remember { mutableStateOf("") }
    var height by remember { mutableStateOf("") }
    var upright by remember { mutableStateOf(false) }
    var phone by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var picked by remember { mutableStateOf<Int?>(null) }
    var result by remember { mutableStateOf<DepositResponse?>(null) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    result?.let { deposit ->
        Tracker(deposit, onSeeAll = onSeeAll, onNew = {
            result = null; item = null; length = ""; width = ""; height = ""; phone = ""; email = ""; picked = null
        })
        return
    }

    val size = ItemSize(length.toDoubleOrNull() ?: 0.0, width.toDoubleOrNull() ?: 0.0, height.toDoubleOrNull() ?: 0.0)
    // Active shipments still hold their compartment even when the device reports it empty.
    val reserved = shipments.data.orEmpty().filter { it.state in HOLDING }.map { it.slotId }.toSet()
    val c = cabinet.data
    val rec = if (c != null && size.complete) recommend(size, c.layout(), lockers.data.orEmpty(), reserved, upright) else null
    fun usable(id: Int?) = rec != null && rec.slots.any { it.slotId == id && it.fits && it.free }
    val chosen = if (usable(picked)) picked else rec?.best
    val marks: Marks? = rec?.slots?.associate {
        it.slotId to if (it.slotId == chosen) "best" else if (!it.fits) "nofit" else if (it.free) "fit" else "busy"
    }
    // The backend returns 422 without an email (the code is delivered by email), so require it.
    val formValid = phone.isNotBlank() && android.util.Patterns.EMAIL_ADDRESS.matcher(email.trim()).matches()

    Page {
        item { PageHeader(t("nav.deposit"), t("deposit.subtitle")) }
        item { ErrorNote(cabinet.error ?: lockers.error) }
        item {
            Card {
                Step(1, t("deposit.parcelTitle"), t("deposit.parcelHint"))
                PARCEL_PRESETS.chunked(2).forEach { pair ->
                    Row(Modifier.height(IntrinsicSize.Max), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        pair.forEach { (id, s) ->
                            Selectable(item == id, {
                                item = id; length = num(s.length); width = num(s.width); height = num(s.height)
                            }, Modifier.weight(1f).fillMaxHeight()) {
                                Text(t("items.$id"), fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                Hint("${num(s.length)}×${num(s.width)}×${num(s.height)} mm")
                            }
                        }
                    }
                }
                val current = item
                Text(if (current == null) t("deposit.sizeTitle") else t("deposit.sizeOf",
                    "item" to t(if (current == "manual") "deposit.manual" else "items.$current")), fontWeight = FontWeight.Bold)
                Hint(t("deposit.sizeUnit"))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf(Triple("length", length) { v: String -> length = v },
                        Triple("width", width) { v: String -> width = v },
                        Triple("height", height) { v: String -> height = v }).forEach { (key, value, set) ->
                        Field(value, { set(it); item = "manual" }, t("deposit.$key"), Modifier.weight(1f),
                            KeyboardType.Decimal, maxLength = 6)
                    }
                }
                // The whole row toggles, like the web's <label>.
                Row(Modifier.fillMaxWidth().toggleable(upright, role = Role.Checkbox) { upright = it },
                    verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(upright, null, Modifier.padding(12.dp))
                    Text(t("deposit.upright"), fontSize = 13.sp)
                }
            }
        }
        item {
            Card {
                H2(t("deposit.slotTitle"))
                Hint(t("deposit.slotHint", "mm" to CLEARANCE_MM))
                val fit = rec?.slots?.find { it.slotId == chosen }
                if (!size.complete) Callout(t("deposit.needSize"))
                else if (chosen != null && fit != null) {
                    Row(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.size(52.dp).background(Palette.primary, RoundedCornerShape(12.dp)), Alignment.Center) {
                            Text("$chosen", color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                        }
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(t("slot.title", "id" to chosen) + if (picked == chosen && rec.best != chosen) " ${t("deposit.manualPick")}" else "",
                                fontWeight = FontWeight.Bold)
                            c?.compartments?.find { it.slotId == chosen }?.let { Hint(formatMm(it)) }
                            LinearProgressIndicator({ fit.fill.toFloat() }, Modifier.fillMaxWidth())
                            Hint(t("deposit.fillShort", "pct" to (fit.fill * 100).roundToInt()))
                        }
                    }
                } else if (rec != null) Callout(t(if (rec.allBusy) "deposit.allBusy" else "deposit.tooLarge"), Tone.Bad)

                rec?.slots?.forEach { s ->
                    val mark = marks?.get(s.slotId) ?: "nofit"
                    Selectable(mark == "best", { picked = s.slotId }, Modifier.fillMaxWidth(), enabled = usable(s.slotId)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(t("slot.title", "id" to s.slotId), fontWeight = FontWeight.Bold)
                                c?.compartments?.find { it.slotId == s.slotId }?.let { Hint(formatMm(it)) }
                            }
                            Badge(when (mark) { "best" -> Tone.Info; "fit" -> Tone.Ok; "busy" -> Tone.Warn; else -> Tone.Neutral },
                                t("cabinet.mark.$mark"))
                        }
                    }
                }
                if (c != null) CabinetView(c.layout(), lockers.data.orEmpty(), chosen, marks) { if (usable(it)) picked = it }
            }
        }
        item {
            Card {
                Step(2, t("deposit.recipientTitle"), t("deposit.recipientHint"))
                Field(phone, { phone = it }, t("deposit.phone"), keyboard = KeyboardType.Phone, maxLength = 32, placeholder = "09xx xxx xxx")
                Field(email, { email = it }, t("deposit.email"), keyboard = KeyboardType.Email, maxLength = 254,
                    placeholder = "nguoinhan@example.com")
            }
        }
        item { ErrorNote(error) }
        item {
            val label = if (busy) t("deposit.submitting") else if (chosen != null) t("deposit.submit", "id" to chosen)
                else t(if (size.complete) "deposit.noSlot" else "deposit.sizeFirst")
            Primary(label, Modifier.fillMaxWidth(), enabled = !busy && chosen != null && formValid) {
                busy = true; error = null
                scope.launch {
                    try {
                        result = Backend.api.deposit(DepositRequest(phone.trim(), email.trim(), chosen))
                        shipments.refresh()
                    } catch (e: Exception) {
                        error = errorMessage(e)
                    }
                    busy = false
                }
            }
        }
    }
}
