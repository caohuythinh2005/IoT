#ifndef DEVICE_ESP_CONFIG_H
#define DEVICE_ESP_CONFIG_H
#include "config/device_config.h"
typedef struct {
  locker_config_t application;
  char ssid[33], password[65], mqtt_uri[192], mqtt_user[65], mqtt_password[129];
} esp_device_config_t;
bool esp_config_load(esp_device_config_t *config);
#endif
