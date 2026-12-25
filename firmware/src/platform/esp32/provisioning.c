#include "platform/esp32/provisioning.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "sdkconfig.h"
#include "nvs.h"
#include "cJSON.h"
#include "driver/uart.h"
#include "esp_system.h"
#include "platform/esp32/board.h"
#include "platform/esp32/drivers/lcd.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
static bool string_field(cJSON *r, const char *name, char *out, size_t size) {
  cJSON *v = cJSON_GetObjectItemCaseSensitive(r, name);
  if (!v)
    return true;
  if (!cJSON_IsString(v) || strlen(v->valuestring) >= size)
    return false;
  strcpy(out, v->valuestring);
  return true;
}
static bool apply(esp_device_config_t *c, cJSON *r) {
  if (!cJSON_IsObject(r) ||
      !string_field(r, "device_id", c->application.device_id, sizeof(c->application.device_id)) ||
      !string_field(r, "ssid", c->ssid, sizeof(c->ssid)) ||
      !string_field(r, "password", c->password, sizeof(c->password)) ||
      !string_field(r, "mqtt_uri", c->mqtt_uri, sizeof(c->mqtt_uri)) ||
      !string_field(r, "mqtt_user", c->mqtt_user, sizeof(c->mqtt_user)) ||
      !string_field(r, "mqtt_password", c->mqtt_password, sizeof(c->mqtt_password)))
    return false;
  cJSON *demo = cJSON_GetObjectItemCaseSensitive(r, "demo_mode");
  if (demo) {
    if (!cJSON_IsBool(demo))
      return false;
    c->application.demo_mode = cJSON_IsTrue(demo);
  }
  if (c->mqtt_uri[0] && strncmp(c->mqtt_uri, "mqtt://", 7) && strncmp(c->mqtt_uri, "mqtts://", 8))
    return false;
  return locker_config_validate(&c->application);
}
bool esp_config_load(esp_device_config_t *c) {
  memset(c, 0, sizeof(*c));
  locker_config_defaults(&c->application);
  snprintf(c->application.device_id, sizeof(c->application.device_id), "%s",
           CONFIG_LOCKER_DEVICE_ID);
#ifdef CONFIG_LOCKER_DEMO_MODE
  c->application.demo_mode = true;
#else
  c->application.demo_mode = false;
#endif
  c->application.lock_ms = CONFIG_LOCKER_LOCK_MS;
  c->application.action_ms = CONFIG_LOCKER_ACTION_MS;
  c->application.request_timeout_ms = CONFIG_LOCKER_REQUEST_TIMEOUT_MS;
  c->application.block_ms = CONFIG_LOCKER_BLOCK_MS;
  c->application.alarm_ms = CONFIG_LOCKER_ALARM_MS;
  c->application.max_attempts = CONFIG_LOCKER_MAX_ATTEMPTS;
  c->application.telemetry_ms = CONFIG_LOCKER_TELEMETRY_MS;
  c->application.event_retry_ms = CONFIG_LOCKER_EVENT_RETRY_MS;
  c->application.parcel_open_ms = CONFIG_LOCKER_PARCEL_OPEN_STABLE_MS;
  c->application.parcel_shut_ms = CONFIG_LOCKER_PARCEL_SHUT_STABLE_MS;
  c->application.reopen_ms = CONFIG_LOCKER_REOPEN_MS;
  snprintf(c->ssid, sizeof(c->ssid), "%s", CONFIG_LOCKER_WIFI_SSID);
  snprintf(c->password, sizeof(c->password), "%s", CONFIG_LOCKER_WIFI_PASSWORD);
  snprintf(c->mqtt_uri, sizeof(c->mqtt_uri), "%s", CONFIG_LOCKER_MQTT_URI);
  snprintf(c->mqtt_user, sizeof(c->mqtt_user), "%s", CONFIG_LOCKER_MQTT_USER);
  snprintf(c->mqtt_password, sizeof(c->mqtt_password), "%s", CONFIG_LOCKER_MQTT_PASSWORD);
  nvs_handle_t nvs;
  if (nvs_open("locker-config", NVS_READWRITE, &nvs) != ESP_OK)
    return false;
  size_t size = 0;
  esp_err_t err = nvs_get_str(nvs, "json", NULL, &size);
  if (err == ESP_ERR_NVS_NOT_FOUND) {
    nvs_close(nvs);
    return locker_config_validate(&c->application);
  }
  char json[1024];
  if (err != ESP_OK || size > sizeof(json) || nvs_get_str(nvs, "json", json, &size) != ESP_OK) {
    nvs_close(nvs);
    return false;
  }
  nvs_close(nvs);
  cJSON *r = cJSON_Parse(json);
  bool ok = apply(c, r);
  cJSON_Delete(r);
  return ok;
}
/* Console volume control: "volume", "volume 60", "volume +", "volume -". */
static bool volume_command(char *line) {
  if (strncmp(line, "volume", 6) || (line[6] && line[6] != ' ' && line[6] != '\r'))
    return false;
  char *arg = line + 6;
  while (*arg == ' ')
    arg++;
  char *end = arg + strlen(arg);
  while (end > arg && (end[-1] == '\r' || end[-1] == ' '))
    *--end = 0;
  long level = (long)esp_board_volume();
  if (!strcmp(arg, "+"))
    level += 10;
  else if (!strcmp(arg, "-"))
    level -= 10;
  else if (*arg) {
    char *tail;
    level = strtol(arg, &tail, 10);
    if (*tail || level < 0 || level > 100) {
      puts("VOLUME ERROR: use volume, volume 0-100, volume + or volume -");
      return true;
    }
  }
  if (level < 0)
    level = 0;
  if (level > 100)
    level = 100;
  if (*arg)
    esp_board_set_volume((unsigned)level);
  char bar[21];
  for (unsigned i = 0; i < 20; i++)
    bar[i] = (long)i < level / 5 ? '#' : '-';
  bar[20] = 0;
  printf("VOLUME [%s] %ld%%\n", bar, level);
  esp_display_volume((unsigned)level);
  return true;
}
void esp_provision_poll(const esp_device_config_t *current, const locker_app_t *app) {
  static char line[1100];
  static size_t used = 0;
  static bool overflow = false;
  uint8_t ch;
  unsigned processed = 0;
  while (processed++ < 128 && uart_read_bytes(UART_NUM_0, &ch, 1, 0) == 1) {
    if (ch != '\n') {
      if (used < sizeof(line) - 1)
        line[used++] = (char)ch;
      else
        overflow = true;
      continue;
    }
    line[used] = 0;
    size_t received = used;
    used = 0;
    if (overflow) {
      overflow = false;
      puts("PROVISION ERROR: too large");
      continue;
    }
    if (volume_command(line))
      continue;
    cJSON *root = cJSON_Parse(line);
    const char *type = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(root, "type"));
    cJSON *cfg = cJSON_GetObjectItemCaseSensitive(root, "config");
    esp_device_config_t candidate = *current;
    bool idle = locker_app_healthy(app);
    const locker_controller_t *state = locker_app_controller(app);
    for (unsigned i = 0; state && i < LOCKER_COUNT; i++)
      if (state->slots[i].state != LOCKER_EMPTY || state->slots[i].pulse)
        idle = false;
    /* Say which check failed. Never echo the line: it carries passwords. */
    const char *reason = NULL;
    if (!root)
      reason = "not valid JSON";
    else if (!type || strcmp(type, "provision"))
      reason = "not a provision message";
    else if (!idle)
      reason = "busy: every compartment must be empty";
    else if (!apply(&candidate, cfg))
      reason = "invalid field or value";
    else if (current->mqtt_uri[0] &&
             strcmp(candidate.application.device_id, current->application.device_id))
      reason = "device_id cannot change";
    if (reason) {
      printf("PROVISION ERROR: %s (received %u bytes)\n", reason, (unsigned)received);
      cJSON_Delete(root);
      continue;
    }
    /* Save a complete configuration, so later changes keep existing fields. */
    cJSON *r = cJSON_CreateObject();
    cJSON_AddStringToObject(r, "device_id", candidate.application.device_id);
    cJSON_AddStringToObject(r, "ssid", candidate.ssid);
    cJSON_AddStringToObject(r, "password", candidate.password);
    cJSON_AddStringToObject(r, "mqtt_uri", candidate.mqtt_uri);
    cJSON_AddStringToObject(r, "mqtt_user", candidate.mqtt_user);
    cJSON_AddStringToObject(r, "mqtt_password", candidate.mqtt_password);
    cJSON_AddBoolToObject(r, "demo_mode", candidate.application.demo_mode);
    char *json = cJSON_PrintUnformatted(r);
    nvs_handle_t handle;
    bool ok = false;
    if (json && nvs_open("locker-config", NVS_READWRITE, &handle) == ESP_OK) {
      ok = nvs_set_str(handle, "json", json) == ESP_OK && nvs_commit(handle) == ESP_OK;
      nvs_close(handle);
    }
    cJSON_free(json);
    cJSON_Delete(r);
    cJSON_Delete(root);
    if (ok) {
      puts("PROVISION OK: restarting");
      fflush(stdout);
      vTaskDelay(pdMS_TO_TICKS(200));
      esp_restart();
    } else
      puts("PROVISION ERROR: storage");
  }
}
