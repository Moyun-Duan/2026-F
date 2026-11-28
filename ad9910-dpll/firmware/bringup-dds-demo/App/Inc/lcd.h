#ifndef LCD_DRIVER_H
#define LCD_DRIVER_H

#include "stm32f10x.h"
#include <stdint.h>
#include <stdbool.h>
#include "font/fonts.h"

#define LCD_WIDTH   320u
#define LCD_HEIGHT  240u

#define LCD_BLACK   0x0000u
#define LCD_WHITE   0xFFFFu
#define LCD_GREEN   0x07E0u
#define LCD_RED     0xF800u
#define LCD_BLUE    0x001Fu
#define LCD_CYAN    0x07FFu
#define LCD_YELLOW  0xFFE0u
#define LCD_GRAY    0x8410u
#define LCD_DGRAY   0x2104u
#define LCD_ORANGE  0xFD20u

void lcd_init(void);
void lcd_backlight(bool on);
void lcd_clear(uint16_t color);
void lcd_fill_rect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint16_t color);
void lcd_draw_char(uint16_t x, uint16_t y, char c, sFONT *font, uint16_t fg, uint16_t bg);
void lcd_draw_string(uint16_t x, uint16_t y, const char *s, sFONT *font, uint16_t fg, uint16_t bg);
void lcd_printf(uint16_t x, uint16_t y, sFONT *font, uint16_t fg, uint16_t bg,
                const char *fmt, ...);
uint16_t lcd_width(void);
uint16_t lcd_height(void);
uint16_t lcd_get_id(void);
uint8_t  lcd_get_stage(void);
uint32_t lcd_get_bcr(void);
uint32_t lcd_get_btr(void);
uint32_t lcd_get_ahbenr(void);

#endif
