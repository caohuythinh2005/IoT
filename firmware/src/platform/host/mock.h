#ifndef LOCKER_MOCK_H
#define LOCKER_MOCK_H
#include "app/app.h"
typedef struct {
  locker_sensors_t sensors[LOCKER_COUNT];
  bool active[LOCKER_COUNT], quiet, fail_read, fail_save, connected;
  unsigned unlocks[LOCKER_COUNT], writes;
  uint64_t now, utc, deadline[LOCKER_COUNT];
  uint32_t random;
  unsigned char saved[16384];
  size_t saved_size;
  char file[256], incoming[513], last_json[LOCKER_JSON_CAPACITY];
  char access_json[512], ack_json[512];
  unsigned state_sends;
  locker_rx_kind_t incoming_kind;
} locker_mock_t;
void locker_mock_init(locker_mock_t *mock);
locker_ports_t locker_mock_ports(locker_mock_t *mock);
void locker_mock_advance(locker_mock_t *mock, uint64_t ms);
#endif
