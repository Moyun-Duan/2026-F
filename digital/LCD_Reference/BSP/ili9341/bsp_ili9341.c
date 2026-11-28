#include "bsp_ili9341.h"

/* -------- 底层读写 -------- */
static inline void ILI9341_WriteCmd(uint16_t cmd)   { ILI9341_CMD  = cmd;  }
static inline void ILI9341_WriteDat(uint16_t data)  { ILI9341_DATA = data; }

static void ILI9341_WriteReg(uint16_t reg, uint16_t val)
{
    ILI9341_WriteCmd(reg);
    ILI9341_WriteDat(val);
}

/* 读芯片 ID (0xD3)：连线/FSMC 时序正常时返回 0x9341 */
uint16_t ILI9341_ReadID(void)
{
    uint16_t id;
    ILI9341_WriteCmd(0xD3);
    (void)ILI9341_DATA;          /* dummy read */
    (void)ILI9341_DATA;          /* 0x00 */
    id  = (ILI9341_DATA & 0xFF) << 8;   /* 0x93 */
    id |= (ILI9341_DATA & 0xFF);        /* 0x41 */
    return id;
}

/* 设置 GRAM 读写窗口，并进入写像素模式(0x2C) */
void ILI9341_SetWindow(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1)
{
    ILI9341_WriteCmd(0x2A);                 /* 列地址 */
    ILI9341_WriteDat(x0 >> 8); ILI9341_WriteDat(x0 & 0xFF);
    ILI9341_WriteDat(x1 >> 8); ILI9341_WriteDat(x1 & 0xFF);
    ILI9341_WriteCmd(0x2B);                 /* 页地址 */
    ILI9341_WriteDat(y0 >> 8); ILI9341_WriteDat(y0 & 0xFF);
    ILI9341_WriteDat(y1 >> 8); ILI9341_WriteDat(y1 & 0xFF);
    ILI9341_WriteCmd(0x2C);                 /* 开始写 GRAM */
}

void ILI9341_DrawPixel(uint16_t x, uint16_t y, uint16_t color)
{
    if (x >= LCD_WIDTH || y >= LCD_HEIGHT) return;
    ILI9341_SetWindow(x, y, x, y);
    ILI9341_WriteDat(color);
}

void ILI9341_FillRect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint16_t color)
{
    uint32_t n = (uint32_t)w * h;
    if (x >= LCD_WIDTH || y >= LCD_HEIGHT) return;
    if (x + w > LCD_WIDTH)  w = LCD_WIDTH  - x;
    if (y + h > LCD_HEIGHT) h = LCD_HEIGHT - y;
    n = (uint32_t)w * h;
    ILI9341_SetWindow(x, y, x + w - 1, y + h - 1);
    while (n--) ILI9341_WriteDat(color);
}

void ILI9341_Clear(uint16_t color)
{
    ILI9341_FillRect(0, 0, LCD_WIDTH, LCD_HEIGHT, color);
}

void ILI9341_DrawLine(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1, uint16_t color)
{
    int dx =  (x1 > x0) ? (x1 - x0) : (x0 - x1);
    int dy = -((y1 > y0) ? (y1 - y0) : (y0 - y1));
    int sx = (x0 < x1) ? 1 : -1;
    int sy = (y0 < y1) ? 1 : -1;
    int err = dx + dy, e2;
    for (;;) {
        ILI9341_DrawPixel(x0, y0, color);
        if (x0 == x1 && y0 == y1) break;
        e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
    }
}

void ILI9341_DrawCircle(uint16_t xc, uint16_t yc, uint16_t r, uint16_t color)
{
    int x = -r, y = 0, err = 2 - 2 * r;
    do {
        ILI9341_DrawPixel(xc - x, yc + y, color);
        ILI9341_DrawPixel(xc - y, yc - x, color);
        ILI9341_DrawPixel(xc + x, yc - y, color);
        ILI9341_DrawPixel(xc + y, yc + x, color);
        r = err;
        if (r <= y) err += ++y * 2 + 1;
        if (r > x || err > y) err += ++x * 2 + 1;
    } while (x < 0);
}

