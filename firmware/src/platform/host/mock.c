#include "mock.h"
#include <stdio.h>
#include <string.h>
#include <errno.h>
static int read_sensor(void *ctx, unsigned i, locker_sensors_t *s) {
  locker_mock_t *m = ctx;
  if (m->fail_read || i >= LOCKER_COUNT)
    return -1;
  *s = m->sensors[i];
  return 0;
}
static int unlock(void *ctx, unsigned i, uint32_t ms) {
  locker_mock_t *m = ctx;
  if (i >= LOCKER_COUNT)
    return -1;
  m->unlocks[i]++;
  m->active[i] = true;
  m->deadline[i] = m->now + ms;
  return 0;
}
static void status(void *ctx, unsigned i, locker_state_t s) {
  (void)ctx;
  (void)i;
  (void)s;
}
static void alarm_on(void *ctx, uint32_t ms) {
  (void)ctx;
  (void)ms;
}
static void off(void *ctx) {
  locker_mock_t *m = ctx;
  memset(m->active, 0, sizeof(m->active));
}
static int load(void *ctx, void *data, size_t size) {
  locker_mock_t *m = ctx;
  if (m->file[0]) {
    FILE *f = fopen(m->file, "rb");
    if (!f)
      return errno == ENOENT ? 1 : -1;
    size_t n = fread(m->saved, 1, sizeof(m->saved), f);
    bool ok = !ferror(f);
    fclose(f);
    if (!ok || n != size)
      return -1;
    m->saved_size = n;
  }
  if (!m->saved_size)
    return 1;
  if (m->saved_size != size)
    return -1;
  memcpy(data, m->saved, size);
  return 0;
}
static int save(void *ctx, const void *data, size_t size) {
  locker_mock_t *m = ctx;
  if (m->fail_save || size > sizeof(m->saved))
    return -1;
  if (m->file[0]) {
    char tmp[272];
    snprintf(tmp, sizeof(tmp), "%s.tmp", m->file);
    FILE *f = fopen(tmp, "wb");
    if (!f)
      return -1;
    bool ok = fwrite(data, 1, size, f) == size;
    if (fclose(f) != 0)
      ok = false;
    if (!ok)
      return -1;
#ifdef _WIN32
    /* Windows rename cannot replace: use MoveFileEx in the platform adapter instead. */
    extern int mock_replace_file(const char *, const char *);
    if (mock_replace_file(tmp, m->file))
      return -1;
#else
    if (rename(tmp, m->file))
      return -1;
#endif
  }
  memcpy(m->saved, data, size);
  m->saved_size = size;
  m->writes++;
  return 0;
}
#ifdef _WIN32
#include <windows.h>
int mock_replace_file(const char *from, const char *to) {
  return MoveFileExA(from, to, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) ? 0 : -1;
}
#endif
static int send_json(void *ctx, const char *topic, const char *json, bool retain) {
  locker_mock_t *m = ctx;
  if (strstr(topic,"/auth_request")) snprintf(m->access_json,sizeof(m->access_json),"%s",json);
  if (strstr(topic,"/ack")) snprintf(m->ack_json,sizeof(m->ack_json),"%s",json);
  (void)retain;
  if (strstr(topic,"/state")) m->state_sends++;
  snprintf(m->last_json, sizeof(m->last_json), "%s", json);
  if (!m->quiet) {
    puts(json);
    fflush(stdout);
  }
  return strstr(topic,"/auth_request") && !m->connected ? -1 : 0;
}
static int receive(void *ctx, locker_rx_kind_t *kind, char *json, size_t size) {
  locker_mock_t *m = ctx;
  if (!m->incoming[0])
    return 0;
  if (strlen(m->incoming) >= size)
    return -1;
  *kind = m->incoming_kind;
  strcpy(json, m->incoming);
  m->incoming[0] = 0;
  return 1;
}
static locker_link_status_t link_status(void *ctx) {
  locker_mock_t *m = ctx;
  locker_link_status_t s = {.connected=m->connected,.wifi=m->connected,.configured=m->connected};
  return s;
}
static uint64_t monotonic(void *ctx) {
  return ((locker_mock_t *)ctx)->now;
}
static uint64_t utc(void *ctx) {
  locker_mock_t *m = ctx;
  return m->utc ? m->utc + m->now / 1000 : 0;
}
static uint32_t random32(void *ctx) {
  locker_mock_t *m = ctx;
  m->random = m->random * 1664525u + 1013904223u;
  return m->random;
}
void locker_mock_init(locker_mock_t *m) {
  memset(m, 0, sizeof(*m));
  m->random = 12345;
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    m->sensors[i].door_closed = true;
}
locker_ports_t locker_mock_ports(locker_mock_t *m) {
  locker_ports_t p = {.hardware = {m, read_sensor, unlock, status, alarm_on, off},
                      .storage = {m, load, save},
                      .clock = {m, monotonic, utc, random32},
                      .transport = {m, send_json, receive, link_status}};
  return p;
}
void locker_mock_advance(locker_mock_t *m, uint64_t ms) {
  m->now += ms;
  for (unsigned i = 0; i < LOCKER_COUNT; i++)
    if (m->active[i] && m->now >= m->deadline[i])
      m->active[i] = false;
}
