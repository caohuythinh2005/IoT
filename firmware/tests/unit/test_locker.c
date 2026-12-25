#include "support.h"
/* Feed one reading every 100 ms, as the board does far faster, for the given time. */
static locker_controller_t c;
static locker_config_t cfg;
static uint64_t t;
static void feed(bool closed,bool parcel,uint32_t ms) {
  for(uint64_t end=t+ms;t<=end;t+=100){
    locker_controller_observe(&c,&cfg,0,(locker_sensors_t){closed,parcel},t);
    locker_controller_tick(&c,&cfg,t);
  }
}
#define STATE c.slots[0].state
#define SEEN c.slots[0].sensors.parcel_present
static void deposit_to_open_door(bool parcel) {
  locker_controller_init(&c);t=0;feed(true,false,3000);
  assert(locker_deposit(&c,0,"shipment",t)==0);
  feed(false,false,1500);if(parcel)feed(false,true,1500);
}
static void test_parcel_filter(void) {
  /* Door open: flickers and short dropouts do not change what is seen. */
  deposit_to_open_door(false);
  feed(false,true,500);feed(false,false,500);assert(!SEEN);
  feed(false,true,1100);assert(SEEN);
  feed(false,false,500);feed(false,true,500);assert(SEEN);
  /* A dropout just as the door shuts neither fails the deposit nor releases the lock. */
  uint64_t pulsed=c.slots[0].pulse_at;
  feed(true,false,4000);assert(STATE==LOCKER_DEPOSITING&&SEEN&&c.slots[0].settling);
  assert(c.slots[0].pulse_at==pulsed);
  feed(true,true,2100);assert(STATE==LOCKER_OCCUPIED);
  /* A parcel that really is gone after shutting is accepted as gone, after the longer wait. */
  deposit_to_open_door(true);
  feed(true,false,6000);assert(SEEN);
  feed(true,false,1500);assert(STATE==LOCKER_DEPOSITING&&!SEEN);
  /* An empty compartment with a blip at the moment of shutting must not send a code. */
  deposit_to_open_door(false);
  feed(true,true,4000);assert(STATE==LOCKER_DEPOSITING);
  feed(true,false,3000);assert(STATE==LOCKER_DEPOSITING&&!SEEN&&!c.slots[0].settling);
  /* A reading that never holds still is reported, and nothing is decided. */
  deposit_to_open_door(true);
  for(unsigned i=0;i<12;i++){feed(true,false,400);feed(true,true,400);}
  assert(STATE==LOCKER_DEPOSITING&&c.slots[0].unstable);
  feed(true,true,8000);assert(STATE==LOCKER_OCCUPIED&&!c.slots[0].unstable);
  /* Waiting for pickup the sensor is ignored; a dropout at shutting keeps the parcel. */
  feed(true,false,30000);assert(STATE==LOCKER_OCCUPIED&&SEEN);
  assert(locker_pickup_authorized(&c,0,"shipment",t)==0);
  feed(false,false,3000);assert(SEEN); /* not looked at before the door has shut again */
  feed(false,true,100);feed(true,false,1500);feed(true,true,2500);
  assert(STATE==LOCKER_PICKING_UP&&SEEN);
  feed(false,true,1000);feed(true,false,2100);assert(STATE==LOCKER_EMPTY);
  /* Empty compartment: a blip is ignored, a parcel that stays is a fault. */
  feed(true,true,1500);feed(true,false,3000);assert(STATE==LOCKER_EMPTY&&!SEEN);
  feed(true,true,2100);assert(STATE==LOCKER_FAULT);
}
int main(void) {
  locker_config_defaults(&cfg);
  test_parcel_filter();
  locker_controller_init(&c);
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
  /* Never opened: deposit and pickup keep releasing the lock. */
  locker_controller_init(&c);assert(locker_deposit(&c,0,"shipment",0)==0);
  locker_controller_tick(&c,&cfg,cfg.lock_ms);assert(!c.slots[0].pulse);
  locker_controller_tick(&c,&cfg,cfg.reopen_ms);assert(c.slots[0].pulse&&c.slots[0].state==LOCKER_DEPOSITING);
  /* Admin open with the door never moved goes back to where it was; an opened one left open faults. */
  locker_controller_init(&c);c.slots[0].state=LOCKER_OCCUPIED;
  assert(locker_admin_open(&c,0,0)==0);locker_controller_tick(&c,&cfg,cfg.action_ms);
  assert(c.slots[0].state==LOCKER_OCCUPIED&&c.slots[0].sensors.parcel_present);
  assert(locker_admin_open(&c,0,cfg.action_ms)==0);c.slots[0].sensors.door_closed=false;
  locker_controller_tick(&c,&cfg,2*cfg.action_ms);assert(c.slots[0].state==LOCKER_FAULT);
  /* The administrator can always release the lock: again while waiting, or over an operation. */
  locker_controller_init(&c);assert(locker_admin_open(&c,0,0)==0);
  assert(locker_admin_open(&c,0,100)==0&&c.slots[0].pulse&&c.slots[0].pulse_at==100);
  locker_controller_tick(&c,&cfg,100+cfg.lock_ms);assert(!c.slots[0].pulse);
  assert(locker_admin_open(&c,0,5000)==0&&c.slots[0].pulse&&c.slots[0].state==LOCKER_ADMIN_OPEN);
  locker_controller_init(&c);assert(locker_deposit(&c,0,"shipment",0)==0);
  assert(locker_admin_open(&c,0,10)==0&&c.slots[0].state==LOCKER_ADMIN_OPEN);
  locker_controller_tick(&c,&cfg,10+cfg.action_ms);assert(c.slots[0].state==LOCKER_EMPTY);
  locker_controller_init(&c);c.slots[0].state=LOCKER_PICKING_UP;c.slots[0].sensors.parcel_present=true;
  assert(locker_admin_open(&c,0,0)==0);locker_controller_tick(&c,&cfg,cfg.action_ms);
  assert(c.slots[0].state==LOCKER_OCCUPIED);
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
  /* A stored parcel changes only internal timers from tick to tick, even if its sensor flickers:
   * the state is then published on the telemetry period, not on every tick. */
  a=test_start(&m,&cfg);test_deposit(&m,a,&cfg);
  locker_mock_advance(&m,cfg.telemetry_ms);locker_app_tick(a);
  unsigned sent=m.state_sends;
  for(unsigned i=0;i<10;i++){m.sensors[0].parcel_present=i%2;locker_mock_advance(&m,100);locker_app_tick(a);}
  assert(m.state_sends==sent);
  locker_mock_advance(&m,cfg.telemetry_ms);locker_app_tick(a);assert(m.state_sends==sent+1);
  m.sensors[0].door_closed=false;locker_app_tick(a);assert(m.state_sends==sent+2); /* a real change */
  locker_app_destroy(a);
  puts("PASS: authorized physical workflow, shipment binding, durable replay/reboot, commit before actuation, bounded outbox");return 0;
}
