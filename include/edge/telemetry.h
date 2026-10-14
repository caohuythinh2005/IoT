#ifndef DEVICE_EDGE_TELEMETRY_H
#define DEVICE_EDGE_TELEMETRY_H
#include "locker/controller.h"
#include "protocol/messages.h"
/* Caller supplies sampled metadata; this fills the per-compartment wire view. */
void edge_telemetry_collect(protocol_snapshot_t *snapshot,
                            const locker_controller_t *controller,
                            const locker_config_t *config);
#endif
