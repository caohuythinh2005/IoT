#include "panel/keypad.h"
#include <string.h>
void panel_keypad_init(panel_keypad_t *keypad, uint32_t press_ms, uint32_t release_ms) {
  memset(keypad, 0, sizeof(*keypad));
  keypad->press_ms = press_ms;
  keypad->release_ms = release_ms;
}
char panel_keypad_sample(panel_keypad_t *keypad, uint16_t pressed, uint64_t now) {
  static const char keys[] = "123A456B789C*0#D";
  /* A matrix without diodes cannot safely interpret multiple held keys. */
  if (pressed && (pressed & (pressed - 1)))
    keypad->suppressed = true;
  if (pressed != keypad->raw) {
    keypad->raw = pressed;
    keypad->changed_at = now;
  }
  uint32_t delay = pressed ? keypad->press_ms : keypad->release_ms;
  if (now - keypad->changed_at < delay)
    return 0;
  if (!pressed) {
    keypad->stable = 0;
    keypad->suppressed = false;
    return 0;
  }
  if (keypad->stable == pressed)
    return 0;
  keypad->stable = pressed;
  if (keypad->suppressed)
    return 0;
  for (unsigned i = 0; i < 16; i++)
    if (pressed == (uint16_t)(1u << i))
      return keys[i];
  return 0;
}
