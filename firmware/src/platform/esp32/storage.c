#include "platform/esp32/storage.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "nvs.h"
static nvs_handle_t handle;
static int load(void *ctx, void *data, size_t size) {
  (void)ctx;
  size_t actual = 0;
  esp_err_t err = nvs_get_blob(handle, "snapshot", NULL, &actual);
  if (err == ESP_ERR_NVS_NOT_FOUND)
    return 1;
  if (err != ESP_OK || actual != size)
    return -1;
  return nvs_get_blob(handle, "snapshot", data, &actual) == ESP_OK ? 0 : -1;
}
static int save(void *ctx, const void *data, size_t size) {
  (void)ctx;
  return nvs_set_blob(handle, "snapshot", data, size) == ESP_OK && nvs_commit(handle) == ESP_OK
             ? 0
             : -1;
}
bool esp_storage_init(locker_storage_t *port) {
  if (nvs_open("locker-c3", NVS_READWRITE, &handle) != ESP_OK)
    return false;
  *port = (locker_storage_t){NULL, load, save};
  return true;
}
