#include "platform/esp32/clock.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_timer.h"
#include "esp_random.h"
#include <time.h>
static uint64_t mono(void *ctx) {
  (void)ctx;
  return (uint64_t)esp_timer_get_time() / 1000;
}
static uint64_t utc(void *ctx) {
  (void)ctx;
  time_t t = time(NULL);
  return t >= 1700000000 ? (uint64_t)t : 0;
}
static uint32_t random32(void *ctx) {
  (void)ctx;
  return esp_random();
}
locker_clock_t esp_clock_port(void) {
  locker_clock_t p = {NULL, mono, utc, random32};
  return p;
}
