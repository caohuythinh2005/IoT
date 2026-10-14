#ifndef LOCKER_CLOCK_H
#define LOCKER_CLOCK_H
#include <stdint.h>
typedef struct {
  void *context;
  uint64_t (*monotonic_ms)(void *context);
  uint64_t (*utc_seconds)(void *context); /* zero until wall clock is trusted */
  uint32_t (*random_u32)(void *context);
} locker_clock_t;
#endif
