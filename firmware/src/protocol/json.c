#include "protocol/codec.h"
#include "cJSON.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
static int output(cJSON *root, char *out, size_t size) {
  if (!root)
    return -1;
  int ok = cJSON_PrintPreallocated(root, out, (int)size, 0);
  cJSON_Delete(root);
  return ok ? 0 : -1;
}
static cJSON *base(const char *device_id, const char *type) {
  cJSON *r = cJSON_CreateObject();
  if (!r)
    return NULL;
  cJSON_AddNumberToObject(r, "schema_version", 4);
  cJSON_AddStringToObject(r, "type", type);
  cJSON_AddStringToObject(r, "device_id", device_id);
  return r;
}
static void stamp(cJSON *r, uint64_t timestamp, uint64_t uptime) {
  if (timestamp)
    cJSON_AddNumberToObject(r, "timestamp", (double)timestamp);
  else
    cJSON_AddNullToObject(r, "timestamp");
  cJSON_AddNumberToObject(r, "uptime_ms", (double)uptime);
}
int edge_json_snapshot(const protocol_snapshot_t *a, char *out, size_t size) {
  cJSON *r = base(a->device_id, "telemetry");
  if (!r)
    return -1;
  uint64_t now = a->uptime;
  stamp(r, a->timestamp, now);
  cJSON_AddStringToObject(r, "firmware", "4.0.0");
  cJSON_AddNumberToObject(r, "boot_id", a->boot);
  cJSON_AddBoolToObject(r, "healthy", a->healthy);
  locker_link_status_t link = a->link;
  cJSON *net = cJSON_AddObjectToObject(r, "network");
  cJSON_AddBoolToObject(net, "configured", link.configured);
  cJSON_AddBoolToObject(net, "wifi", link.wifi);
  cJSON_AddBoolToObject(net, "mqtt", link.connected);
  cJSON_AddNumberToObject(net, "rssi_dbm", link.rssi);
  cJSON_AddNumberToObject(net, "reconnects", link.reconnects);
  cJSON_AddNumberToObject(net, "dropped_messages", link.dropped);
  cJSON *security = cJSON_AddObjectToObject(r, "security");
  cJSON_AddBoolToObject(security, "keypad_blocked", a->blocked);
  cJSON_AddNumberToObject(security, "failed_attempts", a->failures);
  cJSON_AddNumberToObject(r, "pending_events", a->pending);
  cJSON_AddNumberToObject(r, "dropped_events", a->dropped);
  cJSON *slots = cJSON_AddArrayToObject(r, "lockers");
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    const protocol_slot_t *s = &a->slots[i];
    cJSON *item = cJSON_CreateObject();
    cJSON_AddItemToArray(slots, item);
    cJSON_AddNumberToObject(item, "id", i + 1);
    cJSON_AddStringToObject(item, "state", locker_state_name(s->state));
    cJSON_AddBoolToObject(item, "door_closed", s->door_closed);
    cJSON_AddBoolToObject(item, "parcel_present", s->parcel_present);
    cJSON_AddBoolToObject(item, "lock_command_active", s->lock_active);
    cJSON_AddBoolToObject(item, "pickup_ready", s->pickup_ready);
    cJSON_AddStringToObject(item, "shipment_id", s->shipment_id);
  }
  return output(r, out, size);
}
int edge_json_event(const char *device_id, const edge_event_t *e, char *out, size_t size) {
  cJSON *r = base(device_id, "event");
  if (!r)
    return -1;
  char id[96];
  snprintf(id, sizeof(id), "%s:%llu", device_id, (unsigned long long)e->seq);
  cJSON_AddStringToObject(r, "event_id", id);
  cJSON_AddNumberToObject(r, "boot_id", e->boot);
  stamp(r, e->timestamp, e->uptime);
  cJSON_AddStringToObject(r, "event", e->type);
  cJSON_AddNumberToObject(r, "locker", e->slot);
  cJSON_AddStringToObject(r, "from", locker_state_name(e->before));
  cJSON_AddStringToObject(r, "to", locker_state_name(e->after));
  cJSON_AddBoolToObject(r, "door_closed", e->closed);
  cJSON_AddBoolToObject(r, "parcel_present", e->parcel);
  cJSON_AddBoolToObject(r, "keypad_blocked", e->blocked);
  cJSON_AddStringToObject(r, "command_id", e->command_id);
  cJSON_AddStringToObject(r, "shipment_id", e->shipment);
  return output(r, out, size);
}
int edge_json_result(const edge_result_t *e, const char *device_id, bool replay, char *out,
                     size_t size) {
  cJSON *r = base(device_id, "command_result");
  if (!r)
    return -1;
  cJSON_AddStringToObject(r, "id", e->id);
  cJSON_AddStringToObject(r, "result", e->result);
  cJSON_AddNumberToObject(r, "locker", e->slot);
  cJSON_AddBoolToObject(r, "replay", replay);
  return output(r, out, size);
}
static bool text(const cJSON *r, const char *key, char *out, size_t size) {
  const cJSON *v = cJSON_GetObjectItemCaseSensitive(r, key);
  if (!cJSON_IsString(v) || !v->valuestring || !v->valuestring[0] || strlen(v->valuestring) >= size)
    return false;
  for (const char *p = v->valuestring; *p; p++)
    if ((unsigned char)*p < 32)
      return false;
  strcpy(out, v->valuestring);
  return true;
}
static bool number(const cJSON *r, const char *key, double min, double max, double *value) {
  const cJSON *v = cJSON_GetObjectItemCaseSensitive(r, key);
  if (!cJSON_IsNumber(v) || !isfinite(v->valuedouble) || floor(v->valuedouble) != v->valuedouble ||
      v->valuedouble < min || v->valuedouble > max)
    return false;
  *value = v->valuedouble;
  return true;
}
static cJSON *parse(const char *json) {
  if (!json || strlen(json) > 512)
    return NULL;
  /* cJSON represents strings as C strings: reject JSON escaped NUL before parsing. */
  if (strstr(json, "\\u0000"))
    return NULL;
  return cJSON_ParseWithOpts(json, NULL, true);
}
int edge_json_command(const char *json, edge_command_t *cmd) {
  memset(cmd, 0, sizeof(*cmd));
  cJSON *r = parse(json);
  if (!r)
    return -1;
  double slot = 0, expires = 0;
  bool ok = cJSON_IsObject(r) && text(r, "id", cmd->id, sizeof(cmd->id)) &&
            text(r, "op", cmd->op, sizeof(cmd->op)) &&
            number(r, "locker", 0, LOCKER_COUNT, &slot) &&
            number(r, "expires_at", 1, 4294967295.0, &expires);
  cmd->slot = (unsigned)slot;
  cmd->expires = (uint64_t)expires;
  if (ok && !strcmp(cmd->op, "deposit"))
    ok = text(r, "shipment_id", cmd->shipment, sizeof(cmd->shipment));
  else if (ok && !strcmp(cmd->op, "pickup"))
    ok = cmd->slot >= 1 && text(r, "shipment_id", cmd->shipment, sizeof(cmd->shipment)) &&
         text(r, "request_id", cmd->request_id, sizeof(cmd->request_id));
  else if (ok && (!strcmp(cmd->op, "admin_open") || !strcmp(cmd->op, "reset_empty")))
    ok = cmd->slot >= 1;
  else
    ok = false;
  cJSON_Delete(r);
  return ok ? 0 : -1;
}
int edge_json_ack(const char *json, const char *device, uint64_t *seq) {
  cJSON *r = parse(json);
  if (!r)
    return -1;
  char id[96] = {0};
  bool ok = text(r, "event_id", id, sizeof(id));
  size_t prefix = strlen(device);
  if (ok)
    ok = strlen(id) > prefix + 1 && !strncmp(id, device, prefix) && id[prefix] == ':';
  if (ok) {
    for (char *p = id + prefix + 1; *p; p++)
      if (*p < '0' || *p > '9')
        ok = false;
  }
  if (ok) {
    *seq = strtoull(id + prefix + 1, NULL, 10);
    char canonical[96];
    snprintf(canonical, sizeof(canonical), "%s:%llu", device, (unsigned long long)*seq);
    ok = *seq > 0 && !strcmp(id, canonical);
  }
  cJSON_Delete(r);
  return ok ? 0 : -1;
}

