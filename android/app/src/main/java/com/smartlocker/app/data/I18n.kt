package com.smartlocker.app.data

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.time.Instant
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.time.format.FormatStyle
import java.util.Locale
import org.json.JSONObject

/** Reads the web app's locale files (packaged as assets). vi is the fallback, as on the web. */
object I18n {
    private val files = mutableMapOf<String, JSONObject>()
    private lateinit var context: Context

    var code by mutableStateOf("vi")
        private set

    fun init(context: Context) {
        this.context = context.applicationContext
        val saved = prefs().getString("locale", null)
        val system = Locale.getDefault().language
        set(saved ?: if (system == "en") "en" else "vi")
    }

    fun set(next: String) {
        load("vi")
        load(next)
        code = next
        prefs().edit().putString("locale", next).apply()
    }

    private fun prefs() = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    private fun load(c: String) = files.getOrPut(c) {
        JSONObject(context.assets.open("$c.json").bufferedReader().use { it.readText() })
    }

    private fun lookup(root: JSONObject?, key: String): String? {
        var node: Any? = root
        for (part in key.split('.')) node = (node as? JSONObject)?.opt(part)
        return node as? String
    }

    fun t(key: String, params: Map<String, Any> = emptyMap()): String {
        var text = lookup(files[code], key) ?: lookup(files["vi"], key) ?: key
        for ((name, value) in params) text = text.replace("{$name}", value.toString())
        return text
    }

    val locale: Locale get() = Locale.forLanguageTag(if (code == "en") "en-US" else "vi-VN")
}

fun t(key: String, vararg params: Pair<String, Any>) = I18n.t(key, params.toMap())

private fun format(instant: Instant): String = DateTimeFormatter.ofLocalizedDateTime(FormatStyle.MEDIUM, FormatStyle.SHORT)
    .withLocale(I18n.locale).withZone(ZoneId.systemDefault()).format(instant)

/** Device timestamps are epoch seconds; 0/null means "never". */
fun formatEpoch(seconds: Double?) = if (seconds == null || seconds == 0.0) "—" else format(Instant.ofEpochSecond(seconds.toLong()))

/** SQLite returns naive UTC datetimes; values with a zone are honoured. */
fun parseUtcIso(iso: String): Instant = runCatching { OffsetDateTime.parse(iso).toInstant() }
    .getOrElse { LocalDateTime.parse(iso.replace(' ', 'T')).toInstant(ZoneOffset.UTC) }

fun formatUtcIso(iso: String?) = if (iso.isNullOrEmpty()) "—" else runCatching { format(parseUtcIso(iso)) }.getOrDefault(iso)
