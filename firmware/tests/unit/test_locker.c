#include "support.h"
int main(void) {
  locker_controller_t c;locker_config_t cfg;locker_config_defaults(&cfg);locker_controller_init(&c);
  assert(locker_deposit(&c,0,"shipment",0)==0);
  assert(locker_pickup_authorized(&c,0,"shipment",0)==LOCKER_PICKUP_BUSY);
  c.slots[0].sensors.door_closed=false;locker_controller_tick(&c,&cfg,10);
  c.slots[0].sensors.parcel_present=true;c.slots[0].sensors.door_closed=true;
  locker_controller_tick(&c,&cfg,cfg.lock_ms);assert(c.slots[0].state==LOCKER_OCCUPIED);
  assert(locker_pickup_authorized(&c,0,"wrong-shipment",cfg.lock_ms)<0);
  assert(locker_pickup_authorized(&c,0,"shipment",cfg.lock_ms)==0);
  c.slots[0].sensors.door_closed=false;c.slots[0].sensors.parcel_present=false;
  locker_controller_tick(&c,&cfg,cfg.lock_ms+10);
  c.slots[0].sensors.door_closed=true;locker_controller_tick(&c,&cfg,2*cfg.lock_ms);
  assert(c.slots[0].state==LOCKER_EMPTY);
  assert(locker_pickup_authorized(&c,0,"shipment",2*cfg.lock_ms)<0);
  locker_mock_t m;locker_app_t *a=test_start(&m,&cfg);test_deposit(&m,a,&cfg);
  locker_app_destroy(a);
  locker_ports_t restored=locker_mock_ports(&m);a=locker_app_create(&cfg,&restored);
  assert(a&&locker_app_healthy(a)&&locker_app_controller(a)->slots[0].state==LOCKER_OCCUPIED);
  test_key(a,"001234#");assert(locker_app_verifying(a)&&m.unlocks[0]==1);
  char grant[513];test_response(&m,grant,"granted","pickup",1,"shipment-1","pickup-1");
  test_inject(&m,a,grant,LOCKER_RX_AUTH_RESPONSE);
  assert(m.unlocks[0]==2&&locker_app_controller(a)->slots[0].state==LOCKER_PICKING_UP);
  test_inject(&m,a,grant,LOCKER_RX_AUTH_RESPONSE);assert(m.unlocks[0]==2);
  unsigned pending=locker_app_pending_events(a);locker_app_destroy(a);
  locker_ports_t p=locker_mock_ports(&m);a=locker_app_create(&cfg,&p);
  assert(a&&locker_app_healthy(a)&&locker_app_pending_events(a)>pending);
  test_inject(&m,a,grant,LOCKER_RX_AUTH_RESPONSE);assert(m.unlocks[0]==2);
  assert(strstr(m.ack_json,"\"replay\":true"));locker_app_destroy(a);
  a=test_start(&m,&cfg);test_deposit(&m,a,&cfg);test_key(a,"001234#");
  test_response(&m,grant,"granted","pickup",1,"shipment-1","pickup-fail");
  m.fail_save=true;test_inject(&m,a,grant,LOCKER_RX_AUTH_RESPONSE);
  assert(!locker_app_healthy(a)&&!m.active[0]&&m.unlocks[0]==1);locker_app_destroy(a);
  a=test_start(&m,&cfg);
  for(unsigned i=0;i<40;i++){m.sensors[0].door_closed=!m.sensors[0].door_closed;locker_app_tick(a);}
  assert(locker_app_pending_events(a)==LOCKER_EVENT_CAPACITY);locker_app_destroy(a);
  /* Legacy snapshots have the same ABI; migrate without silently registering old codes. */
  a=test_start(&m,&cfg);test_deposit(&m,a,&cfg);locker_app_destroy(a);
  uint32_t magic=0x4c434533u,version=3,hash=2166136261u;
  memcpy(m.saved,&magic,4);memcpy(m.saved+4,&version,4);memset(m.saved+8,0,4);
  for(size_t i=0;i<m.saved_size;i++){hash^=m.saved[i];hash*=16777619u;}
  memcpy(m.saved+8,&hash,4);
  p=locker_mock_ports(&m);a=locker_app_create(&cfg,&p);
  assert(a&&locker_app_healthy(a)&&locker_app_controller(a)->slots[0].state==LOCKER_EXPIRED);
  locker_app_destroy(a);a=locker_app_create(&cfg,&p);
  assert(a&&locker_app_healthy(a)&&locker_app_controller(a)->slots[0].state==LOCKER_EXPIRED);
  locker_app_destroy(a);
  puts("PASS: authorized physical workflow, shipment binding, durable replay/reboot, commit before actuation, bounded outbox");return 0;
}
