#ifndef DEVICE_PANEL_DISPLAY_H
#define DEVICE_PANEL_DISPLAY_H
#include "app/app.h"
#define PANEL_ROWS 4
#define PANEL_COLUMNS 20
void panel_render(const locker_app_t *app, char lines[PANEL_ROWS][PANEL_COLUMNS + 1]);
#endif
