#include "lcd_test.h"
#include "bsp_ili9341.h"
#include "bsp_xpt2046.h"

static void ColorBars(void)
{
    const uint16_t c[] = {RED, GREEN, BLUE, WHITE, BLACK};
    uint8_t i;
    for (i = 0; i < 5; i++) {
        ILI9341_Clear(c[i]);
        HAL_Delay(500);
    }
}

static void Graphics(void)
{
    uint16_t i;
    ILI9341_Clear(BLACK);

    /* 顶部彩条 */
    ILI9341_FillRect(0,   0, LCD_WIDTH, 20, RED);
    ILI9341_FillRect(0,  20, LCD_WIDTH, 20, GREEN);
    ILI9341_FillRect(0,  40, LCD_WIDTH, 20, BLUE);
    ILI9341_FillRect(0,  60, LCD_WIDTH, 20, YELLOW);

    /* 边框 */
    ILI9341_DrawLine(0, 0, LCD_WIDTH - 1, 0, WHITE);
    ILI9341_DrawLine(0, LCD_HEIGHT - 1, LCD_WIDTH - 1, LCD_HEIGHT - 1, WHITE);
    ILI9341_DrawLine(0, 0, 0, LCD_HEIGHT - 1, WHITE);
    ILI9341_DrawLine(LCD_WIDTH - 1, 0, LCD_WIDTH - 1, LCD_HEIGHT - 1, WHITE);

    /* 同心圆 */
    for (i = 10; i < 100; i += 15)
        ILI9341_DrawCircle(LCD_WIDTH / 2, 200, i, CYAN);

    HAL_Delay(1500);
}

void LCD_Test(void)
{
    TouchPoint pt;

    ColorBars();
    Graphics();

    XPT2046_LoadOrCalibrate();   /* 有存档直接用；无存档(或开机按住屏)则标定并存 Flash */

    /* 触摸绘图区 */
    ILI9341_Clear(BLACK);
    ILI9341_FillRect(0, 0, LCD_WIDTH, 30, GRAY);   /* 顶部提示条 */

    while (1) {
        if (XPT2046_GetPoint(&pt)) {
            /* 在触摸点画个 5x5 实心方块 */
            ILI9341_FillRect(pt.x >= 2 ? pt.x - 2 : 0,
                             pt.y >= 2 ? pt.y - 2 : 0,
                             5, 5, GREEN);
        }
    }
}
