#include "support.h"
int main(void) {
  edge_command_t cmd;
  const char *good="{\"id\":\"d1\",\"op\":\"deposit\",\"locker\":1,\"shipment_id\":\"shipment-1\",\"expires_at\":1900000020}";
  assert(!edge_json_command(good,&cmd));
  const char *bad[]={"{}","[]","{","{\"id\":\"a\\u0000b\"}",
    "{\"id\":\"x\",\"op\":\"deposit\",\"locker\":true,\"shipment_id\":\"s\",\"expires_at\":1900000020}"};
  for(unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);i++)assert(edge_json_command(bad[i],&cmd)<0);
  uint64_t seq;assert(!edge_json_ack("{\"event_id\":\"smart-locker-01:1\"}","smart-locker-01",&seq));
  assert(edge_json_ack("{\"event_id\":\"smart-locker-01:01\"}","smart-locker-01",&seq)<0);
  locker_mock_t m;locker_config_t cfg;locker_app_t *a=test_start(&m,&cfg);test_deposit(&m,a,&cfg);
  test_key(a,"001234#");assert(m.unlocks[0]==1);
  char response[513];test_response(&m,response,"granted","pickup",1,"shipment-1","grant1");
  test_inject(&m,a,response,LOCKER_RX_COMMAND);assert(m.unlocks[0]==1&&locker_app_verifying(a));
  cJSON *wrong_device=cJSON_Parse(response);
  cJSON_ReplaceItemInObject(wrong_device,"device_id",cJSON_CreateString("other-device"));
  char *device_json=cJSON_PrintUnformatted(wrong_device);
  test_inject(&m,a,device_json,LOCKER_RX_AUTH_RESPONSE);
  assert(m.unlocks[0]==1&&locker_app_verifying(a));cJSON_free(device_json);cJSON_Delete(wrong_device);
  cJSON *r=cJSON_Parse(response);cJSON_ReplaceItemInObject(r,"request_id",cJSON_CreateString("wrong"));
  char *modified=cJSON_PrintUnformatted(r);test_inject(&m,a,modified,LOCKER_RX_AUTH_RESPONSE);
  assert(m.unlocks[0]==1&&locker_app_verifying(a));cJSON_free(modified);cJSON_Delete(r);
  char first_request[512];strcpy(first_request,m.access_json);
  locker_mock_advance(&m,2000);locker_app_tick(a);
  assert(!strcmp(first_request,m.access_json)); /* retries retain request identity */
  locker_mock_advance(&m,cfg.request_timeout_ms);locker_app_tick(a);
  test_inject(&m,a,response,LOCKER_RX_AUTH_RESPONSE);assert(m.unlocks[0]==1);
  test_key(a,"001234#");test_response(&m,response,"granted","pickup",1,"wrong-shipment","wrong-binding");
  test_inject(&m,a,response,LOCKER_RX_AUTH_RESPONSE);assert(m.unlocks[0]==1);
  test_key(a,"001234#");test_response(&m,response,"granted","pickup",1,"shipment-1","expired-grant");
  r=cJSON_Parse(response);cJSON_ReplaceItemInObject(r,"expires_at",cJSON_CreateNumber(m.utc-1));
  modified=cJSON_PrintUnformatted(r);test_inject(&m,a,modified,LOCKER_RX_AUTH_RESPONSE);
  assert(m.unlocks[0]==1);cJSON_free(modified);cJSON_Delete(r);
  for(unsigned i=0;i<cfg.max_attempts;i++) {
    test_key(a,"001234#");test_response(&m,response,"denied","pickup",0,"","denied");
    test_inject(&m,a,response,LOCKER_RX_AUTH_RESPONSE);
  }
  assert(locker_app_controller(a)->blocked);locker_app_destroy(a);
  a=test_start(&m,&cfg);m.saved[10]^=1;locker_app_destroy(a);
  locker_ports_t p=locker_mock_ports(&m);a=locker_app_create(&cfg,&p);
  assert(a&&!locker_app_healthy(a));locker_app_destroy(a);
  puts("PASS: strict JSON, request binding, direct-command bypass blocked, stale/orphan/shipment grants, lockout, corrupt storage");return 0;
}
