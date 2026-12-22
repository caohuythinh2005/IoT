#include "mock.h"
#include "cJSON.h"
#include "panel/display.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
  locker_mock_t mock;
  locker_mock_init(&mock);
  locker_config_t cfg;
  locker_config_defaults(&cfg);
  if (argc == 3 && !strcmp(argv[1], "--state"))
    snprintf(mock.file, sizeof(mock.file), "%s", argv[2]);
  locker_ports_t ports = locker_mock_ports(&mock);
  locker_app_t *app = locker_app_create(&cfg, &ports);
  if (!app)
    return 1;
  locker_app_tick(app);
  char line[2048];
  while (fgets(line, sizeof(line), stdin)) {
    cJSON *r = cJSON_Parse(line);
    if (!r) {
      fputs("Invalid JSON input\n", stderr);
      continue;
    }
    const cJSON *action = cJSON_GetObjectItemCaseSensitive(r, "action");
    const char *op = cJSON_GetStringValue(action);
    if (op && !strcmp(op, "sensor")) {
      cJSON *index = cJSON_GetObjectItemCaseSensitive(r, "locker");
      unsigned i = (unsigned)cJSON_GetNumberValue(index);
      if (i >= 1 && i <= LOCKER_COUNT) {
        cJSON *closed = cJSON_GetObjectItemCaseSensitive(r, "closed"),
              *parcel = cJSON_GetObjectItemCaseSensitive(r, "parcel");
        if (cJSON_IsBool(closed))
          mock.sensors[i - 1].door_closed = cJSON_IsTrue(closed);
        if (cJSON_IsBool(parcel))
          mock.sensors[i - 1].parcel_present = cJSON_IsTrue(parcel);
      }
    } else if (op && !strcmp(op, "key")) {
      const char *k = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(r, "value"));
      if (k && k[0])
        locker_app_key(app, k[0]);
    } else if (op && !strcmp(op, "advance")) {
      double ms = cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(r, "ms"));
      if (ms >= 0 && ms <= 604800000)
        locker_mock_advance(&mock, (uint64_t)ms);
    } else if (op && !strcmp(op,"link")) {
      mock.connected = cJSON_IsTrue(cJSON_GetObjectItem(r,"connected"));
    } else if (op && !strcmp(op, "clock")) {
      double seconds = cJSON_GetNumberValue(cJSON_GetObjectItemCaseSensitive(r, "utc"));
      if (seconds > 0)
        mock.utc = (uint64_t)seconds;
    } else if (op && (!strcmp(op, "command") || !strcmp(op, "ack") || !strcmp(op, "auth_response"))) {
      cJSON *payload = cJSON_GetObjectItemCaseSensitive(r, "payload");
      char *json = cJSON_PrintUnformatted(payload);
      if (json) {
        snprintf(mock.incoming, sizeof(mock.incoming), "%s", json);
        mock.incoming_kind = !strcmp(op,"auth_response") ? LOCKER_RX_AUTH_RESPONSE : !strcmp(op, "command") ? LOCKER_RX_COMMAND : LOCKER_RX_EVENT_ACK;
        cJSON_free(json);
      }
    } else if (op && !strcmp(op, "storage_fail"))
      mock.fail_save = true;
    else if (op && !strcmp(op, "status"))
      locker_mock_advance(&mock, cfg.telemetry_ms);
    locker_app_tick(app);
    char display[PANEL_ROWS][PANEL_COLUMNS + 1];
    panel_render(app, display);
    cJSON *screen = cJSON_CreateObject();
    cJSON_AddStringToObject(screen,"type","panel");
    cJSON *rows = cJSON_AddArrayToObject(screen,"rows");
    for(unsigned i=0;i<PANEL_ROWS;i++) cJSON_AddItemToArray(rows,cJSON_CreateString(display[i]));
    char *screen_json = cJSON_PrintUnformatted(screen);
    if(screen_json) { puts(screen_json); fflush(stdout); }
    cJSON_free(screen_json);cJSON_Delete(screen);
    cJSON_Delete(r);
  }
  locker_app_destroy(app);
  return 0;
}
