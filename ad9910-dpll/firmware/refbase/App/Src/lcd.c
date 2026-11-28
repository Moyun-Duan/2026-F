#include "lcd.h"
#include "app_config.h"
#include "lcd/bsp_ili9341_lcd.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static uint16_t s_w = LCD_WIDTH;
static uint16_t s_h = LCD_HEIGHT;

extern uint16_t lcdid;

volatile uint8_t g_lcd_stage;

static void lcd_busy(volatile uint32_t n)
{
    while (n-- != 0u) {
    }
}

void lcd_backlight(bool on)
{
    ILI9341_BackLed_Control(on ? ENABLE : DISABLE);
}

void lcd_init(void)
{
    g_lcd_stage = 1u;
    ILI9341_Init();
    g_lcd_stage = 4u;
    ILI9341_GramScan(3u);
    s_w = LCD_WIDTH;
    s_h = LCD_HEIGHT;
    g_lcd_stage = 5u;
    lcd_clear(LCD_BLACK);
#if (LCD_BOOT_TEST != 0)
    lcd_fill_rect(0, 0, s_w, s_h, LCD_RED);   lcd_busy(2000000u);
    lcd_fill_rect(0, 0, s_w, s_h, LCD_GREEN); lcd_busy(2000000u);
    lcd_fill_rect(0, 0, s_w, s_h, LCD_BLUE);  lcd_busy(2000000u);
    lcd_clear(LCD_BLACK);
#endif
    g_lcd_stage = 6u;
}

void lcd_clear(uint16_t color)
{
    lcd_fill_rect(0, 0, s_w, s_h, color);
}

void lcd_fill_rect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint16_t color)
{
    if ((w == 0u) || (h == 0u) || (x >= s_w) || (y >= s_h)) {
        return;
    }
    if ((x + w) > s_w) {
        w = (uint16_t)(s_w - x);
    }
    if ((y + h) > s_h) {
        h = (uint16_t)(s_h - y);
    }
    LCD_SetBackColor(color);
    ILI9341_Clear(x, y, w, h);
}

void lcd_draw_char(uint16_t x, uint16_t y, char c, sFONT *font, uint16_t fg, uint16_t bg)
{
    if (font == NULL) {
        return;
    }
    if (((x + font->Width) > s_w) || ((y + font->Height) > s_h)) {
        return;
    }
    if ((c < 32) || (c > 126)) {
        c = '?';
    }
    LCD_SetFont(font);
    LCD_SetTextColor(fg);
    LCD_SetBackColor(bg);
    ILI9341_DispChar_EN(x, y, c);
}

void lcd_draw_string(uint16_t x, uint16_t y, const char *s, sFONT *font, uint16_t fg, uint16_t bg)
{
    if ((s == NULL) || (font == NULL)) {
        return;
    }
    while (*s != '\0') {
        if ((x + font->Width) > s_w) {
            break;
        }
        lcd_draw_char(x, y, *s, font, fg, bg);
        x = (uint16_t)(x + font->Width);
        s++;
    }
}

void lcd_printf(uint16_t x, uint16_t y, sFONT *font, uint16_t fg, uint16_t bg,
                const char *fmt, ...)
{
    char buf[64];
    va_list ap;

    va_start(ap, fmt);
    (void)vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    lcd_draw_string(x, y, buf, font, fg, bg);
}

uint16_t lcd_width(void)  { return s_w; }
uint16_t lcd_height(void) { return s_h; }
uint16_t lcd_get_id(void) { return lcdid; }
uint8_t  lcd_get_stage(void) { return g_lcd_stage; }
uint32_t lcd_get_bcr(void) { return FSMC_Bank1->BTCR[0]; }
uint32_t lcd_get_btr(void) { return FSMC_Bank1->BTCR[1]; }
uint32_t lcd_get_ahbenr(void) { return RCC->AHBENR; }
