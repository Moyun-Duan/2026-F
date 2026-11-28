#ifndef EC_LCD_PANEL_H
#define EC_LCD_PANEL_H

#include <stdbool.h>
#include <stdint.h>

enum { LCD_PANEL_WIDTH = 240, LCD_PANEL_HEIGHT = 320 };

/* Returns whether the FSMC was configured. Panel presence is checked separately. */
bool lcd_panel_init(void);
uint16_t lcd_panel_read_id(void);
void lcd_panel_write_row(uint16_t y, const uint16_t pixels[LCD_PANEL_WIDTH]);

#endif
