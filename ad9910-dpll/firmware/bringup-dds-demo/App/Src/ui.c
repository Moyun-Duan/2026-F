#include "ui.h"
#include "app.h"
#include "lcd.h"
#include "lcd/bsp_xpt2046_lcd.h"
#include "lcd/bsp_ili9341_lcd.h"
#include <stdio.h>
#include <string.h>

/* 驱动里有定义、但 GBK 头文件没给原型，这里补声明，不改厂商文件 */
extern uint8_t XPT2046_TouchDetect(void);

#define BTN_W         76
#define BTN_H         28
#define BTN_X(i)      (int16_t)(2 + 80 * (i))

#define ROW_FREQ_Y    40
#define ROW_AMP_Y     92
#define ROW_PHS_Y     144
#define ROW_SYS_Y     172

#define VAL_FREQ_Y    16
#define VAL_AMP_Y     68
#define VAL_PHS_Y     120
#define RB_Y1         206
#define RB_Y2         224
#define TXT_W         316u      /* 文本行擦底宽度：2..318，不与按钮行重叠 */

#define COL_BTN       LCD_DGRAY
#define COL_HDR       LCD_CYAN
#define COL_SUB       LCD_GRAY

typedef void (*btn_fn)(int32_t arg);

typedef struct {
    int16_t      y;
    uint8_t      col;
    uint8_t      dyn;
    const char  *label;
    btn_fn       fn;
    int32_t      arg;
} btn_t;

static uint8_t s_dirty = 1u;
static uint8_t s_was_pressed;

static const char *sys_label(int32_t arg)
{
    const dds_t *d = dds_get();

    switch (arg) {
        case 0: return (d->mult == 2u) ? "OUT=x2 IN" : "OUT=x1 IN";
        case 1: return (d->fsys >= 900000000.0f) ? "FSYS 1G" : "FSYS 500M";
        case 2: return "TOUCH CAL";
        default: return (d->mute != 0u) ? "MUTED" : "RUN";
    }
}

static void b_freq(int32_t arg)  { dds_nudge_f_in(arg); }
static void b_amp(int32_t arg)   { dds_set_amp((uint8_t)arg); }
static void b_phase(int32_t arg) { dds_set_pow_deg((float)arg); }

static void b_sys(int32_t arg)
{
    const dds_t *d = dds_get();

    switch (arg) {
        case 0: dds_set_mult((d->mult == 1u) ? 2u : 1u); break;
        case 1: dds_set_fsys((d->fsys >= 900000000.0f) ? DDS_FSYS_500M : DDS_FSYS_1G); break;
        case 2:
            Calibrate_or_Get_TouchParaWithFlash(LCD_SCAN_MODE, 1u);
            ui_draw_static();
            break;
        default: dds_set_mute((d->mute == 0u) ? 1u : 0u); break;
    }
}

static const btn_t s_btn[16] = {
    { ROW_FREQ_Y, 0, 0, "-10k",    b_freq,  -10000 },
    { ROW_FREQ_Y, 1, 0, "-100",    b_freq,    -100 },
    { ROW_FREQ_Y, 2, 0, "+100",    b_freq,     100 },
    { ROW_FREQ_Y, 3, 0, "+10k",    b_freq,   10000 },

    { ROW_AMP_Y,  0, 0, "2 div",   b_amp,        0 },
    { ROW_AMP_Y,  1, 0, "4 div",   b_amp,        1 },
    { ROW_AMP_Y,  2, 0, "6 div",   b_amp,        2 },
    { ROW_AMP_Y,  3, 0, "8 div",   b_amp,        3 },

    { ROW_PHS_Y,  0, 0, "0 deg",   b_phase,      0 },
    { ROW_PHS_Y,  1, 0, "90 deg",  b_phase,     90 },
    { ROW_PHS_Y,  2, 0, "180 deg", b_phase,    180 },
    { ROW_PHS_Y,  3, 0, "270 deg", b_phase,    270 },

    { ROW_SYS_Y,  0, 1, 0,         b_sys,        0 },
    { ROW_SYS_Y,  1, 1, 0,         b_sys,        1 },
    { ROW_SYS_Y,  2, 1, 0,         b_sys,        2 },
    { ROW_SYS_Y,  3, 1, 0,         b_sys,        3 }
};

static void btn_draw(const btn_t *b)
{
    const char *text = (b->dyn != 0u) ? sys_label(b->arg) : b->label;
    int16_t x = BTN_X(b->col);
    int16_t tx = (int16_t)(x + (BTN_W - (int16_t)(strlen(text) * 8u)) / 2);
    int16_t ty = (int16_t)(b->y + (BTN_H - 16u) / 2);

    lcd_fill_rect((uint16_t)x, (uint16_t)b->y, BTN_W, BTN_H, COL_BTN);
    lcd_draw_string((uint16_t)tx, (uint16_t)ty, text, &Font8x16, LCD_WHITE, COL_BTN);
}

