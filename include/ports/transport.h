#ifndef LOCKER_TRANSPORT_H
#define LOCKER_TRANSPORT_H
#include "locker/types.h"
typedef enum { LOCKER_RX_COMMAND, LOCKER_RX_EVENT_ACK, LOCKER_RX_AUTH_RESPONSE } locker_rx_kind_t;
typedef struct {
  bool configured, wifi, connected;
  int rssi;
  uint32_t reconnects, dropped;
} locker_link_status_t;
typedef struct {
  void *context;
  /* Nonblocking. send success only means queued, NOT confirmed by server. */
  int (*send)(void *context, const char *topic, const char *payload, bool retain);
  int (*receive)(void *context, locker_rx_kind_t *kind, char *payload, size_t size);
  locker_link_status_t (*status)(void *context);
} locker_transport_t;
#endif
