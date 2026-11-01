#ifndef DEVICE_PANEL_KEYPAD_H
#define DEVICE_PANEL_KEYPAD_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {
  uint16_t raw, stable;
  uint64_t changed_at;
  uint32_t press_ms, release_ms;
  bool suppressed;
} panel_keypad_t;
void panel_keypad_init(panel_keypad_t *keypad, uint32_t press_ms, uint32_t release_ms);
/* Row-major 4x4 matrix bitmap. Returns one character per debounced press. */
char panel_keypad_sample(panel_keypad_t *keypad, uint16_t pressed, uint64_t now);
#endif
