#include "bsp_xpt2046.h"
#include "bsp_ili9341.h"   /* 为了 LCD_WIDTH / LCD_HEIGHT */

/* ---- 引脚操作宏（引用 CubeMX 生成的标签） ---- */
#define T_CS_H()    HAL_GPIO_WritePin(T_CS_GPIO_Port,   T_CS_Pin,   GPIO_PIN_SET)
#define T_CS_L()    HAL_GPIO_WritePin(T_CS_GPIO_Port,   T_CS_Pin,   GPIO_PIN_RESET)
#define T_SCK_H()   HAL_GPIO_WritePin(T_SCK_GPIO_Port,  T_SCK_Pin,  GPIO_PIN_SET)
#define T_SCK_L()   HAL_GPIO_WritePin(T_SCK_GPIO_Port,  T_SCK_Pin,  GPIO_PIN_RESET)
#define T_MOSI_H()  HAL_GPIO_WritePin(T_MOSI_GPIO_Port, T_MOSI_Pin, GPIO_PIN_SET)
#define T_MOSI_L()  HAL_GPIO_WritePin(T_MOSI_GPIO_Port, T_MOSI_Pin, GPIO_PIN_RESET)
#define T_MISO()    HAL_GPIO_ReadPin (T_MISO_GPIO_Port, T_MISO_Pin)
#define T_PEN()     HAL_GPIO_ReadPin (T_PEN_GPIO_Port,  T_PEN_Pin)

/* XPT2046 通道命令：0xD0=读X, 0x90=读Y（12bit 模式） */
#define CMD_X   0xD0
#define CMD_Y   0x90

/* ============================================================
 * 触摸标定：屏幕坐标 = k * 原始AD + b
 *   k/b 由 XPT2046_Calibrate() 现场点两个十字标定得到（精确）。
 *   下面是上电默认端点值（X 方向已按实测校正），未标定时也能大致响应。
 *   端点含义：屏幕该坐标处对应的原始 AD 值。
 * ============================================================ */
#define X_AD_AT_0     200.0f   /* 屏幕 x=0   处的原始值 */
#define X_AD_AT_MAX  3900.0f   /* 屏幕 x=239 处的原始值 */
#define Y_AD_AT_0     200.0f   /* 屏幕 y=0   处的原始值 */
#define Y_AD_AT_MAX  3900.0f   /* 屏幕 y=319 处的原始值 */

/* 运行时标定系数（XPT2046_Init 赋默认值，标定后被 XPT2046_Calibrate 覆盖）。
   非 static：方便用调试器 Watch 窗口读出来后写死到代码里。 */
float g_touch_kx, g_touch_bx, g_touch_ky, g_touch_by;
/* 最近一次标定两个角点的原始 AD 值：g_touch_raw[点][0=X,1=Y]，供调试器查看 */
uint16_t g_touch_raw[2][2];

static void xpt_delay(void) { volatile int i = 8; while (i--) {} }

/* 软件 SPI：发 8 位命令，回读 12 位结果 */
static uint16_t XPT2046_RW(uint8_t cmd)
{
    uint16_t data = 0;
    uint8_t i;

    T_SCK_L();
    for (i = 0; i < 8; i++) {                 /* 发送命令，MSB 先出 */
        (cmd & 0x80) ? T_MOSI_H() : T_MOSI_L();
        cmd <<= 1;
        xpt_delay();
        T_SCK_H(); xpt_delay();
        T_SCK_L();
    }
    xpt_delay();                              /* BUSY 一个周期 */
    T_SCK_H(); xpt_delay(); T_SCK_L();

    for (i = 0; i < 12; i++) {                /* 读回 12 位 */
        data <<= 1;
        T_SCK_H(); xpt_delay();
        if (T_MISO()) data |= 0x01;
        T_SCK_L(); xpt_delay();
    }
    return data;
}

