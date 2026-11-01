#ifndef DEVICE_ESP_KEYPAD_H
#define DEVICE_ESP_KEYPAD_H
#include <stdbool.h>
bool esp_keypad_init(void);
char esp_keypad_read(void);
#endif