/* -------- 初始化 -------- */
void ILI9341_Init(void)
{
    /* 硬复位。若你的板子 LCD_RST 直接接 MCU 的 NRST（没有单独 GPIO），
       就把下面 3 行删掉，并且不用在 CubeMX 里配 LCD_RST 引脚。 */
    HAL_GPIO_WritePin(LCD_RST_GPIO_Port, LCD_RST_Pin, GPIO_PIN_RESET);
    HAL_Delay(20);
    HAL_GPIO_WritePin(LCD_RST_GPIO_Port, LCD_RST_Pin, GPIO_PIN_SET);
    HAL_Delay(120);

    /* 打开背光：本板背光为"低电平点亮"（RESET=亮）。
       复位后立刻点亮，这样整个初始化 + 彩条测试全程可见，方便排查。
       若你的板子实际是"高电平点亮"，把下面这行的 RESET 改成 SET。 */
    HAL_GPIO_WritePin(LCD_BL_GPIO_Port, LCD_BL_Pin, GPIO_PIN_RESET);

    ILI9341_WriteCmd(0x11);          /* Sleep Out */
    HAL_Delay(120);

    ILI9341_WriteCmd(0xCF); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0xC1); ILI9341_WriteDat(0x30);
    ILI9341_WriteCmd(0xED); ILI9341_WriteDat(0x64); ILI9341_WriteDat(0x03); ILI9341_WriteDat(0x12); ILI9341_WriteDat(0x81);
    ILI9341_WriteCmd(0xE8); ILI9341_WriteDat(0x85); ILI9341_WriteDat(0x10); ILI9341_WriteDat(0x7A);
    ILI9341_WriteCmd(0xCB); ILI9341_WriteDat(0x39); ILI9341_WriteDat(0x2C); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x34); ILI9341_WriteDat(0x02);
    ILI9341_WriteCmd(0xF7); ILI9341_WriteDat(0x20);
    ILI9341_WriteCmd(0xEA); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x00);

    ILI9341_WriteReg(0xC0, 0x1B);    /* Power Control 1 */
    ILI9341_WriteReg(0xC1, 0x01);    /* Power Control 2 */
    ILI9341_WriteCmd(0xC5); ILI9341_WriteDat(0x30); ILI9341_WriteDat(0x30);  /* VCOM */
    ILI9341_WriteReg(0xC7, 0xB7);    /* VCOM offset */

    /* MADCTL 0x36：显示方向 + 颜色顺序。
       0x48 = 竖屏(240x320) 且 BGR。
       若红蓝颠倒，把 0x48 改成 0x40（清 BGR 位）。
       想横屏改 0x28/0xE8，并把 LCD_WIDTH/HEIGHT 对调为 320/240。 */
    ILI9341_WriteReg(0x36, 0x48);
    ILI9341_WriteReg(0x3A, 0x55);    /* 像素格式 16bit / RGB565 */

    ILI9341_WriteCmd(0xB1); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x1A);  /* 帧率 */
    ILI9341_WriteCmd(0xB6); ILI9341_WriteDat(0x0A); ILI9341_WriteDat(0xA2);  /* 显示功能 */
    ILI9341_WriteReg(0xF2, 0x00);
    ILI9341_WriteReg(0x26, 0x01);    /* Gamma set */
    ILI9341_WriteCmd(0xE0);          /* 正 Gamma */
    ILI9341_WriteDat(0x0F); ILI9341_WriteDat(0x2A); ILI9341_WriteDat(0x28); ILI9341_WriteDat(0x08); ILI9341_WriteDat(0x0E);
    ILI9341_WriteDat(0x08); ILI9341_WriteDat(0x54); ILI9341_WriteDat(0xA9); ILI9341_WriteDat(0x43); ILI9341_WriteDat(0x0A);
    ILI9341_WriteDat(0x0F); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x00);
    ILI9341_WriteCmd(0xE1);          /* 负 Gamma */
    ILI9341_WriteDat(0x00); ILI9341_WriteDat(0x15); ILI9341_WriteDat(0x17); ILI9341_WriteDat(0x07); ILI9341_WriteDat(0x11);
    ILI9341_WriteDat(0x06); ILI9341_WriteDat(0x2B); ILI9341_WriteDat(0x56); ILI9341_WriteDat(0x3C); ILI9341_WriteDat(0x05);
    ILI9341_WriteDat(0x10); ILI9341_WriteDat(0x0F); ILI9341_WriteDat(0x3F); ILI9341_WriteDat(0x3F); ILI9341_WriteDat(0x0F);

    ILI9341_WriteCmd(0x29);          /* Display ON */
    HAL_Delay(20);

    ILI9341_Clear(BLACK);
}
