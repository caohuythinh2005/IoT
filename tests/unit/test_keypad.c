#include "panel/keypad.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static panel_keypad_t keypad;
static uint64_t time_ms;
static char output[128];
static unsigned count;
static const char keys[] = "123A456B789C*0#D";
static void reset(void) {
  panel_keypad_init(&keypad, 10, 10);
  time_ms = count = 0;
  memset(output, 0, sizeof(output));
}
static uint16_t mask(char key) {
  const char *position = strchr(keys, key);
  assert(position);
  return (uint16_t)(1u << (position - keys));
}
static void feed(uint16_t pressed, unsigned duration) {
  for (unsigned i = 0; i < duration; i += 5, time_ms += 5) {
    char key = panel_keypad_sample(&keypad, pressed, time_ms);
    if (key) {
      assert(count + 1 < sizeof(output));
      output[count++] = key;
    }
  }
}
int main(void) {
  reset();
  /* Quick clicks and repeated digits in a real demo-code pattern. */
  const char *sequence = "628868#";
  for (const char *p = sequence; *p; p++) {
    feed(mask(*p), 30);
    feed(0, 20);
  }
  assert(!strcmp(output, sequence));
  reset();
  feed(mask('8'), 500);
  assert(!strcmp(output, "8")); /* held keys must not auto-repeat */
  feed(0, 5);
  feed(mask('8'), 100);
  assert(!strcmp(output, "8")); /* brief release bounce */
  feed(0, 20);
  feed(mask('8'), 30);
  assert(!strcmp(output, "88"));
  reset();
  feed(mask('1'), 5);
  feed(0, 5);
  feed(mask('1'), 5);
  feed(0, 20);
  assert(!count); /* press bounce */
  feed(mask('1'), 30);
  assert(!strcmp(output, "1"));
  reset();
  feed(mask('1') | mask('5'), 30);
  feed(mask('5'), 30);
  assert(!count); /* ambiguous matrix requires a clean release */
  feed(0, 20);
  feed(mask('5'), 30);
  assert(!strcmp(output, "5"));
  reset();
  for (const char *p = keys; *p; p++) {
    feed(mask(*p), 30);
    feed(0, 20);
  }
  assert(!strcmp(output, keys));
  puts("PASS: short clicks, repeated digits, held keys, bounce, matrix ambiguity and all 16 keys");
  return 0;
}
