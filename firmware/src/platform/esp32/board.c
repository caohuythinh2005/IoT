#include "platform/esp32/board.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "sdkconfig.h"
#include "driver/gpio.h"
#include "driver/rmt.h"
#include "driver/ledc.h"
#include "esp_timer.h"
#include "esp_random.h"
#include "esp_rom_sys.h"
#include <time.h>
#include <string.h>
static const gpio_num_t locks[] = {CONFIG_LOCKER_LOCK_1, CONFIG_LOCKER_LOCK_2, CONFIG_LOCKER_LOCK_3,
                                   CONFIG_LOCKER_LOCK_4};
static esp_timer_handle_t timers[LOCKER_COUNT], alarm_timer;
static struct {
  bool raw, stable;
  uint64_t at;
} filters[8];
static locker_state_t status_cache[LOCKER_COUNT];
static unsigned volume_percent = 100;
#define BUZZER_MAX_DUTY 128 /* 50% of 8 bits: a square wave is loudest here */
static void cutoff(void *ctx) {
  unsigned i = (unsigned)(uintptr_t)ctx;
  gpio_set_level(locks[i], 0);
}
static void alarm_cutoff(void *ctx) {
  (void)ctx;
  ledc_stop(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
}
static uint64_t mono(void *ctx) {
  (void)ctx;
  return (uint64_t)esp_timer_get_time() / 1000;
}
static uint8_t raw_sensors(void) {
  gpio_set_level(CONFIG_LOCKER_SENSOR_CLOCK, 0);
  gpio_set_level(CONFIG_LOCKER_SENSOR_LOAD, 0);
  esp_rom_delay_us(2);
  gpio_set_level(CONFIG_LOCKER_SENSOR_LOAD, 1);
  uint8_t bits = 0;
  for (int bit = 7; bit >= 0; bit--) {
    if (gpio_get_level(CONFIG_LOCKER_SENSOR_DATA))
      bits |= 1u << bit;
    gpio_set_level(CONFIG_LOCKER_SENSOR_CLOCK, 1);
    esp_rom_delay_us(1);
    gpio_set_level(CONFIG_LOCKER_SENSOR_CLOCK, 0);
  }
  return bits;
}
static int read_sensor(void *ctx, unsigned i, locker_sensors_t *out) {
  (void)ctx;
  if (i >= LOCKER_COUNT)
    return -1;
  if (i == 0) {
    uint8_t bits = raw_sensors();
    uint64_t t = mono(NULL);
    for (unsigned n = 0; n < 8; n++) {
      bool v = (bits & (1u << n)) != 0;
      if (v != filters[n].raw) {
        filters[n].raw = v;
        filters[n].at = t;
      }
      if (t - filters[n].at >= CONFIG_LOCKER_DEBOUNCE_MS)
        filters[n].stable = v;
    }
  }
  out->door_closed = !filters[2 * i].stable;
  out->parcel_present = filters[2 * i + 1].stable;
  return 0;
}
static int unlock(void *ctx, unsigned i, uint32_t duration) {
  (void)ctx;
  if (i >= LOCKER_COUNT)
    return -1;
  esp_timer_stop(timers[i]);
  if (esp_timer_start_once(timers[i], (uint64_t)duration * 1000) != ESP_OK)
    return -1;
  return gpio_set_level(locks[i], 1) == ESP_OK ? 0 : -1;
}
static void show_pixels(void) {
  rmt_item32_t items[LOCKER_COUNT * 24 + 1];
  unsigned n = 0;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    uint8_t red = 40, green = 0, blue = 0;
    locker_state_t s = status_cache[i];
    if (s == LOCKER_EMPTY) {
      red = 0;
      green = 30;
    } else if (s == LOCKER_OCCUPIED) {
      red = 0;
      blue = 40;
    } else if (s == LOCKER_EXPIRED) {
      red = 40;
      green = 10;
    } else if (s == LOCKER_DEPOSITING || s == LOCKER_PICKING_UP || s == LOCKER_ADMIN_OPEN) {
      red = 30;
      green = 25;
    }
    uint32_t value = ((uint32_t)green << 16) | ((uint32_t)red << 8) | blue;
    for (int bit = 23; bit >= 0; bit--) {
      bool one = (value & (1u << bit)) != 0;
      items[n].level0 = 1;
      items[n].duration0 = one ? 28 : 14;
      items[n].level1 = 0;
      items[n].duration1 = one ? 20 : 34;
      n++;
    }
  }
  items[n].level0 = 0;
  items[n].duration0 = 2400;
  items[n].level1 = 0;
  items[n].duration1 = 1;
  rmt_write_items(RMT_CHANNEL_0, items, (int)n + 1, true);
}
static void set_status(void *ctx, unsigned i, locker_state_t state) {
  (void)ctx;
  if (i < LOCKER_COUNT && status_cache[i] != state) {
    status_cache[i] = state;
    show_pixels();
  }
}
static void alarm_on(void *ctx, uint32_t duration) {
  (void)ctx;
  /* A short beep (key click, reminder) never cuts a longer alarm short. */
  static uint64_t until;
  uint64_t end = mono(NULL) + duration;
  if (end < until)
    return;
  until = end;
  ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, volume_percent * BUZZER_MAX_DUTY / 100);
  ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
  esp_timer_stop(alarm_timer);
  esp_timer_start_once(alarm_timer, (uint64_t)duration * 1000);
}
unsigned esp_board_volume(void) { return volume_percent; }
void esp_board_set_volume(unsigned percent) {
  volume_percent = percent > 100 ? 100 : percent;
  if (alarm_timer && volume_percent)
    alarm_on(NULL, 150); /* short confirmation beep at the new level */
}
static void off(void *ctx) {
  (void)ctx;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    gpio_set_level(locks[i], 0);
    esp_timer_stop(timers[i]);
  }
}
bool esp_board_init(locker_hardware_t *port) {
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    gpio_set_direction(locks[i], GPIO_MODE_OUTPUT);
    gpio_set_level(locks[i], 0);
    esp_timer_create_args_t args = {
        .callback = cutoff, .arg = (void *)(uintptr_t)i, .name = "lock-cutoff"};
    if (esp_timer_create(&args, &timers[i]) != ESP_OK)
      return false;
    status_cache[i] = LOCKER_FAULT;

  }
  gpio_set_direction(CONFIG_LOCKER_SENSOR_LOAD, GPIO_MODE_OUTPUT);
  gpio_set_direction(CONFIG_LOCKER_SENSOR_CLOCK, GPIO_MODE_OUTPUT);
  gpio_set_direction(CONFIG_LOCKER_SENSOR_DATA, GPIO_MODE_INPUT);
  uint8_t bits = raw_sensors();
  for (unsigned i = 0; i < 8; i++)
    filters[i].raw = filters[i].stable = (bits & (1u << i)) != 0;
  rmt_config_t rmt = RMT_DEFAULT_CONFIG_TX(CONFIG_LOCKER_STATUS_LED, RMT_CHANNEL_0);
  rmt.clk_div = 2;
  if (rmt_config(&rmt) != ESP_OK || rmt_driver_install(RMT_CHANNEL_0, 0, 0) != ESP_OK)
    return false;
  ledc_timer_config_t lt = {.speed_mode = LEDC_LOW_SPEED_MODE,
                            .duty_resolution = LEDC_TIMER_8_BIT,
                            .timer_num = LEDC_TIMER_0,
                            .freq_hz = 2000,
                            .clk_cfg = LEDC_AUTO_CLK};
  ledc_channel_config_t lc = {.gpio_num = CONFIG_LOCKER_BUZZER,
                              .speed_mode = LEDC_LOW_SPEED_MODE,
                              .channel = LEDC_CHANNEL_0,
                              .timer_sel = LEDC_TIMER_0,
                              .duty = 0};
#if CONFIG_LOCKER_BUZZER_ACTIVE_LOW
  lc.flags.output_invert = 1; /* rest high, also after ledc_stop() */
#endif
  if (ledc_timer_config(&lt) != ESP_OK || ledc_channel_config(&lc) != ESP_OK)
    return false;
  esp_timer_create_args_t args = {.callback = alarm_cutoff, .name = "alarm-cutoff"};
  if (esp_timer_create(&args, &alarm_timer) != ESP_OK)
    return false;
  *port = (locker_hardware_t){NULL, read_sensor, unlock, set_status, alarm_on, off};
  show_pixels();
  return true;
}
