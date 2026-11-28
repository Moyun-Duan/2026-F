#include "dpll.h"
#include "ad9910.h"
#include "stm32f1xx_hal.h"
#include <stddef.h>

#define DPLL_KP 0.35f
#define DPLL_DEADBAND_DEG 0.30f
#define DPLL_LOCK_DEG 1.0f
#define DPLL_LOCK_MS 200u
#define DPLL_UPDATE_HZ 10000.0f
#define REF_TICK_MIN 20u
#define REF_TICK_MAX 3600000u
#define REF_STALE_MS 50u

static struct {
    uint32_t timer_hz;
    uint32_t sysclk_hz;
    uint32_t last_ccr_x;
    uint32_t last_capture_ms;
    uint32_t period_ticks;
    uint32_t decim;
    uint32_t dec_cnt;
    uint32_t ref_count;
    uint32_t lock_start_ms;
    uint32_t ftw;
    uint16_t pow_word;
    uint16_t asf;
    uint8_t mode;
    uint8_t amplitude_div;
    uint8_t n;
    uint8_t first;
    uint8_t enabled;
    uint8_t armed;
    uint8_t pending_write;
    uint8_t signal_ok;
    uint8_t locked;
    uint8_t lock_timing;
    float f_ref;
    float f_ref_raw;
    float e_filt;
    float pow_deg;
    float target_deg;
} g;

static float wrap180(float e) {
    while (e >= 180.0f) e -= 360.0f;
    while (e < -180.0f) e += 360.0f;
    return e;
}

static float wrap360(float p) {
    while (p >= 360.0f) p -= 360.0f;
    while (p < 0.0f) p += 360.0f;
    return p;
}

static float absf(float value) {
    return value < 0.0f ? -value : value;
}

static uint16_t asf_for_div(uint8_t div) {
    if (div < 2u) div = 2u;
    if (div > 8u) div = 8u;
    return (uint16_t)(((uint32_t)AD9910_FULL_SCALE_ASF * div + 4u) / 8u);
}

static uint32_t target_ftw(void) {
    double value;
    if (g.f_ref < 1.0f || g.sysclk_hz == 0u) return g.ftw;
    value = (double)g.f_ref * (double)g.n * 4294967296.0 / (double)g.sysclk_hz;
    if (value <= 0.0) return 0u;
    if (value >= 4294967040.0) return 4294967040u;
    return (uint32_t)(value + 0.5);
}

static void set_decim(void) {
    float ratio = g.f_ref / DPLL_UPDATE_HZ;
    uint32_t value = (uint32_t)(ratio + 0.999f);
    if (value < 1u) value = 1u;
    if (value > 10u) value = 10u;
    g.decim = value;
}

void dpll_init(uint32_t timer_hz, uint32_t sysclk_hz) {
    g.timer_hz = timer_hz;
    g.sysclk_hz = sysclk_hz;
    g.last_ccr_x = 0u;
    g.last_capture_ms = 0u;
    g.period_ticks = 0u;
    g.decim = 1u;
    g.dec_cnt = 0u;
    g.ref_count = 0u;
    g.lock_start_ms = 0u;
    g.ftw = 0u;
    g.pow_word = 0u;
    g.asf = asf_for_div(8u);
    g.mode = DPLL_OFF;
    g.amplitude_div = 8u;
    g.n = 1u;
    g.first = 1u;
    g.enabled = 0u;
    g.armed = 0u;
    g.pending_write = 0u;
    g.signal_ok = 0u;
    g.locked = 0u;
    g.lock_timing = 0u;
    g.f_ref = 0.0f;
    g.f_ref_raw = 0.0f;
    g.e_filt = 0.0f;
    g.pow_deg = 0.0f;
    g.target_deg = 0.0f;
}

void dpll_set_mode(dpll_mode mode) {
    if ((uint8_t)mode == g.mode) return;
    g.mode = (uint8_t)mode;
    g.enabled = mode == DPLL_CIRCLE || mode == DPLL_INFINITY;
    g.n = mode == DPLL_INFINITY ? 2u : 1u;
    g.target_deg = mode == DPLL_CIRCLE ? 90.0f : 0.0f;
    g.e_filt = 0.0f;
    g.locked = 0u;
    g.lock_timing = 0u;
    g.armed = 0u;
    g.pending_write = 0u;
    if (g.enabled) {
        g.pow_deg = wrap360(360.0f - g.target_deg);
        if (g.f_ref >= 1.0f && g.sysclk_hz != 0u) {
            g.ftw = target_ftw();
            g.armed = 1u;
            g.pending_write = 1u;
        }
    }
}