int access_json_request(const char *device, const char *id, const char *operation,
                        const char *code, uint64_t expires, char *out, size_t size) {
  cJSON *r = base(device, "access_request");
  if (!r) return -1;
  cJSON_AddStringToObject(r, "request_id", id);
  cJSON_AddStringToObject(r, "operation", operation);
  cJSON_AddNumberToObject(r, "expires_at", (double)expires);
  if (!strcmp(operation, "pickup")) cJSON_AddStringToObject(r, "code", code);
  return output(r, out, size);
}
int access_json_response(const char *json, access_response_t *response) {
  memset(response, 0, sizeof(*response));
  cJSON *r = parse(json);
  if (!r) return -1;
  char type[24]; double schema = 0, retry = 0;
  bool ok = cJSON_IsObject(r) && number(r,"schema_version",4,4,&schema) &&
    text(r,"type",type,sizeof(type)) && !strcmp(type,"access_response") &&
    text(r,"request_id",response->request_id,sizeof(response->request_id)) &&
    text(r,"device_id",response->device_id,sizeof(response->device_id)) &&
    text(r,"decision",response->decision,sizeof(response->decision));
  if (ok && !strcmp(response->decision,"granted"))
    ok = edge_json_command(json, &response->command) == 0 &&
         (!strcmp(response->command.op,"pickup") || !strcmp(response->command.op,"deposit"));
  else if (ok && !strcmp(response->decision,"locked")) {
    ok = number(r,"retry_after_ms",1000,600000,&retry);
    response->retry_after_ms = (uint32_t)retry;
  } else if (ok)
    ok = !strcmp(response->decision,"denied") || !strcmp(response->decision,"unavailable") || !strcmp(response->decision,"full");
  cJSON_Delete(r);
  return ok ? 0 : -1;
}
