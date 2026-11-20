#ifndef DEVICE_ESP_DRIVERS_LCD_H
#define DEVICE_ESP_DRIVERS_LCD_H
#include "app/app.h"
void esp_display_init(void);
void esp_display_update(const locker_app_t *app);
/* Show "Vol[#####-----] 50%" on the bottom LCD row for a few seconds. */
void esp_display_volume(unsigned percent);
#endif
