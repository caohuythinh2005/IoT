#ifndef LOCKER_STORAGE_H
#define LOCKER_STORAGE_H
#include <stddef.h>
typedef struct {
  void *context;
  /* load: 0=found, 1=first boot, negative=corrupt or failure. save must be atomic. */
  int (*load)(void *context, void *data, size_t size);
  int (*save)(void *context, const void *data, size_t size);
} locker_storage_t;
#endif
