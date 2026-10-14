#ifndef LOCKER_HARDWARE_H
#define LOCKER_HARDWARE_H
#include "locker/types.h"
/* HAL uses zero-based slots 0..3; JSON locker IDs are 1..4 (0 means auto assign). */
typedef struct {
  void *context;
  int (*read)(void *context, unsigned slot, locker_sensors_t *sensors);
  int (*unlock)(void *context, unsigned slot, uint32_t duration_ms);
  void (*status)(void *context, unsigned slot, locker_state_t state);
  void (*alarm)(void *context, uint32_t duration_ms);
  void (*all_off)(void *context);
} locker_hardware_t;
#endif
