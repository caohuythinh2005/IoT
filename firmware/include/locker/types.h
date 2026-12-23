#ifndef LOCKER_TYPES_H
#define LOCKER_TYPES_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#ifndef LOCKER_COUNT
#error "LOCKER_COUNT comes from config/cabinet.json through firmware/cmake/cabinet_config.cmake"
#endif
#define LOCKER_EVENT_CAPACITY 32
#define LOCKER_JSON_CAPACITY 3072
typedef enum {
  LOCKER_EMPTY,
  LOCKER_DEPOSITING,
  LOCKER_OCCUPIED,
  LOCKER_PICKING_UP,
  LOCKER_EXPIRED,
  LOCKER_ADMIN_OPEN,
  LOCKER_FAULT
} locker_state_t;
typedef struct {
  bool door_closed;
  bool parcel_present;
} locker_sensors_t;
typedef struct {
  locker_state_t state;
  locker_sensors_t sensors;
  bool opened, pulse;
  char shipment_id[49];
  uint64_t action_at, stored_at, pulse_at;
  /* Parcel sensor sampling, see locker_controller_observe. */
  bool sampled, settling;
  uint64_t parcel_at;
} locker_slot_t;
const char *locker_state_name(locker_state_t state);
#endif
