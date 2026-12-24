#ifndef TEST_SUPPORT_H
#define TEST_SUPPORT_H
#include "mock.h"
#include "protocol/codec.h"
#include "panel/display.h"
#include "cJSON.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static inline locker_app_t *test_start(locker_mock_t *m, locker_config_t *cfg) {
  locker_mock_init(m); m->quiet=true; m->connected=true; m->utc=1900000000;
  locker_config_defaults(cfg); locker_ports_t p=locker_mock_ports(m);
  locker_app_t *a=locker_app_create(cfg,&p); assert(a); return a;
}
static inline void test_key(locker_app_t *a,const char *keys) {
  while(*keys) locker_app_key(a,*keys++);
}
static inline void test_inject(locker_mock_t *m,locker_app_t *a,const char *json,locker_rx_kind_t kind) {
  strcpy(m->incoming,json);m->incoming_kind=kind;locker_app_tick(a);
}
static inline void test_response(locker_mock_t *m,char *out,const char *decision,
                                const char *op,unsigned slot,const char *shipment,const char *id) {
  cJSON *r=cJSON_Parse(m->access_json);assert(r);
  const char *request_id=cJSON_GetObjectItem(r,"request_id")->valuestring;
  snprintf(out,513,"{\"schema_version\":4,\"type\":\"access_response\",\"device_id\":\"smart-locker-01\","
    "\"request_id\":\"%s\",\"decision\":\"%s\",\"retry_after_ms\":120000,\"id\":\"%s\",\"op\":\"%s\","
    "\"locker\":%u,\"shipment_id\":\"%s\",\"expires_at\":%llu}",request_id,decision,id,op,slot,shipment,
    (unsigned long long)(m->utc+m->now/1000+10));cJSON_Delete(r);
}
/* Let the sensors as they are now be seen, then held long enough to count. */
static inline void test_hold(locker_mock_t *m,locker_app_t *a,uint32_t ms) {
  locker_app_tick(a);locker_mock_advance(m,ms);locker_app_tick(a);
}
static inline void test_deposit(locker_mock_t *m,locker_app_t *a,const locker_config_t *cfg) {
  locker_app_key(a,'A');assert(locker_app_verifying(a));
  char reply[513];test_response(m,reply,"granted","deposit",1,"shipment-1","deposit-1");
  test_inject(m,a,reply,LOCKER_RX_AUTH_RESPONSE);assert(m->unlocks[0]==1);
  m->sensors[0].door_closed=false;locker_app_tick(a);
  m->sensors[0].parcel_present=true;test_hold(m,a,cfg->parcel_open_ms);
  m->sensors[0].door_closed=true;test_hold(m,a,cfg->parcel_shut_ms);
  locker_mock_advance(m,cfg->lock_ms);locker_app_tick(a);
  assert(locker_app_controller(a)->slots[0].state==LOCKER_OCCUPIED);
}
#endif
