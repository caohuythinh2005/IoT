#include "panel/display.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static void row(char *out, const char *format, ...) {
  va_list args;
  va_start(args, format);
  vsnprintf(out, PANEL_COLUMNS + 1, format, args);
  va_end(args);
}

void panel_render(const locker_app_t *app, char lines[PANEL_ROWS][PANEL_COLUMNS + 1]) {
  memset(lines, 0, PANEL_ROWS * (PANEL_COLUMNS + 1));
  if (!app)
    return;
  const locker_controller_t *c = locker_app_controller(app);
  unsigned selected = locker_app_selected(app);
  const locker_slot_t *slot = &c->slots[selected];
  bool demo = locker_app_demo_enabled(app);
  row(lines[0], "LOCKER %u/%u", selected + 1, (unsigned)LOCKER_COUNT);
  if (!locker_app_healthy(app)) {
    row(lines[1], "DEVICE ERROR");
    row(lines[2], "Outputs disabled");
    row(lines[3], "Contact support");
    return;
  }
  if (c->blocked) {
    row(lines[1], "KEYPAD LOCKED");
    row(lines[2], "Retry in %llu sec",
        (unsigned long long)((locker_app_block_remaining(app) + 999) / 1000));
    row(lines[3], "Too many attempts");
    return;
  }
  app_notice_t notice = locker_app_notice(app);
  if (notice == APP_NOTICE_NO_PARCEL) {
    row(lines[1], "No parcel to collect");
    row(lines[3], "B:Next locker");
    return;
  }
  if (notice != APP_NOTICE_NONE) {
    const char *message = "Please try again";
    switch (notice) {
    case APP_NOTICE_CODE_LENGTH: message = "Enter all 6 digits"; break;
    case APP_NOTICE_CODE_REJECTED: message = "Code not accepted"; break;
    case APP_NOTICE_NO_SPACE: message = "No locker available"; break;
    case APP_NOTICE_RESET_FAILED: message = "Cannot reset locker"; break;
    case APP_NOTICE_SERVER_UNAVAILABLE: message = "Server unavailable"; break;
    case APP_NOTICE_CLOCK_UNSET: message = "Clock syncing"; break;
    case APP_NOTICE_BUSY: message = "Locker is busy"; break;
    default: break;
    }
    row(lines[1], "%s", message);
    if (notice == APP_NOTICE_BUSY)
      row(lines[2], locker_app_input_length(app) == 6 ? "Wait; press # again" : "Wait, then retry");
    else
      row(lines[2], notice == APP_NOTICE_RESET_FAILED ? "Close door; no item" : "Check and retry");
    row(lines[3], "B:Next *:Clear");
    return;
  }
  if (locker_app_verifying(app)) {
    row(lines[1], "Verifying..."); row(lines[2], "Contacting server"); row(lines[3], "Please wait..."); return;
  }
  unsigned length = locker_app_input_length(app);
  if (length) {
    char code[7] = "______";
    memset(code, '*', length);
    row(lines[1], "Code: %s (%u/6)", code, length);
    row(lines[2], "#:Confirm *:Clear");
    row(lines[3], "Enter pickup code");
    return;
  }
  switch (slot->state) {
  case LOCKER_EMPTY:
    row(lines[1], "Available");
    row(lines[2], demo ? "A:Send  B:Next" : "B:Next locker");
    row(lines[3], locker_app_pickup_available(app) ? "Pickup: type code" : "");
    break;
  case LOCKER_DEPOSITING:
  case LOCKER_PICKING_UP:
  case LOCKER_ADMIN_OPEN:
    /* Shut and waiting on the user: the lock keeps releasing in pulses. */
    bool relock = slot->state != LOCKER_ADMIN_OPEN && slot->sensors.door_closed && !slot->settling;
    if (slot->sensors.door_closed)
      row(lines[1], !slot->opened                    ? "1. Open the door"
                    : slot->unstable                 ? "Item sensor unsure"
                    : slot->settling && slot->state != LOCKER_PICKING_UP &&
                              slot->raw != slot->before ? "Check item"
                    : slot->settling                 ? "Checking item..."
                    : slot->state == LOCKER_DEPOSITING ? "No item detected"
                                                       : "Parcel left inside");
    else if (slot->state == LOCKER_DEPOSITING && !slot->sensors.parcel_present)
      row(lines[1], "2. Place parcel");
    else if (slot->state == LOCKER_PICKING_UP)
      row(lines[1], "2. Take your parcel");
    else
      row(lines[1], "3. Close the door");
    /* The parcel sensor is ignored while a parcel is being collected. */
    if (slot->state == LOCKER_PICKING_UP && !slot->sensors.door_closed)
      row(lines[2], "Then close door");
    else
      row(lines[2], "Door:%s Item:%s", slot->sensors.door_closed ? "SHUT" : "OPEN",
          slot->sensors.parcel_present ? "YES" : "NO");
    row(lines[3], slot->state == LOCKER_ADMIN_OPEN ? "Service access"
                  : !relock                        ? "Follow steps above"
                  : slot->pulse                    ? "Unlocked: open door"
                                                   : "Wait for unlock");
    break;
  case LOCKER_OCCUPIED:
    if (slot->pulse) {
      row(lines[1], "Finishing lock pulse");
      row(lines[2], "Please wait...");
      row(lines[3], "Pickup ready shortly");
      break;
    }
    row(lines[1], "Ready for pickup");
    row(lines[2], "Enter 6-digit code");
    row(lines[3], "#:Confirm *:Clear");
    break;
  case LOCKER_EXPIRED:
    row(lines[1], "Pickup code expired");
    row(lines[2], "Contact support");
    row(lines[3], demo ? "C:Service B:Next" : "B:Next locker");
    break;
  default:
    row(lines[1], "Locker needs service");
    row(lines[2], "Contact support");
    row(lines[3], demo ? "C:Open D:Reset" : "B:Next locker");
    break;
  }
}