void ui_draw_static(void)
{
    uint8_t i;

    lcd_fill_rect(0, 0, LCD_WIDTH, LCD_HEIGHT, LCD_BLACK);
    lcd_draw_string(2, 0, "2026F AD9910 DDS DEMO", &Font8x16, COL_HDR, LCD_BLACK);
    for (i = 0; i < 16u; i++) {
        btn_draw(&s_btn[i]);
    }
    s_dirty = 1u;
}

static void ui_draw_values(void)
{
    const dds_t *d = dds_get();
    double real = (double)d->ftw * (double)d->fsys / 4294967296.0;
    unsigned long rhz = (unsigned long)real;
    unsigned long rc = (unsigned long)((real - (double)rhz) * 100.0);
    float deg = dds_pow_deg();
    int   ddeg = (int)deg;
    unsigned div2 = ((d->cfr3 & 0x00008000u) == 0u) ? 2u : 1u;

    /* 每行先擦底再画：字符串长度会变（如 100000-200000 -> 1000-2000），
       不擦会留下上一行的残字 */
    lcd_fill_rect(2, VAL_FREQ_Y, TXT_W, 24u, LCD_BLACK);
    lcd_printf(2, VAL_FREQ_Y, &Font16x24, LCD_WHITE, LCD_BLACK,
               "F %lu->%lu Hz", (unsigned long)d->f_in, (unsigned long)d->f_out);

    lcd_fill_rect(2, VAL_AMP_Y, TXT_W, 24u, LCD_BLACK);
    lcd_printf(2, VAL_AMP_Y, &Font16x24, LCD_WHITE, LCD_BLACK,
               "A %u div ASF %04X", (unsigned)((d->amp_idx + 1u) * 2u), (unsigned)d->asf);

    lcd_fill_rect(2, VAL_PHS_Y, TXT_W, 24u, LCD_BLACK);
    lcd_printf(2, VAL_PHS_Y, &Font16x24, LCD_WHITE, LCD_BLACK,
               "P %d.%03d POW %04X", ddeg,
               (int)((deg - (float)ddeg) * 1000.0f), (unsigned)d->pow_word);

    lcd_fill_rect(2, RB_Y1, TXT_W, 16u, LCD_BLACK);
    lcd_printf(2, RB_Y1, &Font8x16, COL_SUB, LCD_BLACK,
               "FTW %08lX CFR3 %08lX fsys %luM",
               (unsigned long)d->ftw, (unsigned long)d->cfr3,
               (unsigned long)(d->fsys / 1000000.0f));

    lcd_fill_rect(2, RB_Y2, TXT_W, 16u, LCD_BLACK);
    lcd_printf(2, RB_Y2, &Font8x16, COL_SUB, LCD_BLACK,
               "real %lu.%02lu Hz  %luM x%u /%u  %s",
               rhz, rc, (unsigned long)(DDS_F_REF / 1000000.0f),
               (unsigned)DDS_PLL_N, div2,
               (d->mute != 0u) ? "MUTE" : "RUN");
}

static void ui_hit_test(int16_t x, int16_t y)
{
    uint8_t i;

    for (i = 0; i < 16u; i++) {
        int16_t bx = BTN_X(s_btn[i].col);

        if ((x >= bx) && (x < (int16_t)(bx + BTN_W)) &&
            (y >= s_btn[i].y) && (y < (int16_t)(s_btn[i].y + BTN_H))) {
            s_btn[i].fn(s_btn[i].arg);
            if (s_btn[i].dyn != 0u) {
                btn_draw(&s_btn[i]);
            }
            return;
        }
    }
}

void ui_invalidate(void)
{
    s_dirty = 1u;
}

void ui_init(void)
{
    XPT2046_Init();
    Calibrate_or_Get_TouchParaWithFlash(LCD_SCAN_MODE, 0u);
    ui_draw_static();
}

static void touch_poll(void)
{
    strType_XPT2046_Coordinate pt;

    if (XPT2046_TouchDetect() == TOUCH_PRESSED) {
        if (XPT2046_Get_TouchedPoint(&pt, strXPT2046_TouchPara) != 0u) {
            if (s_was_pressed == 0u) {
                ui_hit_test(pt.x, pt.y);
            }
            s_was_pressed = 1u;
        }
    } else {
        s_was_pressed = 0u;
    }
}

void ui_task(void)
{
    static uint32_t s_last_poll;
    uint32_t now = app_ms();

    if (s_dirty != 0u) {
        s_dirty = 0u;
        ui_draw_values();
    }

    /* XPT2046_TouchDetect 的去抖计数（DURIATION_TIME=2）是按“每 10 ms 调一次”
       设计的；自由运行的主循环会把它压成 0 延时，PENIRQ 毛刺就会当成一次点击，
       所以这里按 10 ms 节流。 */
    if ((now - s_last_poll) < TOUCH_POLL_MS) {
        return;
    }
    s_last_poll = now;
    touch_poll();
}
