#include "platform/esp32/network.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_netif.h"
#include "esp_crt_bundle.h"
#include "esp_sntp.h"
#include "mqtt_client.h"
#include "sdkconfig.h"
#include <stdio.h>
#include <string.h>
/* An sdkconfig generated before a change in sdkconfig.defaults silently keeps the old values. */
_Static_assert(CONFIG_LWIP_SNTP_MAX_SERVERS >= 3,
               "Outdated sdkconfig: delete firmware/build/config and build again");
typedef struct {
  locker_rx_kind_t kind;
  char json[513];
} incoming_t;
static QueueHandle_t incoming;
static esp_mqtt_client_handle_t client;
static locker_link_status_t status;
static portMUX_TYPE mutex = portMUX_INITIALIZER_UNLOCKED;
static char prefix[96];
static bool mqtt_started;
static int send_json(void *ctx, const char *topic, const char *json, bool retain) {
  (void)ctx;
  if (!strstr(topic, "/auth_request")) puts(json);
  if (!client)
    return -1;
  portENTER_CRITICAL(&mutex);
  bool connected = status.connected;
  portEXIT_CRITICAL(&mutex);
  if (!connected)
    return -1; /* durable app outbox owns offline events */
  int queued = esp_mqtt_client_enqueue(client, topic, json, 0, 1, retain, true);
  if (queued < 0) {
    portENTER_CRITICAL(&mutex);
    status.dropped++;
    portEXIT_CRITICAL(&mutex);
  }
  return queued >= 0 ? 0 : -1;
}
static int receive(void *ctx, locker_rx_kind_t *kind, char *json, size_t size) {
  (void)ctx;
  incoming_t value;
  if (!incoming || xQueueReceive(incoming, &value, 0) != pdTRUE)
    return 0;
  if (strlen(value.json) >= size)
    return -1;
  *kind = value.kind;
  strcpy(json, value.json);
  return 1;
}
static locker_link_status_t get_status(void *ctx) {
  (void)ctx;
  portENTER_CRITICAL(&mutex);
  locker_link_status_t value = status;
  portEXIT_CRITICAL(&mutex);
  wifi_ap_record_t ap;
  if (value.wifi && esp_wifi_sta_get_ap_info(&ap) == ESP_OK)
    value.rssi = ap.rssi;
  return value;
}
#define WIFI_RETRY_US (10 * 1000 * 1000)
/* Retrying on the disconnect event alone stops for good if one attempt ends without an event, so
 * ask again for as long as there is no address. */
