#ifndef DEVICE_APP_INTERNAL_H
#define DEVICE_APP_INTERNAL_H
#include "app/app.h"
#include "edge/outbox.h"
#include "protocol/codec.h"
#include "edge/telemetry.h"

struct locker_app {
  locker_config_t config;
  locker_ports_t ports;
  locker_controller_t controller;
  edge_saved_t saved;
  bool healthy, dirty, armed[LOCKER_COUNT], alarm_started, online;
  unsigned selected, input_length;
  uint64_t last_telemetry, last_event, reminded_at;
  app_notice_t notice;
  uint64_t notice_at;
  char input[7], json[LOCKER_JSON_CAPACITY];
  bool verifying;
  uint32_t request_counter;
  uint64_t request_at, request_sent;
  char request_id[33], request_operation[8], request_json[512];
};
#endif
