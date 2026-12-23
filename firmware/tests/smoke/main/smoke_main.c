/* Wi-Fi/MQTT smoke test for a bare ESP32 board, driven by ../run.py over the serial port.
 *
 * Runs the production network.c without the locker application: with no sensors wired, floating
 * inputs would make the application change state and write NVS continuously. No GPIO is driven and
 * the received configuration stays in RAM. */
#include "platform/esp32/network.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "cJSON.h"
#include "driver/uart.h"
#include "esp_event.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#define STATE_INTERVAL_MS 1000
#define SCAN_MAX 20
static volatile int disconnect_reason;

static void on_disconnect(void *ctx, esp_event_base_t base, int32_t id, void *data) {
  (void)ctx;
  (void)base;
  (void)id;
  disconnect_reason = ((wifi_event_sta_disconnected_t *)data)->reason;
}

/* Returns true once a complete line is in the buffer. */
static bool read_line(char *line, size_t size) {
  static size_t used;
  uint8_t ch;
  while (uart_read_bytes(UART_NUM_0, &ch, 1, 0) == 1) {
    if (ch == '\n') {
      line[used] = 0;
      used = 0;
      return true;
    }
    if (used < size - 1) {
      line[used++] = (char)ch;
    }
  }
  return false;
}

static bool copy_field(const cJSON *root, const char *name, char *out, size_t size) {
  const char *value = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(root, name));
  if (!value || strlen(value) >= size) {
    return false;
  }
  strcpy(out, value);
  return true;
}

static void scan(void) {
  wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
  ESP_ERROR_CHECK(esp_netif_init());
  ESP_ERROR_CHECK(esp_event_loop_create_default());
  esp_netif_create_default_wifi_sta();
  ESP_ERROR_CHECK(esp_wifi_init(&init));
  ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
  ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
  ESP_ERROR_CHECK(esp_wifi_start());
  ESP_ERROR_CHECK(esp_wifi_scan_start(NULL, true));
  static wifi_ap_record_t found[SCAN_MAX];
  uint16_t count = SCAN_MAX;
  ESP_ERROR_CHECK(esp_wifi_scan_get_ap_records(&count, found));
  for (unsigned i = 0; i < count; i++) {
    cJSON *ap = cJSON_CreateObject();
    cJSON_AddStringToObject(ap, "ssid", (const char *)found[i].ssid);
    cJSON_AddNumberToObject(ap, "rssi", found[i].rssi);
    cJSON_AddNumberToObject(ap, "channel", found[i].primary);
    char *json = cJSON_PrintUnformatted(ap);
    if (json) {
      printf("SMOKE AP %s\n", json);
    }
    cJSON_free(json);
    cJSON_Delete(ap);
  }
  puts("SMOKE SCAN DONE");
  fflush(stdout);
  vTaskDelay(pdMS_TO_TICKS(200));
  esp_restart(); /* network.c must initialize Wi-Fi from a clean start */
}

static void publish_state(const locker_transport_t *port, const char *topic) {
  esp_netif_ip_info_t ip = {0};
  esp_netif_t *netif = esp_netif_get_handle_from_ifkey("WIFI_STA_DEF");
  if (netif) {
    esp_netif_get_ip_info(netif, &ip);
  }
  locker_link_status_t link = port->status(port->context);
  char json[256];
  snprintf(json, sizeof(json),
           "{\"smoke\":true,\"uptime_ms\":%llu,\"utc\":%lld,\"wifi\":%s,\"mqtt\":%s,"
           "\"ip\":\"" IPSTR "\",\"rssi\":%d,\"reconnects\":%lu,\"dropped\":%lu,"
           "\"reason\":%d,\"heap\":%lu}",
           (unsigned long long)(esp_timer_get_time() / 1000), (long long)time(NULL),
           link.wifi ? "true" : "false", link.connected ? "true" : "false", IP2STR(&ip.ip),
           link.rssi, (unsigned long)link.reconnects, (unsigned long)link.dropped,
           disconnect_reason, (unsigned long)esp_get_free_heap_size());
  port->send(port->context, topic, json, false); /* also printed on the serial port */
}

static void run(const esp_device_config_t *config) {
  locker_transport_t port;
  if (!esp_network_init(config, &port)) {
    puts("SMOKE ERROR network init failed");
    return;
  }
  esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_disconnect, NULL);
  char state[128], ack[128], message[513];
  snprintf(state, sizeof(state), "locker/%s/state", config->application.device_id);
  snprintf(ack, sizeof(ack), "locker/%s/ack", config->application.device_id);
  int64_t last = 0;
  while (true) {
    locker_rx_kind_t kind;
    if (port.receive(port.context, &kind, message, sizeof(message)) > 0) {
      port.send(port.context, ack, message, false);
      if (strstr(message, "\"wifi_drop\"")) {
        vTaskDelay(pdMS_TO_TICKS(500)); /* let the echo leave first */
        esp_wifi_disconnect();
      }
    }
    int64_t now = esp_timer_get_time() / 1000;
    if (now - last >= STATE_INTERVAL_MS) {
      last = now;
      publish_state(&port, state);
    }
    vTaskDelay(pdMS_TO_TICKS(5));
  }
}

void app_main(void) {
  if (nvs_flash_init() != ESP_OK) {
    puts("SMOKE ERROR nvs init failed"); /* never erased here, same rule as the real image */
    return;
  }
  uart_driver_install(UART_NUM_0, 2048, 0, 0, NULL, 0);
  uint8_t mac[6];
  esp_read_mac(mac, ESP_MAC_WIFI_STA);
  static char line[1100];
  static esp_device_config_t config;
  while (true) {
    if (read_line(line, sizeof(line))) {
      cJSON *root = cJSON_Parse(line);
      const char *type = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(root, "type"));
      if (type && !strcmp(type, "scan")) {
        scan();
      }
      if (type && !strcmp(type, "hello")) {
        const char *nonce = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(root, "nonce"));
        printf("SMOKE HELLO %s %02x%02x%02x%02x%02x%02x\n", nonce ? nonce : "", MAC2STR(mac));
        cJSON_Delete(root);
        continue;
      }
      bool valid = type && !strcmp(type, "run") &&
                   copy_field(root, "device_id", config.application.device_id,
                              sizeof(config.application.device_id)) &&
                   copy_field(root, "ssid", config.ssid, sizeof(config.ssid)) &&
                   copy_field(root, "password", config.password, sizeof(config.password)) &&
                   copy_field(root, "mqtt_uri", config.mqtt_uri, sizeof(config.mqtt_uri)) &&
                   copy_field(root, "mqtt_user", config.mqtt_user, sizeof(config.mqtt_user)) &&
                   copy_field(root, "mqtt_password", config.mqtt_password,
                              sizeof(config.mqtt_password));
      cJSON_Delete(root);
      if (valid) {
        puts("SMOKE RUN");
        run(&config);
        return;
      }
      puts("SMOKE ERROR invalid request");
    }
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}