static void wifi_retry(void *ctx) {
  (void)ctx;
  portENTER_CRITICAL(&mutex);
  bool online = status.wifi;
  portEXIT_CRITICAL(&mutex);
  wifi_ap_record_t ap;
  if (online || esp_wifi_sta_get_ap_info(&ap) == ESP_OK) /* associated: waiting for an address */
    return;
  esp_err_t error = esp_wifi_connect();
  ESP_LOGW("network", "No Wi-Fi for a while, connecting again: %s", esp_err_to_name(error));
}
static void wifi_event(void *ctx, esp_event_base_t base, int32_t id, void *data) {
  (void)ctx;
  if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START)
    esp_wifi_connect();
  else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
    /* The reason tells a wrong password apart from an access point that is absent or refusing. */
    const wifi_event_sta_disconnected_t *lost = data;
    ESP_LOGW("network", "Wi-Fi disconnected, reason %u, rssi %d", (unsigned)lost->reason, (int)lost->rssi);
    portENTER_CRITICAL(&mutex);
    status.wifi = false;
    status.connected = false;
    status.reconnects++;
    portEXIT_CRITICAL(&mutex);
    esp_wifi_connect();
  } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
    portENTER_CRITICAL(&mutex);
    status.wifi = true;
    portEXIT_CRITICAL(&mutex);
    /* Not before: a request sent without a network costs 30 s until the next one. */
    if (!esp_sntp_enabled())
      esp_sntp_init();
    if (client && !mqtt_started) {
      mqtt_started = true;
      esp_mqtt_client_start(client);
    }
  }
}
static void mqtt_event(void *ctx, esp_event_base_t base, int32_t id, void *data) {
  (void)ctx;
  (void)base;
  esp_mqtt_event_handle_t e = data;
  if (id == MQTT_EVENT_CONNECTED) {
    portENTER_CRITICAL(&mutex);
    status.connected = true;
    portEXIT_CRITICAL(&mutex);
    char topic[128];
    snprintf(topic, sizeof(topic), "%s/command", prefix);
    esp_mqtt_client_subscribe(client, topic, 1);
    snprintf(topic, sizeof(topic), "%s/event_ack", prefix);
    esp_mqtt_client_subscribe(client, topic, 1);
    snprintf(topic, sizeof(topic), "%s/auth_response", prefix);
    esp_mqtt_client_subscribe(client, topic, 1);
    snprintf(topic, sizeof(topic), "%s/online", prefix);
    esp_mqtt_client_enqueue(client, topic, "true", 0, 1, true, true);
  } else if (id == MQTT_EVENT_DISCONNECTED) {
    portENTER_CRITICAL(&mutex);
    status.connected = false;
    portEXIT_CRITICAL(&mutex);
  } else if (id == MQTT_EVENT_DATA) {
    static incoming_t message;
    static int received = 0, total = 0;
    static bool valid = false;
    if (e->current_data_offset == 0) {
      received = 0;
      total = e->total_data_len;
      valid = total > 0 && total <= (int)sizeof(message.json) - 1;
      char topic[128];
      snprintf(topic, sizeof(topic), "%s/command", prefix);
      bool command = e->topic_len == (int)strlen(topic) && !memcmp(e->topic, topic, e->topic_len);
      snprintf(topic, sizeof(topic), "%s/event_ack", prefix);
      bool ack = e->topic_len == (int)strlen(topic) && !memcmp(e->topic, topic, e->topic_len);
      snprintf(topic, sizeof(topic), "%s/auth_response", prefix);
      bool auth = e->topic_len == (int)strlen(topic) && !memcmp(e->topic, topic, e->topic_len);
      valid = valid && !e->retain && (command || ack || auth);
      message.kind = auth ? LOCKER_RX_AUTH_RESPONSE : ack ? LOCKER_RX_EVENT_ACK : LOCKER_RX_COMMAND;
    }
    if (!valid || e->current_data_offset != received || e->data_len < 0 ||
        received + e->data_len > total) {
      valid = false;
      return;
    }
    memcpy(message.json + received, e->data, e->data_len);
    received += e->data_len;
    if (received == total) {
      message.json[received] = 0;
      if (memchr(message.json, 0, received) || xQueueSend(incoming, &message, 0) != pdTRUE) {
        portENTER_CRITICAL(&mutex);
        status.dropped++;
        portEXIT_CRITICAL(&mutex);
      }
      valid = false;
    }
  }
}
bool esp_network_init(const esp_device_config_t *c, locker_transport_t *port) {
  *port = (locker_transport_t){NULL, send_json, receive, get_status};
  snprintf(prefix, sizeof(prefix), "locker/%s", c->application.device_id);
  if (esp_netif_init() != ESP_OK || esp_event_loop_create_default() != ESP_OK)
    return false;
  if (!esp_netif_create_default_wifi_sta())
    return false;
  wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
  if (esp_wifi_init(&init) != ESP_OK)
    return false;
  if (c->mqtt_uri[0]) {
    incoming = xQueueCreate(8, sizeof(incoming_t));
    if (!incoming)
      return false;
    static char will[128];
    snprintf(will, sizeof(will), "%s/online", prefix);
    esp_mqtt_client_config_t mqtt = {
        .broker.address.uri = c->mqtt_uri,
        .broker.verification.crt_bundle_attach = esp_crt_bundle_attach,
        .credentials.client_id = c->application.device_id,
        .credentials.username = c->mqtt_user,
        .credentials.authentication.password = c->mqtt_password,
        .session.keepalive = 15,
        .session.last_will = {.topic = will, .msg = "false", .qos = 1, .retain = 1},
        .buffer.size = 1024,
        .network.reconnect_timeout_ms = 5000,
        .outbox.limit = 16384};
    client = esp_mqtt_client_init(&mqtt);
    if (!client)
      return false;
    esp_mqtt_client_register_event(client, ESP_EVENT_ANY_ID, mqtt_event, NULL);
    status.configured = true;
  }
  esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, wifi_event, NULL);
  esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, wifi_event, NULL);
  wifi_config_t wifi = {0};
  /* ESP-IDF permits full 32-byte SSIDs / 64-byte PSKs without a terminator. */
  memcpy(wifi.sta.ssid, c->ssid, strlen(c->ssid));
  memcpy(wifi.sta.password, c->password, strlen(c->password));
  esp_wifi_set_storage(WIFI_STORAGE_RAM);
  esp_wifi_set_mode(WIFI_MODE_STA);
  esp_wifi_set_config(WIFI_IF_STA, &wifi);
  esp_sntp_setoperatingmode(SNTP_OPMODE_POLL);
  /* Pool names can resolve to a dead server, and without UTC the device refuses every command. */
  esp_sntp_setservername(0, "time.google.com");
  esp_sntp_setservername(1, "time.cloudflare.com");
  esp_sntp_setservername(2, "pool.ntp.org");
  if (esp_wifi_start() != ESP_OK)
    return false;
  const esp_timer_create_args_t retry = {.callback = wifi_retry, .name = "wifi_retry"};
  esp_timer_handle_t timer;
  return esp_timer_create(&retry, &timer) == ESP_OK &&
         esp_timer_start_periodic(timer, WIFI_RETRY_US) == ESP_OK;
}
