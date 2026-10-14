#ifndef DEVICE_EDGE_OUTBOX_H
#define DEVICE_EDGE_OUTBOX_H
#include "protocol/messages.h"

typedef struct {
  uint32_t magic, version, checksum, boot;
  uint64_t next_seq;
  locker_state_t states[LOCKER_COUNT];
  char shipment[LOCKER_COUNT][49];
  bool blocked;
  unsigned failures, head, count, dropped, next_result;
  edge_event_t events[LOCKER_EVENT_CAPACITY];
  edge_result_t results[16];
} edge_saved_t;
#endif
