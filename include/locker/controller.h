#ifndef LOCKER_CONTROLLER_H
#define LOCKER_CONTROLLER_H
#include "config/device_config.h"
typedef struct {
  locker_slot_t slots[LOCKER_COUNT];
  bool blocked;
  unsigned failures;
  uint64_t blocked_at;
} locker_controller_t;
void locker_controller_init(locker_controller_t *controller);
void locker_controller_tick(locker_controller_t *controller, const locker_config_t *config,
                            uint64_t now);
int locker_deposit(locker_controller_t *controller, int index,
                   const char *shipment_id, uint64_t now);
enum { LOCKER_PICKUP_REJECTED = -1, LOCKER_PICKUP_BUSY = -2 };
/* Called only after matching a live server grant. Never compares pickup codes. */
int locker_pickup_authorized(locker_controller_t *controller, unsigned index, const char *shipment_id,
                  uint64_t now);
int locker_admin_open(locker_controller_t *controller, unsigned index, uint64_t now);
int locker_reset_empty(locker_controller_t *controller, unsigned index);
#endif