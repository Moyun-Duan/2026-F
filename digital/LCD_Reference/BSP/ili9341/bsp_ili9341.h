#ifndef __BSP_ILI9341_H
#define __BSP_ILI9341_H

/* CubeMX 会根据你在引脚上设置的 User Label 自动在 main.h 里生成
 * LCD_RST_Pin / LCD_RST_GPIO_Port / LCD_BL_Pin / LCD_BL_GPIO_Port 这些宏。
 * 所以本驱动直接引用 main.h，你只要在 CubeMX 里把引脚标签取成一样的名字即可，
 * 不用在这里改任何引脚——具体引脚号请对照《野火指南者原理图》。 */
#include "main.h"

/* ============================================================
 * FSMC 显存地址（关键）
 *   野火指南者用 FSMC 的 A16 作为 "数据/命令" 选择线(RS/DC)：
 *     A16 = 0  -> 写"命令/寄存器索引"     基址 0x60000000
 *     A16 = 1  -> 写/读"数据"             基址 0x60000000 + (1<<17) = 0x60020000
 *   NE1 作片选(CS)。若你在 CubeMX 里选的地址线不是 A16，
 *   请把 ILI9341_DATA 的地址改成 0x60000000 + (1 << (所选地址线号+1))。
 * ============================================================ */
#define ILI9341_CMD    (*((volatile uint16_t *)0x60000000U))   /* 写命令 */
#define ILI9341_DATA   (*((volatile uint16_t *)0x60020000U))   /* 写/读数据 */

/* 竖屏分辨率（240x320）。横屏请在 .c 里改 MADCTL 并把宽高对调。 */
#define LCD_WIDTH      240
#define LCD_HEIGHT     320

/* 常用颜色 (RGB565) */
#define BLACK      0x0000
#define WHITE      0xFFFF
#define RED        0xF800
#define GREEN      0x07E0
#define BLUE       0x001F
#define YELLOW     0xFFE0
#define CYAN       0x07FF
#define MAGENTA    0xF81F
#define GRAY       0x8410
#define ORANGE     0xFD20

void     ILI9341_Init(void);
void     ILI9341_SetWindow(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1);
void     ILI9341_Clear(uint16_t color);
void     ILI9341_DrawPixel(uint16_t x, uint16_t y, uint16_t color);
void     ILI9341_FillRect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint16_t color);
void     ILI9341_DrawLine(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1, uint16_t color);
void     ILI9341_DrawCircle(uint16_t xc, uint16_t yc, uint16_t r, uint16_t color);
uint16_t ILI9341_ReadID(void);   /* 正常应返回 0x9341，用来验证 FSMC 通信 */

#endif /* __BSP_ILI9341_H */
