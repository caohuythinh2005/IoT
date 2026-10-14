#ifndef DEVICE_ESP_DRIVERS_LCD_H
#define DEVICE_ESP_DRIVERS_LCD_H
#include "app/app.h"
void esp_display_init(void);
void esp_display_update(const locker_app_t *app);
#endif
