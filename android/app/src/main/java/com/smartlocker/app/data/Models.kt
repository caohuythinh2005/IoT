package com.smartlocker.app.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

// Mirrors web/src/api/types.ts. Statuses stay strings so a new backend value never breaks parsing.

@Serializable data class LoginRequest(val username: String, val password: String)
@Serializable data class LoginResponse(@SerialName("access_token") val accessToken: String, val role: String, val username: String)
@Serializable data class Me(val id: Int, val username: String, val role: String) {
    val isAdmin get() = role == "admin"
}

@Serializable data class LockerSlot(
    @SerialName("slot_id") val slotId: Int,
    val status: String = "UNKNOWN",
    val door: String = "CLOSED",
    val lock: String = "LOCKED",
    @SerialName("package") val hasPackage: Boolean = false,
    val vbat: Double = 0.0,
    val rssi: Int = 0,
    @SerialName("last_update") val lastUpdate: Double = 0.0,
)

@Serializable data class Shipment(
    @SerialName("shipment_id") val shipmentId: String,
    @SerialName("slot_id") val slotId: Int,
    val state: String,
    @SerialName("expires_at") val expiresAt: Double? = null,
    @SerialName("receiver_phone") val receiverPhone: String? = null,
    @SerialName("receiver_email") val receiverEmail: String? = null,
)

@Serializable data class DepositRequest(
    @SerialName("receiver_phone") val receiverPhone: String,
    @SerialName("receiver_email") val receiverEmail: String? = null,
    @SerialName("slot_id") val slotId: Int? = null,
)

@Serializable data class DepositResponse(
    @SerialName("slot_id") val slotId: Int,
    @SerialName("shipment_id") val shipmentId: String,
    @SerialName("command_id") val commandId: String,
)

@Serializable data class CommandResult(val id: String, val result: String)
@Serializable data class ForceOpenRequest(val reason: String)
@Serializable data class ForceOpenResponse(@SerialName("command_id") val commandId: String)

@Serializable data class DeviceInfo(
    @SerialName("device_id") val deviceId: String,
    @SerialName("fw_ver") val fwVer: String? = null,
    @SerialName("total_slots") val totalSlots: Int = 0,
    val ip: String? = null,
    val mac: String? = null,
)

@Serializable data class SystemLog(
    val id: Int,
    val timestamp: String,
    @SerialName("event_type") val eventType: String,
    @SerialName("slot_id") val slotId: Int? = null,
    val details: String? = null,
)

@Serializable data class Compartment(
    @SerialName("slot_id") val slotId: Int,
    val row: Int,
    val col: Int,
    @SerialName("row_span") val rowSpan: Int,
    @SerialName("col_span") val colSpan: Int,
    @SerialName("width_mm") val widthMm: Double,
    @SerialName("height_mm") val heightMm: Double,
    @SerialName("depth_mm") val depthMm: Double,
)

@Serializable data class CabinetLayout(
    val name: String,
    val variant: String,
    val rows: Int,
    val columns: Int,
    @SerialName("control_column") val controlColumn: String,
    val compartments: List<Compartment>,
)

/** GET/PUT /cabinet: a layout plus who saved it. */
@Serializable data class Cabinet(
    val name: String,
    val variant: String,
    val rows: Int,
    val columns: Int,
    @SerialName("control_column") val controlColumn: String,
    val compartments: List<Compartment>,
    /** Compartments the device drives (config/cabinet.json). */
    @SerialName("max_compartments") val maxCompartments: Int,
    @SerialName("updated_at") val updatedAt: String? = null,
    @SerialName("updated_by") val updatedBy: String? = null,
) {
    fun layout() = CabinetLayout(name, variant, rows, columns, controlColumn, compartments)
}

@Serializable data class ConnectionStatus(
    @SerialName("broker_host") val brokerHost: String,
    @SerialName("broker_port") val brokerPort: Int,
    @SerialName("broker_tls") val brokerTls: Boolean,
    @SerialName("mqtt_connected") val mqttConnected: Boolean,
    @SerialName("device_id") val deviceId: String,
    @SerialName("schema_version") val schemaVersion: Int,
    @SerialName("last_heartbeat") val lastHeartbeat: String? = null,
    @SerialName("heartbeat_age_s") val heartbeatAgeS: Double? = null,
    @SerialName("device_online") val deviceOnline: Boolean,
)

@Serializable data class StatsSummary(
    val deposits: Int, val pickups: Int, val uncollected: Int, val cancelled: Int, val faults: Int,
    @SerialName("connection_failures") val connectionFailures: Int,
    @SerialName("avg_pickup_minutes") val avgPickupMinutes: Double? = null,
)

@Serializable data class DayStats(
    val date: String, val deposits: Int, val pickups: Int, val uncollected: Int, val faults: Int,
    @SerialName("connection_failures") val connectionFailures: Int,
)

@Serializable data class SlotCount(@SerialName("slot_id") val slotId: Int, val deposits: Int)
@Serializable data class ConnectionEvent(
    val timestamp: String, @SerialName("event_type") val eventType: String, val details: String? = null,
)

@Serializable data class Stats(
    val days: Int,
    val today: StatsSummary,
    val month: StatsSummary,
    val range: StatsSummary,
    @SerialName("uncollected_now") val uncollectedNow: Int,
    val daily: List<DayStats>,
    @SerialName("by_slot") val bySlot: List<SlotCount>,
    @SerialName("recent_connection_events") val recentConnectionEvents: List<ConnectionEvent>,
)
