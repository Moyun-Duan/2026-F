#ifndef EC_LCD_VIEW_H
#define EC_LCD_VIEW_H

#include "ec_control.h"

typedef enum { LCD_WIRED, LCD_AUTO, LCD_DDS, LCD_CAL } lcd_page;
typedef enum {
    LCD_ACTION_NONE, LCD_ACTION_WIRED, LCD_ACTION_AUTO, LCD_ACTION_DDS,
    LCD_ACTION_LINE, LCD_ACTION_CIRCLE, LCD_ACTION_INFINITY,
    LCD_ACTION_AMP_2, LCD_ACTION_AMP_4, LCD_ACTION_AMP_6, LCD_ACTION_AMP_8,
    LCD_ACTION_STOP, LCD_ACTION_DDS_10, LCD_ACTION_DDS_20, LCD_ACTION_CAL
} lcd_action;

typedef struct {
    lcd_page page;
    uint32_t dds_frequency_millihz;
    bool dds_ready;
    uint8_t calibration_step;
    const char *calibration_status;
} lcd_controls;

void lcd_view_init(void);
void lcd_view_poll(const ec_app *app, const ec_inputs *input,
                   const lcd_controls *controls, uint32_t now_ms,
                   uint32_t dropped_blocks);
lcd_action lcd_view_action(lcd_page page, unsigned x, unsigned y);
uint16_t lcd_view_panel_id(void);

#endif
