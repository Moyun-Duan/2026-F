#include "ui.h"
#include "app.h"
#include "dpll.h"
#include "lcd.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

typedef enum { PAGE_MAIN = 0, PAGE_SETTINGS } ui_page_t;

typedef struct {
    uint8_t  raw_last;
    uint8_t  stable;
    uint8_t  pressed;
    uint8_t  long_fired;
    uint32_t t_change;
    uint32_t t_down;
} key_t;

static ui_page_t s_page = PAGE_MAIN;
static uint8_t   s_sel = 0u;
static uint8_t   s_dirty = 1u;
static uint8_t   s_was_locked = 0u;
static uint32_t  s_last_draw = 0u;
static uint32_t  s_last_status = 0u;
static uint32_t  s_beep_until = 0u;
static key_t     s_k1;
static key_t     s_k2;
static dpll_snapshot_t s_snap;

static uint8_t key_scan(key_t *k, GPIO_TypeDef *port, uint16_t pin, uint32_t now)
{
    uint8_t raw = (GPIO_ReadInputDataBit(port, pin) == Bit_RESET) ? 1u : 0u;

    if (raw != k->raw_last) {
        k->raw_last = raw;
        k->t_change = now;
    }
    if (((now - k->t_change) >= KEY_DEBOUNCE_MS) && (k->stable != raw)) {
        k->stable = raw;
        if (raw != 0u) {
            k->pressed = 1u;
            k->t_down = now;
            k->long_fired = 0u;
        } else {
            uint8_t short_event = (k->pressed != 0u) && (k->long_fired == 0u);
            k->pressed = 0u;
            if (short_event) {
                return 1u;
            }
        }
    }
    if ((k->pressed != 0u) && (k->long_fired == 0u) &&
        ((now - k->t_down) >= KEY_LONG_MS)) {
        k->long_fired = 1u;
        return 2u;
    }
    return 0u;
}

static void set_leds(uint8_t r, uint8_t g, uint8_t b)
{
    if (r != 0u) { GPIO_ResetBits(LED_PORT, LED_R_PIN); } else { GPIO_SetBits(LED_PORT, LED_R_PIN); }
    if (g != 0u) { GPIO_ResetBits(LED_PORT, LED_G_PIN); } else { GPIO_SetBits(LED_PORT, LED_G_PIN); }
    if (b != 0u) { GPIO_ResetBits(LED_PORT, LED_B_PIN); } else { GPIO_SetBits(LED_PORT, LED_B_PIN); }
}

void ui_beep(uint16_t ms)
{
    GPIO_SetBits(BEEP_PORT, BEEP_PIN);
    s_beep_until = app_ms() + ms;
}

static const char *mode_text(const dpll_snapshot_t *s)
{
    static char buf[16];
    if (s->mode == DPLL_MODE_DOUBLE) {
        return "DOUBLE";
    }
    if (s->mode == DPLL_MODE_AMP) {
        (void)snprintf(buf, sizeof(buf), "AMP %udiv", (unsigned)((s->amp_index + 1u) * 2u));
        return buf;
    }
    return "QUAD";
}

static void draw_main_static(void)
{
    lcd_fill_rect(0, 0, LCD_WIDTH, LCD_HEIGHT, LCD_BLACK);
    lcd_draw_string(8, 4, "2026F DPLL", &Font16x24, LCD_CYAN, LCD_BLACK);
    lcd_draw_string(8, 36, "MODE", &Font16x24, LCD_GRAY, LCD_BLACK);
    lcd_draw_string(8, 68, "fX", &Font16x24, LCD_GRAY, LCD_BLACK);
    lcd_draw_string(8, 96, "fY", &Font16x24, LCD_GRAY, LCD_BLACK);
    lcd_draw_string(8, 124, "ERR", &Font16x24, LCD_GRAY, LCD_BLACK);
    lcd_draw_string(8, 152, "TGT", &Font16x24, LCD_GRAY, LCD_BLACK);
    lcd_draw_string(8, 184, "ASF ----  FTW --------", &Font8x16, LCD_DGRAY, LCD_BLACK);
    lcd_draw_string(8, 202, "POW ----  TRIM +0.0", &Font8x16, LCD_DGRAY, LCD_BLACK);
    lcd_draw_string(8, 220, "K1 MODE  K2 AMP  HOLD K1 SET", &Font8x16, LCD_DGRAY, LCD_BLACK);
}

