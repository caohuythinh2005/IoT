#include "internal.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#define SAVED_MAGIC 0x4c434534u
static uint64_t now(const locker_app_t *a) {
  return a->ports.clock.monotonic_ms(a->ports.clock.context);
}
static void send_json(locker_app_t *a, const char *suffix, bool retained) {
  char topic[128];
  snprintf(topic, sizeof(topic), "locker/%s/%s", a->config.device_id, suffix);
  a->ports.transport.send(a->ports.transport.context, topic, a->json, retained);
}
static uint32_t checksum(edge_saved_t *s) {
  uint32_t hash = 2166136261u, old = s->checksum;
  s->checksum = 0;
  const unsigned char *p = (const unsigned char *)s;
  for (size_t i = 0; i < sizeof(*s); i++) {
    hash ^= p[i];
    hash *= 16777619u;
  }
  s->checksum = old;
  return hash;
}
static void fail(locker_app_t *a) {
  a->healthy = false;
  a->ports.hardware.all_off(a->ports.hardware.context);
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    a->controller.slots[i].state = LOCKER_FAULT;
    a->controller.slots[i].pulse = false;
  }
}
static bool commit(locker_app_t *a) {
  if (!a->healthy)
    return false;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    a->saved.states[i] = a->controller.slots[i].state;
    strcpy(a->saved.shipment[i], a->controller.slots[i].shipment_id);
  }
  a->saved.blocked = a->controller.blocked;
  a->saved.failures = a->controller.failures;
  a->saved.checksum = checksum(&a->saved);
  if (a->ports.storage.save(a->ports.storage.context, &a->saved, sizeof(a->saved)) < 0) {
    fail(a);
    return false;
  }
  a->dirty = false;
  return true;
}
static void event(locker_app_t *a, const char *type, unsigned slot, locker_state_t before,
                  const char *id, const char *shipment) {
  if (a->saved.count == LOCKER_EVENT_CAPACITY) {
    a->saved.head = (a->saved.head + 1) % LOCKER_EVENT_CAPACITY;
    a->saved.count--;
    a->saved.dropped++;
  }
  unsigned index = (a->saved.head + a->saved.count) % LOCKER_EVENT_CAPACITY;
  edge_event_t *e = &a->saved.events[index];
  memset(e, 0, sizeof(*e));
  e->seq = a->saved.next_seq++;
  e->boot = a->saved.boot;
  e->uptime = now(a);
  e->timestamp = a->ports.clock.utc_seconds(a->ports.clock.context);
  e->slot = slot;
  e->before = before;
  e->blocked = a->controller.blocked;
  snprintf(e->type, sizeof(e->type), "%s", type);
  snprintf(e->command_id, sizeof(e->command_id), "%s", id ? id : "");
  if (slot) {
    const locker_slot_t *s = &a->controller.slots[slot - 1];
    e->after = s->state;
    e->closed = s->sensors.door_closed;
    e->parcel = s->sensors.parcel_present;
  }
  snprintf(e->shipment, sizeof(e->shipment), "%s", shipment ? shipment : "");
  a->saved.count++;
  a->dirty = true;
}
static bool changes(locker_app_t *a, const locker_controller_t *before, const char *id) {
  bool changed = false;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    const locker_slot_t *s = &a->controller.slots[i], *old = &before->slots[i];
    const char *shipment = s->shipment_id[0] ? s->shipment_id : old->shipment_id;
    if (s->state != old->state) {
      event(a, "state_changed", i + 1, old->state, id, shipment);
      changed = true;
    } else if (s->sensors.door_closed != old->sensors.door_closed ||
               s->sensors.parcel_present != old->sensors.parcel_present) {
      event(a, "sensor_changed", i + 1, s->state, id, shipment);
      changed = true;
    }
    if (s->pulse != old->pulse) {
      event(a, s->pulse ? "unlock_requested" : "unlock_pulse_ended", i + 1, s->state, id, shipment);
      changed = true;
    }
  }
  if (a->controller.blocked != before->blocked) {
    event(a, a->controller.blocked ? "keypad_blocked" : "keypad_unblocked", 0, LOCKER_EMPTY, id,
          "");
    changed = true;
  } else if (a->controller.failures > before->failures) {
    event(a, "otp_rejected", 0, LOCKER_EMPTY, id, "");
    changed = true;
  }
  return changed;
}
/* Whether something the telemetry reports has changed. The controller also holds timers that move
 * on every tick, so comparing it as a whole would publish the state continuously. */
