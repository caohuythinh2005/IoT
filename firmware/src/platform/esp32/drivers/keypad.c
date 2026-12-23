#include "platform/esp32/drivers/keypad.h"
#include "panel/keypad.h"
#include "sdkconfig.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_rom_sys.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"

static const gpio_num_t rows[] = {CONFIG_LOCKER_ROW_1, CONFIG_LOCKER_ROW_2,
                                 CONFIG_LOCKER_ROW_3, CONFIG_LOCKER_ROW_4};
static const gpio_num_t cols[] = {CONFIG_LOCKER_COL_1, CONFIG_LOCKER_COL_2,
                                 CONFIG_LOCKER_COL_3, CONFIG_LOCKER_COL_4};
static QueueHandle_t events;
static uint16_t scan(void) {
  uint16_t pressed = 0;
  for (unsigned r = 0; r < 4; r++) {
    gpio_set_level(rows[r], 0);
    gpio_set_direction(rows[r], GPIO_MODE_OUTPUT);
    esp_rom_delay_us(3);
    for (unsigned c = 0; c < 4; c++)
      if (!gpio_get_level(cols[c]))
        pressed |= (uint16_t)(1u << (4 * r + c));
    gpio_set_direction(rows[r], GPIO_MODE_INPUT);
  }
  return pressed;
}
static void poll(void *context) {
  (void)context;
  panel_keypad_t keypad;
  panel_keypad_init(&keypad, CONFIG_LOCKER_KEYPAD_PRESS_MS, CONFIG_LOCKER_KEYPAD_RELEASE_MS);
  TickType_t last = xTaskGetTickCount();
  uint16_t last_raw = 0; /* TEMP-DEBUG */
  while (true) {
    uint16_t raw = scan(); /* TEMP-DEBUG */
    if (raw != last_raw) { ESP_LOGI("keypad", "raw=0x%04x", raw); last_raw = raw; } /* TEMP-DEBUG */
    char key = panel_keypad_sample(&keypad, raw, (uint64_t)esp_timer_get_time() / 1000);
    if (key && xQueueSend(events, &key, 0) != pdTRUE)
      ESP_LOGW("keypad", "Input queue full; key discarded");
    vTaskDelayUntil(&last, pdMS_TO_TICKS(CONFIG_LOCKER_KEYPAD_SCAN_MS));
  }
}
bool esp_keypad_init(void) {
  events = xQueueCreate(32, sizeof(char));
  if (!events)
    return false;
  for (unsigned i = 0; i < 4; i++) {
    /* GPIO 12-15 start as JTAG pins; until they are switched to GPIO, a row cannot be driven low. */
    gpio_reset_pin(rows[i]);
    gpio_reset_pin(cols[i]);
    gpio_set_direction(rows[i], GPIO_MODE_INPUT);
    gpio_set_pull_mode(rows[i], GPIO_FLOATING);
    gpio_set_level(rows[i], 0);
    gpio_set_direction(cols[i], GPIO_MODE_INPUT);
    gpio_set_pull_mode(cols[i], GPIO_PULLUP_ONLY);
  }
  if (xTaskCreate(poll, "keypad", 3072, NULL, tskIDLE_PRIORITY + 2, NULL) != pdPASS) {
    vQueueDelete(events);
    events = NULL;
    return false;
  }
  return true;
}
char esp_keypad_read(void) {
  char key = 0;
  if (events)
    xQueueReceive(events, &key, 0);
  return key;
}
