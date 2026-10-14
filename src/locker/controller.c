#include "locker/controller.h"
#include <stdio.h>
#include <string.h>
const char *locker_state_name(locker_state_t s) {
  static const char *names[] = {"EMPTY",   "DEPOSITING", "OCCUPIED", "PICKING_UP",
                                "EXPIRED", "ADMIN_OPEN", "FAULT"};
  return (unsigned)s < 7 ? names[s] : "FAULT";
}
static bool busy(const locker_slot_t *s) {
  return s->state == LOCKER_DEPOSITING || s->state == LOCKER_PICKING_UP ||
         s->state == LOCKER_ADMIN_OPEN;
}
static bool any_pulse(const locker_controller_t *c) {
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    if (c->slots[i].pulse)
      return true;
  return false;
}
static void start(locker_slot_t *s, locker_state_t state, uint64_t now) {
  s->state = state;
  s->pulse = true;
  s->pulse_at = s->action_at = now;
  s->opened = !s->sensors.door_closed;
}
void locker_controller_init(locker_controller_t *c) {
  memset(c, 0, sizeof(*c));
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    c->slots[i].sensors.door_closed = true;
}
int locker_deposit(locker_controller_t *c, int index, const char *shipment,
                   uint64_t now) {
  if (index < -1 || index >= LOCKER_COUNT || !shipment ||
      !shipment[0] || strlen(shipment) > 48 || any_pulse(c))
    return -1;
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    if (!strcmp(c->slots[i].shipment_id, shipment))
      return -1;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    locker_slot_t *s = &c->slots[i];
    if ((index == -1 || index == (int)i) && s->state == LOCKER_EMPTY && s->sensors.door_closed &&
        !s->sensors.parcel_present) {
      strcpy(s->shipment_id, shipment);
      start(s, LOCKER_DEPOSITING, now);
      return (int)i;
    }
  }
  return -1;
}
int locker_pickup_authorized(locker_controller_t *c, unsigned index, const char *shipment,
                              uint64_t now) {
  if (c->blocked || index >= LOCKER_COUNT || !shipment || !shipment[0])
    return LOCKER_PICKUP_REJECTED;
  if (any_pulse(c))
    return LOCKER_PICKUP_BUSY;
  locker_slot_t *s = &c->slots[index];
  if (s->state != LOCKER_OCCUPIED || !s->sensors.door_closed || !s->sensors.parcel_present ||
      strcmp(s->shipment_id, shipment))
    return LOCKER_PICKUP_REJECTED;
  c->failures = 0;
  start(s, LOCKER_PICKING_UP, now);
  return (int)index;
}
int locker_admin_open(locker_controller_t *c, unsigned index, uint64_t now) {
  if (index >= LOCKER_COUNT || any_pulse(c) || busy(&c->slots[index]))
    return -1;
  start(&c->slots[index], LOCKER_ADMIN_OPEN, now);
  return (int)index;
}
int locker_reset_empty(locker_controller_t *c, unsigned index) {
  if (index >= LOCKER_COUNT)
    return -1;
  locker_slot_t *s = &c->slots[index];
  if (busy(s) || s->pulse || !s->sensors.door_closed || s->sensors.parcel_present)
    return -1;
  memset(s, 0, sizeof(*s));
  s->sensors.door_closed = true;
  return (int)index;
}
void locker_controller_tick(locker_controller_t *c, const locker_config_t *cfg, uint64_t now) {
  if (c->blocked && now - c->blocked_at >= cfg->block_ms) {
    c->blocked = false;
    c->failures = 0;
  }
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    locker_slot_t *s = &c->slots[i];
    if (s->pulse && now - s->pulse_at >= cfg->lock_ms)
      s->pulse = false;
    if (busy(s)) {
      if (!s->sensors.door_closed)
        s->opened = true;
      if (s->opened && s->sensors.door_closed) {
        if (s->state == LOCKER_DEPOSITING && s->sensors.parcel_present) {
          s->state = LOCKER_OCCUPIED;
          s->stored_at = now;
        } else if (s->state == LOCKER_PICKING_UP && !s->sensors.parcel_present) {
          s->state = LOCKER_EMPTY;
          s->shipment_id[0] = 0;
        } else if (s->state == LOCKER_ADMIN_OPEN) {
          s->state = s->sensors.parcel_present ? LOCKER_EXPIRED : LOCKER_EMPTY;
          if (!s->sensors.parcel_present)
            s->shipment_id[0] = 0;
        }
      }
      if (busy(s) && now - s->action_at >= cfg->action_ms)
        s->state = LOCKER_FAULT;
    }
    if ((s->state == LOCKER_EMPTY && (!s->sensors.door_closed || s->sensors.parcel_present)) ||
        ((s->state == LOCKER_OCCUPIED || s->state == LOCKER_EXPIRED) &&
         (!s->sensors.door_closed || !s->sensors.parcel_present))) {
      s->state = LOCKER_FAULT;
    }
  }
}