static void draw_main_values(const dpll_snapshot_t *s)
{
    uint32_t hz = (uint32_t)(s->f_ref + 0.5f);
    uint32_t fy = (uint32_t)(s->f_ref * (float)s->n + 0.5f);
    int32_t e100 = (int32_t)(s->phase_err * 100.0f);
    int32_t t10 = (int32_t)(s->trim * 10.0f);
    int32_t ae;

    if (e100 > 9999) { e100 = 9999; }
    if (e100 < -9999) { e100 = -9999; }
    ae = abs(e100);

    lcd_fill_rect(80, 36, 140, 24, LCD_BLACK);
    lcd_draw_string(80, 36, mode_text(s), &Font16x24, LCD_WHITE, LCD_BLACK);

    lcd_fill_rect(48, 68, 150, 24, LCD_BLACK);
    lcd_printf(48, 68, &Font16x24, LCD_WHITE, LCD_BLACK, "%lu Hz", (unsigned long)hz);

    lcd_fill_rect(48, 96, 150, 24, LCD_BLACK);
    lcd_printf(48, 96, &Font16x24, LCD_WHITE, LCD_BLACK, "%lu Hz", (unsigned long)fy);

    lcd_fill_rect(48, 124, 190, 24, LCD_BLACK);
    lcd_printf(48, 124, &Font16x24,
               (ae < 100) ? LCD_GREEN : LCD_YELLOW, LCD_BLACK,
               "%c%ld.%02ld deg",
               (e100 < 0) ? '-' : '+',
               (long)(ae / 100), (long)(ae % 100));

    {
        int32_t tg10 = (int32_t)(s->target_deg * 10.0f);
        lcd_fill_rect(48, 152, 190, 24, LCD_BLACK);
        lcd_printf(48, 152, &Font16x24, LCD_WHITE, LCD_BLACK,
                   "TGT %c%ld.%01ld",
                   (tg10 < 0) ? '-' : '+',
                   (long)(abs(tg10) / 10), (long)(abs(tg10) % 10));
    }

    lcd_fill_rect(176, 4, 140, 24, LCD_BLACK);
    if (s->signal_ok == 0u) {
        lcd_draw_string(176, 4, "NO SIG", &Font16x24, LCD_RED, LCD_BLACK);
    } else if (s->locked != 0u) {
        lcd_draw_string(176, 4, "LOCKED", &Font16x24, LCD_GREEN, LCD_BLACK);
    } else {
        lcd_draw_string(176, 4, "UNLOCK", &Font16x24, LCD_YELLOW, LCD_BLACK);
    }

    lcd_fill_rect(8, 184, 304, 16, LCD_BLACK);
    lcd_printf(8, 184, &Font8x16, LCD_WHITE, LCD_BLACK,
               "ASF %04X  FTW %08lX",
               (unsigned)s->asf, (unsigned long)s->ftw);
    lcd_fill_rect(8, 202, 304, 16, LCD_BLACK);
    lcd_printf(8, 202, &Font8x16, LCD_WHITE, LCD_BLACK,
               "POW %04X  TRIM %c%ld.%01ld",
               (unsigned)s->pow_word,
               (t10 < 0) ? '-' : '+',
               (long)(abs(t10) / 10), (long)(abs(t10) % 10));
}

static void draw_settings(void)
{
    settings_t st;
    int32_t tq10, td10, g1000, mhz;
    uint8_t i;
    const char *names[5] = { "TRIM Q", "TRIM D", "GAIN", "FSYS", "SAVE & EXIT" };

    app_get_settings(&st);
    tq10 = (int32_t)(st.trim_q * 10.0f);
    td10 = (int32_t)(st.trim_d * 10.0f);
    g1000 = (int32_t)(st.gain * 1000.0f + 0.5f);
    mhz = (int32_t)(st.fsys / 1000000.0f + 0.5f);

    lcd_fill_rect(0, 0, LCD_WIDTH, LCD_HEIGHT, LCD_BLACK);
    lcd_draw_string(8, 4, "SETTINGS", &Font16x24, LCD_CYAN, LCD_BLACK);
    lcd_draw_string(8, 220, "K1 NEXT  K2 +/-  HOLD K2 -  K1-L EXIT",
                    &Font8x16, LCD_DGRAY, LCD_BLACK);

    for (i = 0; i < 5u; i++) {
        uint16_t y = (uint16_t)(40u + 30u * i);
        uint16_t bg = (i == s_sel) ? LCD_BLUE : LCD_BLACK;
        uint16_t fg = (i == s_sel) ? LCD_WHITE : LCD_GRAY;
        lcd_fill_rect(8, y, 304, 22, bg);
        lcd_draw_string(16, (uint16_t)(y + 3), names[i], &Font8x16, fg, bg);
    }

    lcd_printf(200, 43, &Font8x16, LCD_WHITE, (s_sel == 0) ? LCD_BLUE : LCD_BLACK,
               "%c%ld.%01ld", (tq10 < 0) ? '-' : '+',
               (long)(abs(tq10) / 10), (long)(abs(tq10) % 10));
    lcd_printf(200, 73, &Font8x16, LCD_WHITE, (s_sel == 1) ? LCD_BLUE : LCD_BLACK,
               "%c%ld.%01ld", (td10 < 0) ? '-' : '+',
               (long)(abs(td10) / 10), (long)(abs(td10) % 10));
    lcd_printf(200, 103, &Font8x16, LCD_WHITE, (s_sel == 2) ? LCD_BLUE : LCD_BLACK,
               "%ld.%03ld", (long)(g1000 / 1000), (long)(g1000 % 1000));
    lcd_printf(200, 133, &Font8x16, LCD_WHITE, (s_sel == 3) ? LCD_BLUE : LCD_BLACK,
               "%ld MHz", (long)mhz);
    if (s_sel == 4) {
        lcd_draw_string(200, 163, "PRESS K2", &Font8x16, LCD_YELLOW, LCD_BLUE);
    }
}

