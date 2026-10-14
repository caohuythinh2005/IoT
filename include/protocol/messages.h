#ifndef DEVICE_PROTOCOL_MESSAGES_H
#define DEVICE_PROTOCOL_MESSAGES_H
#include "locker/types.h"
#include "ports/transport.h"

typedef struct {
  uint64_t seq, uptime, timestamp;
  uint32_t boot;
  unsigned slot;
  locker_state_t before, after;
  bool closed, parcel, blocked;
  char type[25], command_id[33], shipment[49];
} edge_event_t;
typedef struct {
  char id[33], result[25];
  unsigned slot;
} edge_result_t;
typedef struct {
  char id[33], op[17], request_id[33], shipment[49];
  unsigned slot;
  uint64_t expires;
} edge_command_t;

/* Explicit wire view: no OTP value or private application state is accessible. */
typedef struct {
  locker_state_t state;
  bool door_closed, parcel_present, lock_active, pickup_ready;
  char shipment_id[49];
} protocol_slot_t;
typedef struct {
  const char *device_id;
  uint64_t uptime, timestamp;
  uint32_t boot;
  bool healthy, blocked;
  unsigned failures, pending, dropped;
  locker_link_status_t link;
  protocol_slot_t slots[LOCKER_COUNT];
} protocol_snapshot_t;
typedef struct {
  char request_id[33], device_id[64], decision[17];
  uint32_t retry_after_ms;
  edge_command_t command;
} access_response_t;
#endif
