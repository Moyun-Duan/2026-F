#ifndef EC_LCD_DASHBOARD_H
#define EC_LCD_DASHBOARD_H

#include "ec_control.h"

typedef struct {
    ec_shape shape;
    uint16_t status_color;
    char mode[8];
    char amplitude[16];
    char fx[20];
    char fy[24];
    char state[16];
    char detail[24];
    char timing[24];
    char telemetry[32];
} lcd_dashboard;

void lcd_dashboard_build(lcd_dashboard *dashboard, const ec_app *app,
                         const ec_inputs *input, uint32_t now_ms, uint32_t dropped_blocks);

#endif
