#include "config/device_config.h"
#include <stdio.h>
#include <string.h>
void locker_config_defaults(locker_config_t *c) {
  memset(c, 0, sizeof(*c));
  snprintf(c->device_id, sizeof(c->device_id), "smart-locker-01");
  c->demo_mode = true;
  c->lock_ms = 3000;
  c->action_ms = 60000;
  c->request_timeout_ms = 10000;
  c->block_ms = 120000;
  c->alarm_ms = 5000;
  c->telemetry_ms = 5000;
  c->event_retry_ms = 5000;
  c->max_attempts = 3;
  c->parcel_open_ms = 3000;
  c->parcel_closed_ms = 20000;
  c->parcel_settle_ms = 500;
  c->reopen_ms = 10000;
}
bool locker_config_validate(const locker_config_t *c) {
  if (!c || !c->device_id[0] || !memchr(c->device_id, 0, sizeof(c->device_id)))
    return false;
  for (const char *p = c->device_id; *p; p++)
    if (!((*p >= 'a' && *p <= 'z') || (*p >= 'A' && *p <= 'Z') || (*p >= '0' && *p <= '9') ||
          *p == '-' || *p == '_'))
      return false;
  return c->lock_ms >= 100 && c->lock_ms <= 10000 && c->action_ms > c->lock_ms &&
         c->action_ms <= 600000 && c->request_timeout_ms >= 1000 && c->request_timeout_ms <= 30000 &&
         c->block_ms >= 1000 && c->alarm_ms <= c->block_ms && c->max_attempts > 0 &&
         c->max_attempts <= 10 && c->telemetry_ms >= 100 && c->event_retry_ms >= 100 &&
         c->parcel_open_ms >= 100 && c->parcel_open_ms <= 60000 && c->parcel_closed_ms >= 100 &&
         c->parcel_closed_ms <= 600000 && c->parcel_settle_ms <= 10000 &&
         c->reopen_ms >= 2 * c->lock_ms && c->reopen_ms <= 60000; /* rests as long as it pulls */
}