/* 读一路通道，取中值滤波（读多次去掉极值求平均），提升稳定性 */
static uint16_t XPT2046_ReadFilter(uint8_t cmd)
{
    uint16_t buf[7], t;
    uint8_t i, j;

    T_CS_L();
    for (i = 0; i < 7; i++) buf[i] = XPT2046_RW(cmd);
    T_CS_H();

    for (i = 0; i < 6; i++)                    /* 冒泡排序取中值 */
        for (j = 0; j < 6 - i; j++)
            if (buf[j] > buf[j + 1]) { t = buf[j]; buf[j] = buf[j + 1]; buf[j + 1] = t; }

    return (buf[2] + buf[3] + buf[4]) / 3;     /* 取中间 3 个平均 */
}

void XPT2046_Init(void)
{
    T_CS_H();
    T_SCK_L();

    /* 由默认端点算出默认 k/b，标定前也能大致响应 */
    g_touch_kx = (float)(LCD_WIDTH  - 1) / (X_AD_AT_MAX - X_AD_AT_0);
    g_touch_bx = -g_touch_kx * X_AD_AT_0;
    g_touch_ky = (float)(LCD_HEIGHT - 1) / (Y_AD_AT_MAX - Y_AD_AT_0);
    g_touch_by = -g_touch_ky * Y_AD_AT_0;
}

uint8_t XPT2046_IsPressed(void)
{
    return (T_PEN() == GPIO_PIN_RESET) ? 1 : 0;   /* PENIRQ 低电平=按下 */
}

uint16_t XPT2046_ReadRawX(void) { return XPT2046_ReadFilter(CMD_X); }
uint16_t XPT2046_ReadRawY(void) { return XPT2046_ReadFilter(CMD_Y); }

uint8_t XPT2046_GetPoint(TouchPoint *p)
{
    float ax, ay;
    int   sx, sy;

    if (!XPT2046_IsPressed()) return 0;

    ax = (float)XPT2046_ReadRawX();
    ay = (float)XPT2046_ReadRawY();

    if (!XPT2046_IsPressed()) return 0;        /* 读完再确认仍按着，防抖 */

    /* 线性映射到屏幕坐标（系数来自标定） */
    sx = (int)(g_touch_kx * ax + g_touch_bx);
    sy = (int)(g_touch_ky * ay + g_touch_by);

    if (sx < 0) sx = 0; if (sx > LCD_WIDTH  - 1) sx = LCD_WIDTH  - 1;
    if (sy < 0) sy = 0; if (sy > LCD_HEIGHT - 1) sy = LCD_HEIGHT - 1;

    p->x = (uint16_t)sx;
    p->y = (uint16_t)sy;
    return 1;
}

/* ============================================================
 * 标定值持久化到内部 Flash（掉电不丢，标定一次永久精准）
 *   F103VET6 = 512KB Flash，页大小 2KB，用最后一页存标定结构。
 *   用户代码远用不到最后一页，不会冲突。
 * ============================================================ */
#define CAL_FLASH_ADDR   0x0807F800U    /* 最后一页(2KB)起始地址 */
#define CAL_MAGIC        0xCA11B0ADU     /* 有效标志 */

typedef struct {
    uint32_t magic;
    float    kx, bx, ky, by;
} TouchCal;

/* 把当前系数写入 Flash（先解锁→擦最后一页→按字写入→上锁） */
static void cal_save_flash(void)
{
    TouchCal c;
    const uint32_t *w = (const uint32_t *)&c;
    FLASH_EraseInitTypeDef er = {0};
    uint32_t perr = 0, addr = CAL_FLASH_ADDR, i;

    c.magic = CAL_MAGIC;
    c.kx = g_touch_kx; c.bx = g_touch_bx;
    c.ky = g_touch_ky; c.by = g_touch_by;

    HAL_FLASH_Unlock();
    er.TypeErase   = FLASH_TYPEERASE_PAGES;
    er.PageAddress = CAL_FLASH_ADDR;
    er.NbPages     = 1;
    HAL_FLASHEx_Erase(&er, &perr);
    for (i = 0; i < sizeof(TouchCal) / 4; i++) {
        HAL_FLASH_Program(FLASH_TYPEPROGRAM_WORD, addr, w[i]);
        addr += 4;
    }
    HAL_FLASH_Lock();
}