static bool reportable_change(const locker_controller_t *now, const locker_controller_t *before) {
  if (now->blocked != before->blocked || now->failures != before->failures)
    return true;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    const locker_slot_t *s = &now->slots[i], *old = &before->slots[i];
    if (s->state != old->state || s->pulse != old->pulse || s->unstable != old->unstable ||
        s->sensors.door_closed != old->sensors.door_closed ||
        s->sensors.parcel_present != old->sensors.parcel_present ||
        strcmp(s->shipment_id, old->shipment_id))
      return true;
  }
  return false;
}
#define REMIND_AFTER_MS 60000 /* door left open during an operation */
#define REMIND_EVERY_MS 10000
/* Buzzer warnings: a door forced open on a stored parcel, and a door left open. */
static void warnings(locker_app_t *a, const locker_controller_t *before, uint64_t t) {
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    const locker_slot_t *s = &a->controller.slots[i];
    locker_state_t was = before->slots[i].state;
    if ((was == LOCKER_OCCUPIED || was == LOCKER_EXPIRED) && s->state == LOCKER_FAULT &&
        !s->sensors.door_closed)
      a->ports.hardware.alarm(a->ports.hardware.context, a->config.alarm_ms);
    if (s->unstable && !before->slots[i].unstable) /* tell the administrator */
      event(a, "sensor_unstable", i + 1, s->state, "", s->shipment_id);
    bool busy = s->state == LOCKER_DEPOSITING || s->state == LOCKER_PICKING_UP ||
                s->state == LOCKER_ADMIN_OPEN;
    if (busy && !s->sensors.door_closed && t - s->action_at >= REMIND_AFTER_MS &&
        t - a->reminded_at >= REMIND_EVERY_MS) {
      a->ports.hardware.alarm(a->ports.hardware.context, 1000);
      a->reminded_at = t;
    }
  }
}
static void outputs(locker_app_t *a) {
  if (!a->healthy) {
    a->ports.hardware.all_off(a->ports.hardware.context);
    return;
  }
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    locker_slot_t *s = &a->controller.slots[i];
    if (s->pulse && !a->armed[i]) {
      if (a->ports.hardware.unlock(a->ports.hardware.context, i, a->config.lock_ms) < 0) {
        fail(a);
        return;
      }
      a->armed[i] = true;
    }
    if (!s->pulse)
      a->armed[i] = false;
    a->ports.hardware.status(a->ports.hardware.context, i, s->state);
  }
  if (a->controller.blocked && !a->alarm_started) {
    a->ports.hardware.alarm(a->ports.hardware.context, a->config.alarm_ms);
    a->alarm_started = true;
  }
  if (!a->controller.blocked)
    a->alarm_started = false;
}
static bool valid_saved(edge_saved_t *s) {
  if (!((s->magic == SAVED_MAGIC && s->version == 4) ||
        (s->magic == 0x4c434533u && s->version == 3)) || s->checksum != checksum(s) ||
      s->head >= LOCKER_EVENT_CAPACITY || s->count > LOCKER_EVENT_CAPACITY ||
      s->next_result >= 16 || !s->next_seq || s->failures > 10)
    return false;
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    if ((unsigned)s->states[i] > LOCKER_FAULT || !memchr(s->shipment[i], 0, 49))
      return false;
  for (unsigned i = 0; i < 16; i++)
    if (!memchr(s->results[i].id, 0, 33) || !memchr(s->results[i].result, 0, 25) ||
        s->results[i].slot > LOCKER_COUNT)
      return false;
  uint64_t prev = 0;
  for (unsigned i = 0; i < s->count; i++) {
    edge_event_t *e = &s->events[(s->head + i) % LOCKER_EVENT_CAPACITY];
    if (e->seq <= prev || e->seq >= s->next_seq || e->slot > LOCKER_COUNT ||
        !memchr(e->type, 0, 25) || !memchr(e->command_id, 0, 33) || !memchr(e->shipment, 0, 49))
      return false;
    prev = e->seq;
  }
  return true;
}
locker_app_t *locker_app_create(const locker_config_t *cfg, const locker_ports_t *p) {
  if (!locker_config_validate(cfg) || !p || !p->hardware.read || !p->hardware.unlock ||
      !p->hardware.status || !p->hardware.alarm || !p->hardware.all_off || !p->clock.monotonic_ms ||
      !p->clock.utc_seconds || !p->clock.random_u32 || !p->storage.load || !p->storage.save ||
      !p->transport.send || !p->transport.receive || !p->transport.status)
    return NULL;
  locker_app_t *a = calloc(1, sizeof(*a));
  if (!a)
    return NULL;
  a->config = *cfg;
  a->ports = *p;
  a->healthy = true;
  locker_controller_init(&a->controller);
  p->hardware.all_off(p->hardware.context);
  int loaded = p->storage.load(p->storage.context, &a->saved, sizeof(a->saved));
  if (loaded < 0 || loaded > 1 || (loaded == 0 && !valid_saved(&a->saved))) {
    fail(a);
    return a;
  }
  if (loaded == 1) {
    memset(&a->saved, 0, sizeof(a->saved));
    a->saved.magic = SAVED_MAGIC;
    a->saved.version = 4;
    a->saved.next_seq = 1;
  }
  bool legacy = a->saved.version == 3;
  a->saved.magic = SAVED_MAGIC; a->saved.version = 4;
  a->saved.boot++;
  for (unsigned i = 0; i < LOCKER_COUNT; i++) {
    locker_slot_t *s = &a->controller.slots[i];
    locker_state_t prior = a->saved.states[i];
    s->state = prior == LOCKER_EXPIRED ? LOCKER_EXPIRED
               : prior == LOCKER_OCCUPIED ? (legacy ? LOCKER_EXPIRED : LOCKER_OCCUPIED)
               : prior == LOCKER_EMPTY                               ? LOCKER_EMPTY
                                                                     : LOCKER_FAULT;
    strcpy(s->shipment_id, a->saved.shipment[i]);
    locker_sensors_t reading;
    if (p->hardware.read(p->hardware.context, i, &reading) < 0) {
      fail(a);
      return a;
    }
    /* A stored parcel is assumed present until the sensor misses it repeatedly. */
    s->sensors.parcel_present = s->state == LOCKER_OCCUPIED || s->state == LOCKER_EXPIRED;
    locker_controller_observe(&a->controller, cfg, i, reading, now(a));
  }
  a->controller.blocked = a->saved.blocked;
  a->controller.failures = a->saved.failures;
  a->controller.blocked_at = now(a);
  locker_controller_tick(&a->controller, cfg, now(a));
  event(a, "device_boot", 0, LOCKER_EMPTY, "", "");
  commit(a);
  a->last_telemetry = now(a) - cfg->telemetry_ms;
  a->last_event = now(a) - cfg->event_retry_ms;
  return a;
}
void locker_app_destroy(locker_app_t *a) {
  if (a) {
    a->ports.hardware.all_off(a->ports.hardware.context);
    memset(a, 0, sizeof(*a));
    free(a);
  }
}
static void reply(locker_app_t *a, const edge_result_t *r, bool replay) {
  if (!edge_json_result(r, a->config.device_id, replay, a->json, sizeof(a->json)))
    send_json(a, "ack", false);
}
static void command(locker_app_t *a, const char *json, bool authorized) {
  edge_command_t cmd;
  edge_result_t result = {0};
  if (edge_json_command(json, &cmd) < 0) {
    snprintf(result.id, sizeof(result.id), "%s", cmd.id);
    strcpy(result.result, "invalid_command");
    reply(a, &result, false);
    return;
  }
  if (!authorized && !strcmp(cmd.op, "pickup")) {
    strcpy(result.id, cmd.id); strcpy(result.result, "authorization_required");
    reply(a, &result, false); return;
  }
  if (!a->healthy) {
    strcpy(result.id, cmd.id);
    strcpy(result.result, "device_error");
    reply(a, &result, false);
    return; /* Never inspect a dedup cache rejected by storage validation. */
  }
  for (unsigned i = 0; i < 16; i++)
    if (!strcmp(a->saved.results[i].id, cmd.id)) {
      reply(a, &a->saved.results[i], true);
      return;
    }
  strcpy(result.id, cmd.id);
  uint64_t wall = a->ports.clock.utc_seconds(a->ports.clock.context);
  int target = -1;
  if (!a->healthy)
    strcpy(result.result, "device_error");
  else if (!wall || cmd.expires <= wall || cmd.expires - wall > 30)
    strcpy(result.result, "stale_or_clock_unset");
  else {
    locker_controller_t before = a->controller;
    if (!strcmp(cmd.op, "deposit"))
      target = locker_deposit(&a->controller, (int)cmd.slot - 1, cmd.shipment, now(a));
    else if (!strcmp(cmd.op, "pickup")) {
      if (authorized) target = locker_pickup_authorized(&a->controller, cmd.slot - 1, cmd.shipment, now(a));
    } else if (!strcmp(cmd.op, "admin_open")) {
      target = locker_admin_open(&a->controller, cmd.slot - 1, now(a));
      if (target >= 0)
        a->armed[target] = false; /* drive the lock again, even in the middle of a pulse */
    } else
      target = locker_reset_empty(&a->controller, cmd.slot - 1);
    strcpy(result.result, target < 0 ? "rejected" : "accepted");
    result.slot = target < 0 ? 0 : (unsigned)target + 1;
    if (target >= 0)
      a->selected = (unsigned)target;
    changes(a, &before, cmd.id);
  }
  if (a->healthy) {
    a->saved.results[a->saved.next_result] = result;
    a->saved.next_result = (a->saved.next_result + 1) % 16;
    event(a, "command_processed", result.slot, LOCKER_EMPTY, cmd.id,
          result.slot ? a->controller.slots[result.slot - 1].shipment_id : "");
    if (!commit(a)) {
      strcpy(result.result, "storage_error");
      result.slot = 0;
    }
  }
  outputs(a);
  reply(a, &result, false);
}
static void clear_access(locker_app_t *a) {
  a->verifying = false;
  memset(a->request_json, 0, sizeof(a->request_json));
}
static void begin_access(locker_app_t *a, const char *operation, const char *code) {
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    if (a->controller.slots[i].pulse) { a->notice = APP_NOTICE_BUSY; return; }
  locker_link_status_t link = a->ports.transport.status(a->ports.transport.context);
  if (!link.connected) { a->notice = APP_NOTICE_SERVER_UNAVAILABLE; return; }
  uint64_t wall = a->ports.clock.utc_seconds(a->ports.clock.context);
  if (!wall) { a->notice = APP_NOTICE_CLOCK_UNSET; return; }
  snprintf(a->request_id, sizeof(a->request_id), "%08lx%08lx%08lx%08lx",
    (unsigned long)a->saved.boot, (unsigned long)++a->request_counter,
    (unsigned long)a->ports.clock.random_u32(a->ports.clock.context),
    (unsigned long)a->ports.clock.random_u32(a->ports.clock.context));
  if (access_json_request(a->config.device_id, a->request_id, operation, code,
      wall + a->config.request_timeout_ms / 1000, a->request_json, sizeof(a->request_json))) {
    a->notice = APP_NOTICE_SERVER_UNAVAILABLE; return;
  }
  strcpy(a->request_operation, operation);
  a->request_at = a->request_sent = now(a);
  a->verifying = true;
  a->input_length = 0;
  memset(a->input, 0, sizeof(a->input));
  char topic[128]; snprintf(topic, sizeof(topic), "locker/%s/auth_request", a->config.device_id);
  if (a->ports.transport.send(a->ports.transport.context, topic, a->request_json, false) < 0) {
    clear_access(a); a->notice = APP_NOTICE_SERVER_UNAVAILABLE;
  }
}
static void access_response(locker_app_t *a, const char *json) {
  access_response_t response;
  if (!a->healthy || access_json_response(json, &response) ||
      strcmp(response.device_id, a->config.device_id)) return;
  if (!a->verifying) {
    /* Re-ACK an already committed grant; never actuate an orphaned response. */
    if (!strcmp(response.decision,"granted"))
      for (unsigned i = 0; i < 16; i++)
        if (!strcmp(a->saved.results[i].id, response.command.id)) {
          reply(a, &a->saved.results[i], true); return;
        }
    return;
  }
  if (strcmp(response.request_id, a->request_id) ||
      now(a) - a->request_at >= a->config.request_timeout_ms) return;
  if (!strcmp(response.decision,"granted")) {
    if (strcmp(response.command.op, a->request_operation)) return;
    clear_access(a);
    command(a, json, true);
    for (unsigned i = 0; i < 16; i++)
      if (!strcmp(a->saved.results[i].id,response.command.id)) {
        a->notice = !strcmp(a->saved.results[i].result,"accepted") ? APP_NOTICE_NONE : APP_NOTICE_BUSY;
        a->notice_at = now(a); return;
      }
    return;
  }
  clear_access(a);
  a->notice = !strcmp(response.decision,"unavailable") ? APP_NOTICE_SERVER_UNAVAILABLE :
              !strcmp(response.decision,"full") ? APP_NOTICE_NO_SPACE : APP_NOTICE_CODE_REJECTED;
  a->notice_at = now(a);
  if (a->notice == APP_NOTICE_CODE_REJECTED) {
    locker_controller_t before = a->controller;
    if (a->controller.failures < a->config.max_attempts) a->controller.failures++;
    if (!strcmp(response.decision,"locked") || a->controller.failures >= a->config.max_attempts) {
      a->controller.blocked = true; a->controller.blocked_at = now(a);
      if (response.retry_after_ms) a->config.block_ms = response.retry_after_ms;
    }
    changes(a,&before,""); if (a->dirty) commit(a); outputs(a);
  }
}
void locker_app_tick(locker_app_t *a) {
  if (!a)
    return;
  uint64_t t = now(a);
  if (a->verifying) {
    locker_link_status_t link = a->ports.transport.status(a->ports.transport.context);
    if (!link.connected || t - a->request_at >= a->config.request_timeout_ms) {
      clear_access(a); a->notice = APP_NOTICE_SERVER_UNAVAILABLE; a->notice_at = t;
    } else if (t - a->request_sent >= 2000) {
      char topic[128]; snprintf(topic,sizeof(topic),"locker/%s/auth_request",a->config.device_id);
      a->ports.transport.send(a->ports.transport.context,topic,a->request_json,false);
      a->request_sent = t;
    }
  }
  /* A half-typed code is dropped once there is nothing left to collect. */
  if (a->input_length && !locker_app_pickup_available(a)) {
    a->input_length = 0;
    memset(a->input, 0, sizeof(a->input));
  }
  locker_controller_t before = a->controller;
  if (a->healthy) {
    for (unsigned i = 0; i < LOCKER_COUNT; i++) {
      locker_sensors_t reading;
      if (a->ports.hardware.read(a->ports.hardware.context, i, &reading) < 0) {
        fail(a);
        break;
      }
      locker_controller_observe(&a->controller, &a->config, i, reading, t);
    }
    if (a->healthy) {
      locker_controller_tick(&a->controller, &a->config, t);
      warnings(a, &before, t);
      changes(a, &before, "");
      if (a->dirty)
        commit(a);
    }
  }
  outputs(a);
  char incoming[513];
  locker_rx_kind_t kind;
  for (unsigned i = 0; i < 2; i++) {
    int received =
        a->ports.transport.receive(a->ports.transport.context, &kind, incoming, sizeof(incoming));
    if (received <= 0)
      break;
    if (kind == LOCKER_RX_COMMAND)
      command(a, incoming, false);
    else if (kind == LOCKER_RX_AUTH_RESPONSE)
      access_response(a, incoming);
    else if (a->healthy) {
      uint64_t seq;
      if (!edge_json_ack(incoming, a->config.device_id, &seq) && a->saved.count &&
          a->saved.events[a->saved.head].seq == seq) {
        a->saved.head = (a->saved.head + 1) % LOCKER_EVENT_CAPACITY;
        a->saved.count--;
        if (commit(a))
          a->last_event = t - a->config.event_retry_ms;
      }
    }
  }
  locker_link_status_t link = a->ports.transport.status(a->ports.transport.context);
  if (t - a->last_telemetry >= a->config.telemetry_ms ||
      reportable_change(&a->controller, &before) || link.connected != a->online) {
    a->last_telemetry = t;
    protocol_snapshot_t snapshot = {
      .device_id = a->config.device_id, .uptime = t,
      .timestamp = a->ports.clock.utc_seconds(a->ports.clock.context),
      .boot = a->saved.boot, .healthy = a->healthy,
      .blocked = a->controller.blocked, .failures = a->controller.failures,
      .pending = a->saved.count, .dropped = a->saved.dropped, .link = link
    };
    edge_telemetry_collect(&snapshot, &a->controller, &a->config);
    if (!edge_json_snapshot(&snapshot, a->json, sizeof(a->json)))
      send_json(a, "state", true);
  }
  if (a->healthy && a->saved.count &&
      (t - a->last_event >= a->config.event_retry_ms || (link.connected && !a->online))) {
    a->last_event = t;
    if (!edge_json_event(a->config.device_id, &a->saved.events[a->saved.head], a->json, sizeof(a->json)))
      send_json(a, "events", false);
  }
  a->online = link.connected;
}
void locker_app_key(locker_app_t *a, char key) {
  if (!a)
    return;
  if (a->verifying) return;
  a->notice = APP_NOTICE_NONE;
  a->notice_at = now(a);
  if (key == 'B') {
    a->selected = (a->selected + 1) % LOCKER_COUNT;
    a->input_length = 0;
    memset(a->input, 0, 7);
    return;
  }
  if (!a->healthy || a->controller.blocked)
    return;
  if (((key >= '0' && key <= '9') || key == '#') && !locker_app_pickup_available(a)) {
    a->input_length = 0;
    memset(a->input, 0, sizeof(a->input));
    /* Only an empty compartment's screen needs telling: the others keep their own instructions. */
    if (a->controller.slots[a->selected].state == LOCKER_EMPTY)
      a->notice = APP_NOTICE_NO_PARCEL;
    return;
  }
  locker_controller_t before = a->controller;
  if (key == '*') {
    a->input_length = 0;
    memset(a->input, 0, 7);
  } else if (key >= '0' && key <= '9' && a->input_length < 6) {
    a->input[a->input_length++] = key;
    a->input[a->input_length] = 0;
  } else if (key == '#') {
    if (a->input_length != 6) {
      a->notice = APP_NOTICE_CODE_LENGTH;
      return;
    }
    begin_access(a, "pickup", a->input);
  } else if (key == 'A' && a->config.demo_mode) {
    begin_access(a, "deposit", "");
  } else if (key == 'C' && a->config.demo_mode) {
    if (locker_admin_open(&a->controller, a->selected, now(a)) < 0)
      a->notice = APP_NOTICE_BUSY;
    else
      a->armed[a->selected] = false;
  } else if (key == 'D' && a->config.demo_mode) {
    if (locker_reset_empty(&a->controller, a->selected) < 0)
      a->notice = APP_NOTICE_RESET_FAILED;
  }
  changes(a, &before, "");
  if (a->dirty)
    commit(a);
  outputs(a);
}
bool locker_app_healthy(const locker_app_t *a) {
  return a && a->healthy;
}
const locker_controller_t *locker_app_controller(const locker_app_t *a) {
  return a ? &a->controller : NULL;
}
unsigned locker_app_selected(const locker_app_t *a) {
  return a ? a->selected : 0;
}
unsigned locker_app_input_length(const locker_app_t *a) {
  return a ? a->input_length : 0;
}
unsigned locker_app_pending_events(const locker_app_t *a) {
  return a ? a->saved.count : 0;
}
uint64_t locker_app_block_remaining(const locker_app_t *a) {
  if (!a || !a->controller.blocked)
    return 0;
  uint64_t elapsed = now(a) - a->controller.blocked_at;
  return elapsed >= a->config.block_ms ? 0 : a->config.block_ms - elapsed;
}
bool locker_app_verifying(const locker_app_t *a) {
  return a && a->verifying;
}
bool locker_app_pickup_available(const locker_app_t *a) {
  for (unsigned i = 0; a && i < LOCKER_COUNT; i++)
    if (a->controller.slots[i].state == LOCKER_OCCUPIED)
      return true;
  return false;
}
bool locker_app_demo_enabled(const locker_app_t *a) {
  return a && a->config.demo_mode;
}
app_notice_t locker_app_notice(const locker_app_t *a) {
  return a && now(a) - a->notice_at < 3000 ? a->notice : APP_NOTICE_NONE;
}