void dpll_set_amplitude(uint8_t amplitude_div) {
    if (amplitude_div != 2u && amplitude_div != 4u &&
        amplitude_div != 6u && amplitude_div != 8u) return;
    g.amplitude_div = amplitude_div;
    g.asf = asf_for_div(amplitude_div);
    if (g.enabled) g.pending_write = 1u;
}

void dpll_on_capture(uint32_t ccr_x, uint32_t ccr_y) {
    uint32_t period;
    float f_raw;
    float t_dds;
    float delay;
    float error;
    uint32_t now = HAL_GetTick();

    g.last_capture_ms = now;
    if (g.first) {
        g.last_ccr_x = ccr_x;
        g.first = 0u;
        return;
    }

    period = ccr_x - g.last_ccr_x;
    g.last_ccr_x = ccr_x;
    g.ref_count++;

    if (period < REF_TICK_MIN || period > REF_TICK_MAX) {
        g.signal_ok = 0u;
        g.locked = 0u;
        g.armed = 0u;
        g.first = 1u;
        return;
    }

    g.period_ticks = period;
    g.signal_ok = 1u;
    f_raw = (float)g.timer_hz / (float)period;
    g.f_ref_raw = f_raw;

    if (g.f_ref < 1.0f) {
        g.f_ref = f_raw;
        g.e_filt = 0.0f;
        set_decim();
        if (g.enabled && g.sysclk_hz != 0u) {
            g.ftw = target_ftw();
            g.armed = 1u;
            g.pending_write = 1u;
        }
    } else {
        g.f_ref += 0.20f * (f_raw - g.f_ref);
        if ((g.ref_count & 0x3Fu) == 0u) set_decim();
    }

    if (!g.enabled) return;

    g.dec_cnt++;
    if (g.dec_cnt < g.decim) return;
    g.dec_cnt = 0u;

    t_dds = (float)period / (float)g.n;
    if (t_dds < 1.0f) return;

    delay = (float)(int32_t)(ccr_y - ccr_x);
    while (delay < 0.0f) delay += t_dds;
    while (delay >= t_dds) delay -= t_dds;
    error = wrap180((delay * 360.0f) / t_dds - g.target_deg);
    g.e_filt += 0.5f * (error - g.e_filt);

    {
        uint32_t next_ftw = target_ftw();
        int32_t delta = (int32_t)(next_ftw - g.ftw);
        if (delta > 8 || delta < -8) {
            g.ftw = next_ftw;
            g.pending_write = 1u;
        }
    }

    if (absf(g.e_filt) > DPLL_DEADBAND_DEG) {
        g.pow_deg = wrap360(g.pow_deg + DPLL_KP * g.e_filt);
        g.pow_word = (uint16_t)((g.pow_deg * 65536.0f / 360.0f) + 0.5f);
        g.pending_write = 1u;
    }
    g.armed = 1u;
}

void dpll_task(uint32_t now_ms) {
    if ((uint32_t)(now_ms - g.last_capture_ms) > REF_STALE_MS) {
        g.signal_ok = 0u;
        g.locked = 0u;
        g.armed = 0u;
        g.first = 1u;
        g.e_filt = 0.0f;
        return;
    }
    if (!g.enabled || !g.signal_ok || !g.armed) {
        g.locked = 0u;
        g.lock_timing = 0u;
        return;
    }

    if (absf(g.e_filt) < DPLL_LOCK_DEG) {
        if (!g.lock_timing) {
            g.lock_timing = 1u;
            g.lock_start_ms = now_ms;
        } else if ((uint32_t)(now_ms - g.lock_start_ms) >= DPLL_LOCK_MS) {
            g.locked = 1u;
        }
    } else {
        g.locked = 0u;
        g.lock_timing = 0u;
    }

    if (g.pending_write) {
        g.pending_write = 0u;
        g.pow_word = (uint16_t)((g.pow_deg * 65536.0f / 360.0f) + 0.5f);
        if (!ad9910_write_profile_fast(g.asf, g.pow_word, g.ftw)) {
            g.locked = 0u;
            g.lock_timing = 0u;
        }
    }
}

void dpll_get_sample(dpll_sample *out) {
    if (out == NULL) return;
    out->reference_millihz = g.f_ref >= 1.0f ?
        (uint32_t)(g.f_ref * 1000.0f + 0.5f) : 0u;
    out->timestamp_ms = g.last_capture_ms;
    out->phase_error_mdeg = (int32_t)(g.e_filt * 1000.0f);
    out->ftw = g.ftw;
    out->pow_word = g.pow_word;
    out->asf = g.asf;
    out->n = g.n;
    out->signal_ok = g.signal_ok;
    out->locked = g.locked;
}