static void enter_settings(void)
{
    s_page = PAGE_SETTINGS;
    s_sel = 0u;
    s_dirty = 1u;
}

static void leave_settings(void)
{
    s_page = PAGE_MAIN;
    s_dirty = 1u;
    draw_main_static();
    s_last_draw = 0u;
}

static void settings_step(int8_t dir)
{
    settings_t st;
    app_get_settings(&st);
    switch (s_sel) {
        case 0: {
            float v = st.trim_q + dir * 0.1f;
            if (v > 20.0f) v = 20.0f;
            if (v < -20.0f) v = -20.0f;
            app_set_trim_q(v);
            break;
        }
        case 1: {
            float v = st.trim_d + dir * 0.1f;
            if (v > 20.0f) v = 20.0f;
            if (v < -20.0f) v = -20.0f;
            app_set_trim_d(v);
            break;
        }
        case 2: {
            float v = st.gain + dir * 0.005f;
            if (v > 1.200f) v = 1.200f;
            if (v < 0.500f) v = 0.500f;
            app_set_gain(v);
            break;
        }
        case 3: {
            float v = (st.fsys >= 900000000.0f) ? AD_FSYS_500M : AD_FSYS_1G;
            app_set_fsys(v);
            break;
        }
        default:
            break;
    }
    s_dirty = 1u;
}

static void handle_key1(uint8_t ev)
{
    if (s_page == PAGE_MAIN) {
        if (ev == 1u) {
            uint8_t m = dpll_get_mode();
            m = (uint8_t)((m + 1u) % 3u);
            app_set_mode(m);
            s_dirty = 1u;
        } else {
            enter_settings();
        }
    } else {
        if (ev == 1u) {
            s_sel = (uint8_t)((s_sel + 1u) % 5u);
            s_dirty = 1u;
        } else {
            leave_settings();
        }
    }
}

static void handle_key2(uint8_t ev)
{
    if (s_page == PAGE_MAIN) {
        if (ev == 1u) {
            uint8_t a = (uint8_t)((dpll_get_amp() + 1u) & 3u);
            app_set_amp(a);
            s_dirty = 1u;
        } else {
            app_save_settings();
            ui_beep(80);
        }
    } else {
        if (s_sel == 4u) {
            if (ev == 1u) {
                app_save_settings();
                ui_beep(80);
                leave_settings();
            }
        } else if (ev == 1u) {
            settings_step(1);
        } else {
            settings_step(-1);
        }
    }
}

void ui_init(void)
{
    lcd_fill_rect(0, 0, LCD_WIDTH, LCD_HEIGHT, LCD_BLACK);
    lcd_draw_string(24, 70, "2026F LISSAJOUS CTRL", &Font16x24, LCD_CYAN, LCD_BLACK);
    lcd_draw_string(24, 110, "AD9910 + STM32 DPLL", &Font8x16, LCD_WHITE, LCD_BLACK);
    lcd_draw_string(24, 130, "FW " APP_FW_VERSION "  BASIC 1-4", &Font8x16, LCD_GRAY, LCD_BLACK);
    app_delay_ms(500u);
    draw_main_static();
    s_last_draw = 0u;
    set_leds(0, 0, 0);
}

void ui_task(void)
{
    uint32_t now = app_ms();
    uint8_t e1 = key_scan(&s_k1, KEY1_PORT, KEY1_PIN, now);
    uint8_t e2 = key_scan(&s_k2, KEY2_PORT, KEY2_PIN, now);

    if (e1 != 0u) {
        handle_key1(e1);
    }
    if (e2 != 0u) {
        handle_key2(e2);
    }

    if (s_beep_until != 0u) {
        if (now >= s_beep_until) {
            GPIO_ResetBits(BEEP_PORT, BEEP_PIN);
            s_beep_until = 0u;
        }
    }

    if ((s_last_status == 0u) || ((now - s_last_status) >= 100u)) {
        dpll_get_snapshot(&s_snap);
        s_last_status = now;
    }

    if (s_page == PAGE_MAIN) {
        if ((s_dirty != 0u) || ((now - s_last_draw) >= UI_PERIOD_MS)) {
            draw_main_values(&s_snap);
            s_last_draw = now;
            s_dirty = 0u;
        }
        if ((s_was_locked == 0u) && (s_snap.locked != 0u)) {
            ui_beep(60);
        }
        s_was_locked = s_snap.locked;
    } else {
        if (s_dirty != 0u) {
            draw_settings();
            s_dirty = 0u;
        }
        s_was_locked = 0u;
    }

    if (s_snap.signal_ok == 0u) {
        set_leds(1, 0, 0);
    } else if (s_snap.locked != 0u) {
        set_leds(0, 1, 0);
    } else {
        set_leds(0, 0, 1);
    }
}
