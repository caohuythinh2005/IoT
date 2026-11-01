#include "edge/telemetry.h"
#include <string.h>
void edge_telemetry_collect(protocol_snapshot_t *snapshot,
                            const locker_controller_t *controller,
                            const locker_config_t *config) {
  (void)config;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    const locker_slot_t *s = &controller->slots[i];
    protocol_slot_t *out = &snapshot->slots[i];
    out->state = s->state;
    out->door_closed = s->sensors.door_closed;
    out->parcel_present = s->sensors.parcel_present;
    out->lock_active = s->pulse && snapshot->healthy;
    out->pickup_ready = s->state == LOCKER_OCCUPIED && !s->pulse && snapshot->healthy;
    memcpy(out->shipment_id, s->shipment_id, sizeof(out->shipment_id));
  }
}
