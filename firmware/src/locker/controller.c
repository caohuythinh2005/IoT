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
  s->settling = s->unstable = false;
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
  if (s->state != LOCKER_OCCUPIED || !s->sensors.door_closed ||
      strcmp(s->shipment_id, shipment))
    return LOCKER_PICKUP_REJECTED;
  c->failures = 0;
  start(s, LOCKER_PICKING_UP, now);
  return (int)index;
}
int locker_admin_open(locker_controller_t *c, unsigned index, uint64_t now) {
  if (index >= LOCKER_COUNT)
    return -1;
  /* The administrator's order releases the lock whatever the sensors say and whatever is going on
   * in this compartment. Only another compartment's pulse is waited out. */
  locker_slot_t *s = &c->slots[index];
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    if (i != index && c->slots[i].pulse)
      return -1;
  if (!busy(s)) {
    s->prior = s->state;
    start(s, LOCKER_ADMIN_OPEN, now);
    return (int)index;
  }
  /* Taking over an operation: keep what is already known of the door and parcel. */
  if (s->state == LOCKER_DEPOSITING)
    s->prior = LOCKER_EMPTY;
  else if (s->state == LOCKER_PICKING_UP)
    s->prior = LOCKER_OCCUPIED;
  s->state = LOCKER_ADMIN_OPEN;
  s->pulse = true;
  s->pulse_at = s->action_at = now;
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
void locker_controller_observe(locker_controller_t *c, const locker_config_t *cfg, unsigned index,
                               locker_sensors_t reading, uint64_t now) {
  if (index >= LOCKER_COUNT)
    return;
  locker_slot_t *s = &c->slots[index];
  if (reading.door_closed != s->sensors.door_closed) {
    /* The door moving shakes the parcel and the sensor: time the reading afresh. */
    s->settling = reading.door_closed;
    s->unstable = false;
    s->before = s->sensors.parcel_present;
    s->shut_at = s->raw_at = now;
  }
  s->sensors.door_closed = reading.door_closed;
  if (!s->sampled || reading.parcel_present != s->raw) {
    s->sampled = true;
    s->raw = reading.parcel_present;
    s->raw_at = now;
  }
  /* The parcel sensor is ignored while a parcel waits for pickup, and during pickup until the
   * door has been opened and shut again: only then does it show whether something was left. */
  if (s->state == LOCKER_OCCUPIED || s->state == LOCKER_EXPIRED ||
      (s->state == LOCKER_PICKING_UP && (!s->opened || !reading.door_closed))) {
    s->raw_at = now;
    return;
  }
  /* A new value counts only after holding still, so short dropouts and flickers are ignored. */
  uint32_t need = reading.door_closed ? cfg->parcel_shut_ms : cfg->parcel_open_ms;
  /* Shutting the door changed what was seen: a parcel that vanishes, or appears, is suspect. */
  if (s->settling && s->raw != s->before &&
      (s->state == LOCKER_DEPOSITING || s->state == LOCKER_ADMIN_OPEN))
    need += LOCKER_PARCEL_CONFLICT_MS;
  if (s->settling && now - s->shut_at >= LOCKER_PARCEL_UNSTABLE_MS)
    s->unstable = true;
  if (now - s->raw_at < need)
    return;
  s->sensors.parcel_present = s->raw;
  s->settling = s->unstable = false;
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
      /* While settling, the parcel value is still the one seen with the door open. */
      if (s->opened && s->sensors.door_closed && !s->settling) {
        if (s->state == LOCKER_DEPOSITING && s->sensors.parcel_present) {
          s->state = LOCKER_OCCUPIED;
          s->stored_at = now;
        } else if (s->state == LOCKER_PICKING_UP && !s->sensors.parcel_present) {
          s->state = LOCKER_EMPTY;
          s->shipment_id[0] = 0;
        } else if (s->state == LOCKER_ADMIN_OPEN && !s->pulse) { /* can still be pulled open */
          s->state = s->sensors.parcel_present ? LOCKER_EXPIRED : LOCKER_EMPTY;
          if (!s->sensors.parcel_present)
            s->shipment_id[0] = 0;
        }
      }
      if (busy(s) && now - s->action_at >= cfg->action_ms) {
        if (s->state == LOCKER_ADMIN_OPEN && !s->opened) {
          /* The door never moved, so nothing changed inside. */
          s->state = s->prior;
          if (s->state == LOCKER_OCCUPIED || s->state == LOCKER_EXPIRED)
            s->sensors.parcel_present = true;
        } else {
          s->state = LOCKER_FAULT;
        }
      }
      /* Shut and still not done (never opened, nothing put in, or something left behind): keep
       * releasing the lock. In pulses, because the solenoid is not rated to stay energised. */
      if ((s->state == LOCKER_DEPOSITING || s->state == LOCKER_PICKING_UP) &&
          s->sensors.door_closed && !s->settling && !any_pulse(c) &&
          now - s->pulse_at >= cfg->reopen_ms) {
        s->pulse = true;
        s->pulse_at = now;
      }
    }
    if ((s->state == LOCKER_EMPTY && (!s->sensors.door_closed || s->sensors.parcel_present)) ||
        ((s->state == LOCKER_OCCUPIED || s->state == LOCKER_EXPIRED) && !s->sensors.door_closed)) {
      s->state = LOCKER_FAULT;
    }
  }
}
