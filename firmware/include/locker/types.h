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
  /* Parcel sensor filter, see locker_controller_observe. sensors.parcel_present is the filtered
   * value; raw is the latest reading and raw_at when it last changed. */
  bool sampled, raw;
  uint64_t raw_at;
  bool settling;  /* the door has shut and the parcel value is not yet confirmed */
  bool unstable;  /* still not confirmed long after the door shut */
  bool before;    /* filtered value at the moment the door shut */
  uint64_t shut_at;
  locker_state_t prior; /* where ADMIN_OPEN returns to if the door is never opened */
} locker_slot_t;
#define LOCKER_PARCEL_CONFLICT_MS 5000   /* extra wait when shutting the door changed the reading */
#define LOCKER_PARCEL_UNSTABLE_MS 10000  /* shut this long and still not steady: report it */
const char *locker_state_name(locker_state_t state);
#endif
