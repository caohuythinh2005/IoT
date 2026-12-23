package com.smartlocker.app.data

import android.content.Context
import com.smartlocker.app.BuildConfig
import java.io.IOException
import java.util.TimeZone
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.decodeFromJsonElement
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import retrofit2.HttpException
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Path
import retrofit2.http.Query

interface LockerApi {
    @POST("auth/login") suspend fun login(@Body body: LoginRequest): LoginResponse
    @GET("auth/me") suspend fun me(): Me
    @GET("lockers") suspend fun lockers(): List<LockerSlot>
    @POST("lockers/{id}/force-open") suspend fun forceOpen(@Path("id") id: Int, @Body body: ForceOpenRequest): ForceOpenResponse
    @POST("packages/deposit") suspend fun deposit(@Body body: DepositRequest): DepositResponse
    @GET("packages/active") suspend fun shipments(): List<Shipment>
    @GET("packages/{id}") suspend fun shipment(@Path("id") id: String): Shipment
    @GET("packages/commands/{id}") suspend fun command(@Path("id") id: String): CommandResult
    @GET("cabinet") suspend fun cabinet(): Cabinet
    @PUT("cabinet") suspend fun saveCabinet(@Body body: CabinetLayout): Cabinet
    @GET("admin/device") suspend fun deviceRaw(): JsonElement
    @GET("admin/connection") suspend fun connection(): ConnectionStatus
    @GET("admin/logs") suspend fun logs(@Query("limit") limit: Int): List<SystemLog>
    @GET("admin/stats") suspend fun stats(
        @Query("days") days: Int,
        @Query("tz_minutes") tzMinutes: Int = TimeZone.getDefault().getOffset(System.currentTimeMillis()) / 60_000,
    ): Stats
}

@OptIn(ExperimentalSerializationApi::class)
val json = Json { ignoreUnknownKeys = true; explicitNulls = false; coerceInputValues = true }

object Backend {
    /** Called when an authenticated request gets a 401 (expired JWT). */
    var onUnauthorized: () -> Unit = {}
    private lateinit var context: Context

    fun init(context: Context) { this.context = context.applicationContext }

    private fun prefs() = context.getSharedPreferences("session", Context.MODE_PRIVATE)
    var token: String?
        get() = prefs().getString("token", null)
        set(value) = prefs().edit().putString("token", value).apply()

    val api: LockerApi by lazy {
        val client = OkHttpClient.Builder().addInterceptor { chain ->
            val original = chain.request()
            val bearer = token?.takeUnless { original.url.encodedPath.endsWith("/auth/login") }
            val request = bearer?.let { original.newBuilder().header("Authorization", "Bearer $it").build() } ?: original
            chain.proceed(request).also { if (it.code == 401 && bearer != null && bearer == token) onUnauthorized() }
        }.build()
        Retrofit.Builder().baseUrl(BuildConfig.API_BASE_URL).client(client)
            .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
            .build().create(LockerApi::class.java)
    }

    suspend fun device(): DeviceInfo? = api.deviceRaw().let { if (it is JsonNull) null else json.decodeFromJsonElement<DeviceInfo>(it) }
}

/** FastAPI `detail` is a string, a validation-error array (422) or an object with `message` (503). */
fun errorMessage(error: Throwable): String = when (error) {
    is HttpException -> {
        val fallback = t("errors.http", "status" to error.code())
        val detail = runCatching {
            (json.parseToJsonElement(error.response()!!.errorBody()!!.string()) as JsonObject)["detail"]
        }.getOrNull()
        when (detail) {
            is JsonPrimitive -> detail.content
            is JsonArray -> detail.mapNotNull { ((it as? JsonObject)?.get("msg") as? JsonPrimitive)?.content }
                .joinToString("; ").ifEmpty { fallback }
            is JsonObject -> (detail["message"] as? JsonPrimitive)?.content ?: fallback
            else -> fallback
        }
    }
    is IOException -> t("errors.network")
    else -> error.message ?: error.toString()
}
