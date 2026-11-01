#ifndef DEVICE_ESP_PROVISIONING_H
#define DEVICE_ESP_PROVISIONING_H
#include "platform/esp32/config.h"
#include "app/app.h"
void esp_provision_poll(const esp_device_config_t *current, const locker_app_t *app);
#endif
