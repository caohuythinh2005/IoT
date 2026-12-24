#ifndef LOCKER_APP_H
#define LOCKER_APP_H
#include "locker/controller.h"
#include "ports/hardware.h"
#include "ports/storage.h"
#include "ports/transport.h"
#include "ports/clock.h"
typedef struct locker_app locker_app_t; /* opaque context: no platform state exposed */
typedef enum {
  APP_NOTICE_NONE,
  APP_NOTICE_CODE_LENGTH,
  APP_NOTICE_CODE_REJECTED,
  APP_NOTICE_BUSY,
  APP_NOTICE_NO_SPACE,
  APP_NOTICE_RESET_FAILED,
  APP_NOTICE_SERVER_UNAVAILABLE,
  APP_NOTICE_CLOCK_UNSET,
  APP_NOTICE_NO_PARCEL
} app_notice_t;
typedef struct {
  locker_hardware_t hardware;
  locker_storage_t storage;
  locker_transport_t transport;
  locker_clock_t clock;
} locker_ports_t;
locker_app_t *locker_app_create(const locker_config_t *config, const locker_ports_t *ports);
void locker_app_destroy(locker_app_t *app);
void locker_app_tick(locker_app_t *app);
void locker_app_key(locker_app_t *app, char key);
bool locker_app_healthy(const locker_app_t *app);
const locker_controller_t *locker_app_controller(const locker_app_t *app);
unsigned locker_app_selected(const locker_app_t *app);
unsigned locker_app_input_length(const locker_app_t *app);
/* True while some compartment holds a parcel locked in; only then does the keypad take a code. */
bool locker_app_pickup_available(const locker_app_t *app);
unsigned locker_app_pending_events(const locker_app_t *app);
uint64_t locker_app_block_remaining(const locker_app_t *app);
bool locker_app_demo_enabled(const locker_app_t *app);
app_notice_t locker_app_notice(const locker_app_t *app);
bool locker_app_verifying(const locker_app_t *app);
#endif
