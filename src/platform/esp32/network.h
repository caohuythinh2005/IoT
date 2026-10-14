#ifndef DEVICE_ESP_NETWORK_H
#define DEVICE_ESP_NETWORK_H
#include "platform/esp32/config.h"
#include "ports/transport.h"
bool esp_network_init(const esp_device_config_t *config, locker_transport_t *port);
#endif