/* 从 Flash 载入标定值，成功返回 1 */
static uint8_t cal_load_flash(void)
{
    const TouchCal *c = (const TouchCal *)CAL_FLASH_ADDR;
    if (c->magic != CAL_MAGIC) return 0;
    g_touch_kx = c->kx; g_touch_bx = c->bx;
    g_touch_ky = c->ky; g_touch_by = c->by;
    return 1;
}

/* -------- 精确标定：依次点两个十字（左上、右下） -------- */
static void cal_draw_cross(uint16_t cx, uint16_t cy, uint16_t color)
{
    ILI9341_DrawLine(cx - 12, cy, cx + 12, cy, color);
    ILI9341_DrawLine(cx, cy - 12, cx, cy + 12, color);
    ILI9341_DrawCircle(cx, cy, 6, color);
}

/* 等一次完整的"按下→读稳定值→松开" */
static void cal_read_point(uint16_t *rx, uint16_t *ry)
{
    while (!XPT2046_IsPressed()) {}      /* 等按下 */
    HAL_Delay(40);                       /* 消抖，等按稳 */
    *rx = XPT2046_ReadRawX();
    *ry = XPT2046_ReadRawY();
    while (XPT2046_IsPressed()) {}        /* 等松开 */
    HAL_Delay(40);
}

/* 屏幕依次显示左上、右下两个十字，用触摸笔尽量准地点在十字中心。
   两点标定即可确定 k/b（本屏 X/Y 未交换，只是方向问题，两点足够）。
   标定后系数立即生效；如需写死，可用调试器读 g_touch_kx/bx/ky/by 或 g_touch_raw。 */
void XPT2046_Calibrate(void)
{
    const uint16_t P[2][2] = {
        { 24,                 48                  },  /* 点1：左上 */
        { LCD_WIDTH - 1 - 24, LCD_HEIGHT - 1 - 48 }   /* 点2：右下 */
    };
    uint16_t i, rx, ry;
    float x1, y1, x2, y2, rx1, ry1, rx2, ry2;

    for (i = 0; i < 2; i++) {
        ILI9341_Clear(BLACK);
        cal_draw_cross(P[i][0], P[i][1], WHITE);
        cal_read_point(&rx, &ry);
        g_touch_raw[i][0] = rx;
        g_touch_raw[i][1] = ry;
        cal_draw_cross(P[i][0], P[i][1], GREEN);   /* 采到点变绿，作反馈 */
        HAL_Delay(250);
    }

    x1 = P[0][0]; y1 = P[0][1]; x2 = P[1][0]; y2 = P[1][1];
    rx1 = g_touch_raw[0][0]; ry1 = g_touch_raw[0][1];
    rx2 = g_touch_raw[1][0]; ry2 = g_touch_raw[1][1];

    if (rx2 != rx1) { g_touch_kx = (x2 - x1) / (rx2 - rx1); g_touch_bx = x1 - g_touch_kx * rx1; }
    if (ry2 != ry1) { g_touch_ky = (y2 - y1) / (ry2 - ry1); g_touch_by = y1 - g_touch_ky * ry1; }

    cal_save_flash();          /* 标定结果写入 Flash，掉电不丢 */
    ILI9341_Clear(BLACK);
}

/* 开机调用：Flash 里已有标定值就直接用（无需再点屏）；没有则做一次标定并存入 Flash。
   想强制重新标定：开机（复位）时按住屏幕不放。 */
void XPT2046_LoadOrCalibrate(void)
{
    if (cal_load_flash() && !XPT2046_IsPressed())
        return;                /* 已标定且开机没按屏 → 直接用存好的值 */
    XPT2046_Calibrate();       /* 首次标定或强制重标；内部会写 Flash */
}
