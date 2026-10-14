#include "support.h"
int main(void) {
  locker_mock_t m;locker_config_t cfg;locker_app_t *a=test_start(&m,&cfg);
  char lines[PANEL_ROWS][PANEL_COLUMNS+1];
  panel_render(a,lines);assert(!strcmp(lines[1],"Available"));
  locker_app_key(a,'A');panel_render(a,lines);assert(!strcmp(lines[1],"Verifying..."));assert(!m.unlocks[0]);
  locker_mock_advance(&m,cfg.request_timeout_ms);locker_app_tick(a);
  panel_render(a,lines);assert(!strcmp(lines[1],"Server unavailable"));
  test_deposit(&m,a,&cfg);panel_render(a,lines);
  assert(!strcmp(lines[1],"Ready for pickup"));assert(!strcmp(lines[2],"Enter 6-digit code"));
  test_key(a,"12");panel_render(a,lines);assert(!strcmp(lines[1],"Code: **____ (2/6)"));
  locker_app_key(a,'#');assert(locker_app_input_length(a)==2);
  test_key(a,"*001234#");panel_render(a,lines);assert(!strcmp(lines[1],"Verifying..."));
  char reply[513];test_response(&m,reply,"granted","pickup",1,"shipment-1","pickup-ui");
  test_inject(&m,a,reply,LOCKER_RX_AUTH_RESPONSE);panel_render(a,lines);assert(!strcmp(lines[1],"1. Open the door"));
  m.sensors[0].door_closed=false;locker_app_tick(a);panel_render(a,lines);assert(!strcmp(lines[1],"2. Take your parcel"));
  m.sensors[0].parcel_present=false;locker_app_tick(a);panel_render(a,lines);assert(!strcmp(lines[1],"3. Close the door"));
  m.sensors[0].door_closed=true;locker_app_tick(a);panel_render(a,lines);assert(!strcmp(lines[1],"Available"));
  for(unsigned i=0;i<PANEL_ROWS;i++)assert(strlen(lines[i])<=PANEL_COLUMNS);
  locker_app_destroy(a);a=test_start(&m,&cfg);m.connected=false;test_key(a,"123456#");panel_render(a,lines);
  assert(!strcmp(lines[1],"Server unavailable"));assert(!m.unlocks[0]);
  m.connected=true;m.utc=0;locker_app_key(a,'#');panel_render(a,lines);assert(!strcmp(lines[1],"Clock syncing"));
  m.fail_read=true;locker_app_tick(a);panel_render(a,lines);assert(!strcmp(lines[1],"DEVICE ERROR"));
  locker_app_destroy(a);puts("PASS: online LCD flow, masked input, timeout/offline/clock/device error");return 0;
}
