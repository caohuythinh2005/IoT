package com.smartlocker.app.data

// Port of web/src/lib/{cabinet,items,labels}.ts and the validation in CabinetSetupPage.tsx.
// Keep the two in step; app/src/test/.../LogicTest.kt covers the rules.

import kotlin.math.min

data class ItemSize(val length: Double = 0.0, val width: Double = 0.0, val height: Double = 0.0) {
    val complete get() = length > 0 && width > 0 && height > 0
}

const val CLEARANCE_MM = 10
const val STALE_SECONDS = 60
val HOLDING = setOf("pending", "ready", "reserved", "opening")

data class SlotFit(val slotId: Int, val fits: Boolean, val free: Boolean, val fill: Double)
data class Recommendation(val best: Int?, val slots: List<SlotFit>, val allBusy: Boolean)

fun fits(item: ItemSize, c: Compartment, upright: Boolean): Boolean {
    fun room(v: Double) = v - CLEARANCE_MM
    if (upright) {
        val (a, b) = listOf(item.length, item.width).sortedDescending()
        val (x, y) = listOf(c.widthMm, c.depthMm).sortedDescending()
        return item.height <= room(c.heightMm) && a <= room(x) && b <= room(y)
    }
    val box = listOf(c.widthMm, c.heightMm, c.depthMm).sortedDescending()
    return listOf(item.length, item.width, item.height).sortedDescending()
        .withIndex().all { (i, v) -> v <= room(box[i]) }
}

fun volumeLitres(c: Compartment) = c.widthMm * c.heightMm * c.depthMm / 1e6

fun isFree(slot: LockerSlot?, reserved: Set<Int>) = slot != null && slot.status == "EMPTY" &&
    slot.door == "CLOSED" && !slot.hasPackage && slot.slotId !in reserved

/** Tightest free compartment the item fits in, so large ones stay available. */
fun recommend(item: ItemSize, layout: CabinetLayout, lockers: List<LockerSlot>, reserved: Set<Int>, upright: Boolean): Recommendation {
    val itemVolume = item.length * item.width * item.height
    val slots = layout.compartments.map { c ->
        SlotFit(c.slotId, fits(item, c, upright), isFree(lockers.find { it.slotId == c.slotId }, reserved),
            min(1.0, itemVolume / (c.widthMm * c.heightMm * c.depthMm)))
    }
    val volume = layout.compartments.associate { it.slotId to volumeLitres(it) }
    val best = slots.filter { it.fits && it.free }
        .minWithOrNull(compareBy<SlotFit> { volume.getValue(it.slotId) }.thenBy { it.slotId })?.slotId
    return Recommendation(best, slots, best == null && slots.any { it.fits })
}

fun isStale(slot: LockerSlot?, nowSeconds: Double = System.currentTimeMillis() / 1000.0) =
    slot == null || slot.lastUpdate == 0.0 || nowSeconds - slot.lastUpdate > STALE_SECONDS

private fun grid(name: String, variant: String, rows: Int, columns: Int, w: Double, h: Double, d: Double) = CabinetLayout(
    name, variant, rows, columns, "right",
    List(rows * columns) { Compartment(it + 1, it / columns, it % columns, 1, 1, w, h, d) },
)

val CABINET_PRESETS = listOf(
    grid("Tủ 4 ngăn", "tu-4-ngan", 2, 2, 195.0, 362.5, 385.0),
    grid("Tủ demo 1 ngăn", "demo-mini-1-ngan", 1, 1, 195.0, 390.0, 390.0),
)

val PARCEL_PRESETS = listOf(
    "envelope" to ItemSize(320.0, 230.0, 15.0),
    "boxS" to ItemSize(200.0, 150.0, 100.0),
    "boxM" to ItemSize(300.0, 200.0, 150.0),
    "boxL" to ItemSize(350.0, 180.0, 340.0),
    "shoebox" to ItemSize(330.0, 200.0, 120.0),
    "clothes" to ItemSize(350.0, 250.0, 80.0),
)

/** A problem is an i18n key with its parameters, as in the web editor. */
data class Problem(val key: String, val params: Map<String, Any> = emptyMap())

fun validate(layout: CabinetLayout, maxCompartments: Int): List<Problem> {
    val problems = mutableListOf<Problem>()
    if (layout.compartments.isEmpty()) problems += Problem("setup.errEmpty")
    val seen = mutableSetOf<Int>()
    val taken = mutableSetOf<Pair<Int, Int>>()
    for (c in layout.compartments) {
        val id = mapOf("id" to c.slotId)
        if (!seen.add(c.slotId)) problems += Problem("setup.errDuplicate", id)
        if (c.slotId !in 1..maxCompartments) problems += Problem("setup.maxReached", mapOf("max" to maxCompartments))
        if (!(c.widthMm > 0 && c.heightMm > 0 && c.depthMm > 0)) problems += Problem("setup.errSize", id)
        if (c.row < 0 || c.col < 0 || c.rowSpan < 1 || c.colSpan < 1 ||
            c.row + c.rowSpan > layout.rows || c.col + c.colSpan > layout.columns) {
            problems += Problem("setup.errOutside", id + mapOf("rows" to layout.rows, "cols" to layout.columns))
            continue
        }
        var overlap = false
        for (r in c.row until c.row + c.rowSpan) for (k in c.col until c.col + c.colSpan) {
            if (!taken.add(r to k)) overlap = true
        }
        if (overlap) problems += Problem("setup.errOverlap", id)
    }
    return problems
}

enum class Tone { Neutral, Ok, Info, Warn, Bad }

fun lockerTone(status: String) = when (status) {
    "EMPTY" -> Tone.Ok
    "DEPOSITING", "OCCUPIED" -> Tone.Info
    "PICKING_UP", "ADMIN_OPEN" -> Tone.Warn
    "EXPIRED", "FAULT" -> Tone.Bad
    else -> Tone.Neutral
}

fun shipmentTone(state: String) = when (state) {
    "pending" -> Tone.Info
    "ready" -> Tone.Ok
    "reserved", "opening" -> Tone.Warn
    "fault" -> Tone.Bad
    else -> Tone.Neutral
}

/** null = a result this app does not know; show the raw string. */
fun commandTone(result: String): Tone? = when (result) {
    "unknown_or_pending" -> Tone.Info
    "accepted" -> Tone.Ok
    "rejected", "stale_or_clock_unset", "authorization_required", "device_error", "storage_error" -> Tone.Bad
    else -> null
}

/** 195.0 -> "195", 362.5 -> "362.5", as JavaScript prints them. */
fun num(v: Double) = if (v % 1.0 == 0.0) v.toLong().toString() else v.toString()

fun formatMm(c: Compartment) = "${num(c.widthMm)}×${num(c.heightMm)}×${num(c.depthMm)} mm"
