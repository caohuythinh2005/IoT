#include "platform/esp32/board.h"
#include "platform/esp32/clock.h"
#include "platform/esp32/storage.h"
#include "platform/esp32/network.h"
#include "platform/esp32/provisioning.h"
#include "platform/esp32/drivers/lcd.h"
#include "platform/esp32/drivers/keypad.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "driver/uart.h"
#include "esp_log.h"
void app_main(void) {
  /* Never erase NVS automatically: it contains shipment recovery and undelivered events. */
  if (nvs_flash_init() != ESP_OK) {
    ESP_LOGE("locker", "NVS initialization failed; service required");
    return;
  }
  static esp_device_config_t config;
  locker_ports_t ports = {0};
  if (!esp_config_load(&config) || !esp_board_init(&ports.hardware) || !esp_keypad_init() ||
      !esp_storage_init(&ports.storage) || !esp_network_init(&config, &ports.transport)) {
    ESP_LOGE("locker", "Platform initialization failed; locks disabled");
    return;
  }
  ports.clock = esp_clock_port();
  locker_app_t *app = locker_app_create(&config.application, &ports);
  if (!app)
    return;
  esp_display_init();
  uart_driver_install(UART_NUM_0, 2048, 0, 0, NULL, 0);
  while (true) {
    locker_app_tick(app);
    char key = esp_keypad_read();
    if (key) {
      /* Key click. Not while the keypad is blocked: it would cut the lockout alarm short. */
      if (!locker_app_controller(app)->blocked)
        ports.hardware.alarm(ports.hardware.context, 60);
      locker_app_key(app, key);
    }
    esp_display_update(app);
    esp_provision_poll(&config, app);
    vTaskDelay(pdMS_TO_TICKS(5));
  }
}
