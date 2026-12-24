#ifndef LOCKER_CONFIG_H
#define LOCKER_CONFIG_H
#include "locker/types.h"
typedef struct {
  char device_id[64];
  bool demo_mode;
  uint32_t lock_ms, action_ms, request_timeout_ms, block_ms, alarm_ms, telemetry_ms, event_retry_ms;
  unsigned max_attempts;
  /* Parcel sensor filter, see locker_controller_observe. */
  uint32_t parcel_open_ms, parcel_shut_ms; /* how long a parcel reading must hold, door open / shut */
  /* Start-to-start period of the lock pulses while a parcel is left behind after pickup. */
  uint32_t reopen_ms;
} locker_config_t;
void locker_config_defaults(locker_config_t *config);
bool locker_config_validate(const locker_config_t *config);
#endif
