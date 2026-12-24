#include "platform/esp32/drivers/lcd.h"
#include "panel/display.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"
#include "driver/i2c.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include <stdio.h>
#include <string.h>
static bool enabled;
static char previous[4][21];
static char volume_row[21];
static uint64_t volume_until;
static bool nibble(uint8_t value, bool data) {
  uint8_t b = (value & 0xf0) | 8 | (data ? 1 : 0);
  uint8_t bytes[] = {b | 4, b};
  return i2c_master_write_to_device(I2C_NUM_0, CONFIG_LOCKER_LCD_ADDRESS, bytes, 2,
                                    pdMS_TO_TICKS(20)) == ESP_OK;
}
static void byte(uint8_t v, bool data) {
  nibble(v, data);
  nibble(v << 4, data);
  esp_rom_delay_us(45);
}
void esp_display_init(void) {
  i2c_config_t cfg = {.mode = I2C_MODE_MASTER,
                      .sda_io_num = CONFIG_LOCKER_LCD_SDA,
                      .scl_io_num = CONFIG_LOCKER_LCD_SCL,
                      .sda_pullup_en = true,
                      .scl_pullup_en = true,
                      .master.clk_speed = 100000};
  if (i2c_param_config(I2C_NUM_0, &cfg) != ESP_OK ||
      i2c_driver_install(I2C_NUM_0, I2C_MODE_MASTER, 0, 0, 0) != ESP_OK)
    return;
  vTaskDelay(pdMS_TO_TICKS(40));
  enabled = nibble(0x30, false);
  vTaskDelay(pdMS_TO_TICKS(5));
  nibble(0x30, false);
  esp_rom_delay_us(150);
  nibble(0x30, false);
  nibble(0x20, false);
  byte(0x28, false);
  byte(0x0c, false);
  byte(0x06, false);
  byte(0x01, false);
  vTaskDelay(pdMS_TO_TICKS(3));
}
static void line(unsigned row, const char *value) {
  char text[21];
  memset(text, ' ', 20);
  text[20] = 0;
  size_t n = strlen(value);
  if (n > 20)
    n = 20;
  memcpy(text, value, n);
  if (!strcmp(previous[row], text))
    return;
  strcpy(previous[row], text);
  static const uint8_t offsets[] = {0, 0x40, 0x14, 0x54};
  byte(0x80 | offsets[row], false);
  for (unsigned i = 0; i < 20; i++)
    byte((uint8_t)text[i], true);
}
void esp_display_volume(unsigned percent) {
  if (percent > 100)
    percent = 100;
  char bar[11];
  for (unsigned i = 0; i < 10; i++)
    bar[i] = i < percent / 10 ? '#' : '-';
  bar[10] = 0;
  snprintf(volume_row, sizeof(volume_row), "Vol[%s]%3u%% ", bar, percent);
  volume_until = (uint64_t)esp_timer_get_time() / 1000 + 3000;
  previous[3][0] = 0; /* force a redraw on the next update */
}
#if CONFIG_LOCKER_LCD_MIRROR
/* Development aid for tools/lcd_console.py: the four rows on the serial console, sent when they
 * change and once a second so that a console attached later catches up. */
static void mirror(char lines[PANEL_ROWS][PANEL_COLUMNS + 1], uint64_t now) {
  static char sent[PANEL_ROWS][PANEL_COLUMNS + 1];
  static uint64_t sent_at;
  char rows[PANEL_ROWS][PANEL_COLUMNS + 1] = {0};
  for (unsigned row = 0; row < PANEL_ROWS; row++)
    snprintf(rows[row], sizeof(rows[row]), "%-20.20s", lines[row]);
  if (!memcmp(sent, rows, sizeof(rows)) && now - sent_at < 1000)
    return;
  memcpy(sent, rows, sizeof(rows));
  sent_at = now;
  printf("@LCD|%s|%s|%s|%s|\n", rows[0], rows[1], rows[2], rows[3]);
}
#endif
void esp_display_update(const locker_app_t *app) {
  static uint64_t last = 0;
  uint64_t now = (uint64_t)esp_timer_get_time() / 1000;
  if (now - last < 150 || !app)
    return;
  last = now;
  char lines[PANEL_ROWS][PANEL_COLUMNS + 1];
  panel_render(app, lines);
  if (now < volume_until)
    memcpy(lines[3], volume_row, sizeof(volume_row));
#if CONFIG_LOCKER_LCD_MIRROR
  mirror(lines, now);
#endif
  if (!enabled) /* no LCD answered at start-up */
    return;
  for (unsigned row = 0; row < PANEL_ROWS; row++)
    line(row, lines[row]);
}
