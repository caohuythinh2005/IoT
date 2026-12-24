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
  m.sensors[0].door_closed=false;test_hold(&m,a,cfg.parcel_open_ms);panel_render(a,lines);assert(!strcmp(lines[1],"2. Take your parcel"));
  assert(!strcmp(lines[2],"Then close door"));
  /* Shut with the parcel still in: the recipient is told. */
  m.sensors[0].door_closed=true;locker_app_tick(a);panel_render(a,lines);assert(!strcmp(lines[1],"Checking item..."));
  locker_mock_advance(&m,cfg.parcel_shut_ms);locker_app_tick(a);
  panel_render(a,lines);assert(!strcmp(lines[1],"Parcel left inside"));
  /* The lock keeps releasing in pulses, with no code, until the parcel is taken. */
  unsigned pulses=m.unlocks[0];
  locker_mock_advance(&m,cfg.lock_ms);locker_app_tick(a);assert(!m.active[0]); /* the first pulse ends */
  for(unsigned i=1;i<=3;i++){
    locker_mock_advance(&m,cfg.reopen_ms-cfg.lock_ms);locker_app_tick(a);
    assert(m.unlocks[0]==pulses+i&&m.active[0]);
    panel_render(a,lines);assert(!strcmp(lines[3],"Unlocked: open door"));
    locker_mock_advance(&m,cfg.lock_ms);locker_app_tick(a);assert(!m.active[0]);
    panel_render(a,lines);assert(!strcmp(lines[3],"Wait for unlock"));
  }
  m.sensors[0].door_closed=false;locker_app_tick(a);
  m.sensors[0].parcel_present=false;m.sensors[0].door_closed=true;test_hold(&m,a,cfg.parcel_shut_ms);
  panel_render(a,lines);assert(!strcmp(lines[1],"Available"));
  /* Shut with nothing detected: the shipper is told, and opening again fixes it. */
  locker_mock_advance(&m,cfg.lock_ms);locker_app_tick(a); /* let the pickup's lock pulse end */
  locker_app_key(a,'A');char again[513];test_response(&m,again,"granted","deposit",1,"shipment-2","deposit-2");
  test_inject(&m,a,again,LOCKER_RX_AUTH_RESPONSE);
  m.sensors[0].door_closed=false;locker_app_tick(a);
  m.sensors[0].door_closed=true;test_hold(&m,a,cfg.parcel_shut_ms);
  locker_mock_advance(&m,cfg.lock_ms-cfg.parcel_shut_ms);locker_app_tick(a); /* the pulse ends */
  panel_render(a,lines);assert(!strcmp(lines[1],"No item detected"));assert(!strcmp(lines[3],"Wait for unlock"));
  /* The lock releases again so the shipper can open the door and put the parcel in. */
  unsigned before=m.unlocks[0];locker_mock_advance(&m,cfg.reopen_ms);locker_app_tick(a);
  panel_render(a,lines);assert(m.unlocks[0]==before+1);assert(!strcmp(lines[3],"Unlocked: open door"));
  for(unsigned i=0;i<PANEL_ROWS;i++)assert(strlen(lines[i])<=PANEL_COLUMNS);
  /* Nothing to collect: digits are not taken and nothing is sent. */
  locker_app_destroy(a);a=test_start(&m,&cfg);test_key(a,"123456#");panel_render(a,lines);
  assert(!locker_app_input_length(a)&&!locker_app_verifying(a));
  assert(!strcmp(lines[1],"No parcel to collect"));
  locker_mock_advance(&m,3000);panel_render(a,lines);assert(!strcmp(lines[1],"Available"));assert(!lines[3][0]);
  test_deposit(&m,a,&cfg);panel_render(a,lines);assert(!strcmp(lines[1],"Ready for pickup"));
  /* A faulted compartment does not take a code either, and keeps its own screen. */
  m.sensors[0].door_closed=false;locker_app_tick(a);
  assert(locker_app_controller(a)->slots[0].state==LOCKER_FAULT);
  test_key(a,"123456#");panel_render(a,lines);
  assert(!locker_app_verifying(a));assert(!strcmp(lines[1],"Locker needs service"));
  locker_app_destroy(a);a=test_start(&m,&cfg);test_deposit(&m,a,&cfg);m.connected=false;test_key(a,"123456#");panel_render(a,lines);
  assert(!strcmp(lines[1],"Server unavailable"));assert(m.unlocks[0]==1); /* the deposit's only */
  m.connected=true;m.utc=0;locker_app_key(a,'#');panel_render(a,lines);assert(!strcmp(lines[1],"Clock syncing"));
  m.fail_read=true;locker_app_tick(a);panel_render(a,lines);assert(!strcmp(lines[1],"DEVICE ERROR"));
  locker_app_destroy(a);puts("PASS: online LCD flow, masked input, timeout/offline/clock/device error");return 0;
}
