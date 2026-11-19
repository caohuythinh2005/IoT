#ifndef DEVICE_ESP_BOARD_H
#define DEVICE_ESP_BOARD_H
#include "ports/hardware.h"
bool esp_board_init(locker_hardware_t *port);
/* Buzzer loudness, 0-100 (default 100). Applied as PWM duty on the next alarm. */
unsigned esp_board_volume(void);
void esp_board_set_volume(unsigned percent);
#endif
