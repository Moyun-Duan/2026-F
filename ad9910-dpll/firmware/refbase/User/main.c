#include "stm32f10x.h"
#include "./lcd/bsp_ili9341_lcd.h"
#include "lcd.h"
#include "app.h"

int main(void)
{
    lcd_init();       /* ref_lcd path first, before any other peripheral */
    app_hw_init();
    app_init();
    for (;;) {
        app_task();
    }
}
