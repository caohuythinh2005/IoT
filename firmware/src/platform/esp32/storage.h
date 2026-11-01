#ifndef DEVICE_ESP_STORAGE_H
#define DEVICE_ESP_STORAGE_H
#include "ports/storage.h"
#include <stdbool.h>
bool esp_storage_init(locker_storage_t *port);
#endif
