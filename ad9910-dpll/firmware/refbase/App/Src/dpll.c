#include "dpll.h"
#include "ad9910.h"

typedef struct {
    uint8_t  mode;
    uint8_t  amp_index;
    uint8_t  n;
    uint8_t  locked;
    uint8_t  signal_ok;
    uint8_t  first;
    uint8_t  dds_seen;
    uint8_t  force_write;
    uint8_t  armed;
    uint32_t ref_count;
    uint32_t last_capture_tick;
    uint32_t last_ref;
    uint32_t period_ticks;
    uint32_t decim;
    uint32_t dec_cnt;
    uint32_t lock_cnt;
    uint32_t ftw;
    uint16_t asf;
    uint16_t pow_word;
    float    f_ref;
    float    f_ref_raw;
    float    e_filt;
    float    pow_deg;
    float    target_deg;
    float    trim_q;
    float    trim_d;
    float    trim_q_slope;
    float    trim_d_slope;
    float    gain;
    float    fsys;
} dpll_state_t;

static volatile dpll_state_t g;

static float wrap180(float e)
{
    while (e >= 180.0f) {
        e -= 360.0f;
    }
    while (e < -180.0f) {
        e += 360.0f;
    }
    return e;
}

static float wrap360(float p)
{
    while (p >= 360.0f) {
        p -= 360.0f;
    }
    while (p < 0.0f) {
        p += 360.0f;
    }
    return p;
}

static uint16_t asf_full(void)
{
    float v = 16383.0f * g.gain;
    if (v > 16383.0f) {
        v = 16383.0f;
    }
    if (v < 0.0f) {
        v = 0.0f;
    }
    return (uint16_t)(v + 0.5f);
}

static uint16_t asf_for_amp(uint8_t idx)
{
    float v = (float)(idx + 1u) * 4096.0f * g.gain;
    if (v > 16383.0f) {
        v = 16383.0f;
    }
    if (v < 0.0f) {
        v = 0.0f;
    }
    return (uint16_t)(v + 0.5f);
}

static void apply_asf(void)
{
    if (g.armed == 0u) {
        g.asf = 0u;
        return;
    }
    if (g.mode == DPLL_MODE_AMP) {
        g.asf = asf_for_amp(g.amp_index);
    } else {
        g.asf = asf_full();
    }
}

static uint32_t target_ftw(void)
{
    float f_out = g.f_ref * (float)g.n;
    float v = f_out * (4294967296.0f / g.fsys);
    if (v < 0.0f) {
        v = 0.0f;
    }
    if (v > 4294967040.0f) {
        v = 4294967040.0f;
    }
    return (uint32_t)(v + 0.5f);
}

static void write_profile(void)
{
    ad9910_set_profile(g.asf, g.pow_word, g.ftw);
}

static void recalc_target(void)
{
    float fk = g.f_ref / 100000.0f;
    if (g.mode == DPLL_MODE_DOUBLE) {
        g.n = 2u;
        g.target_deg = wrap360(g.trim_d + g.trim_d_slope * fk);
    } else {
        g.n = 1u;
        g.target_deg = wrap360(90.0f + g.trim_q + g.trim_q_slope * fk);
    }
}

void dpll_init(void)
{
    g.mode = DPLL_MODE_QUAD;
    g.amp_index = 3u;
    g.n = 1u;
    g.locked = 0u;
    g.signal_ok = 0u;
    g.first = 1u;
    g.dds_seen = 0u;
    g.force_write = 1u;
    g.armed = 0u;
    g.ref_count = 0u;
    g.last_capture_tick = app_ms();
    g.last_ref = 0u;
    g.period_ticks = 0u;
    g.decim = 1u;
    g.dec_cnt = 0u;
    g.lock_cnt = 0u;
    g.ftw = 0u;
    g.asf = 0u;
    g.pow_word = 0u;
    g.f_ref = 0.0f;
    g.f_ref_raw = 0.0f;
    g.e_filt = 0.0f;
    g.pow_deg = 270.0f;
    g.target_deg = 90.0f;
    g.trim_q = 0.0f;
    g.trim_d = 0.0f;
    g.trim_q_slope = 0.0f;
    g.trim_d_slope = 0.0f;
    g.gain = 1.0f;
    g.fsys = AD_FSYS_1G;
    recalc_target();
    g.pow_deg = wrap360(360.0f - g.target_deg);
    apply_asf();
}

void dpll_start(void)
{
    TIM_ITConfig(TIM2, TIM_IT_CC3, ENABLE);
    TIM_Cmd(TIM2, ENABLE);
}

void dpll_kick(void)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    if (g.armed != 0u) {
        g.pow_word = (uint16_t)((g.pow_deg * 65536.0f / 360.0f) + 0.5f);
        write_profile();
        g.force_write = 0u;
    }
    __set_PRIMASK(primask);
}

void dpll_pause(void)
{
    TIM_ITConfig(TIM2, TIM_IT_CC3, DISABLE);
}

void dpll_resume(void)
{
    g.first = 1u;
    g.e_filt = 0.0f;
    g.lock_cnt = 0u;
    g.locked = 0u;
    g.last_capture_tick = app_ms();
    g.force_write = 1u;
    TIM_ITConfig(TIM2, TIM_IT_CC3, ENABLE);
    TIM_Cmd(TIM2, ENABLE);
}

static void set_decim(void)
{
    float f = g.f_ref;
    if (f < (DPLL_UPDATE_HZ * 1.5f)) {
        g.decim = 1u;
    } else if (f < (DPLL_UPDATE_HZ * 2.5f)) {
        g.decim = 2u;
    } else if (f < (DPLL_UPDATE_HZ * 3.5f)) {
        g.decim = 3u;
    } else if (f < (DPLL_UPDATE_HZ * 4.5f)) {
        g.decim = 4u;
    } else if (f < (DPLL_UPDATE_HZ * 5.5f)) {
        g.decim = 5u;
    } else if (f < (DPLL_UPDATE_HZ * 6.5f)) {
        g.decim = 6u;
    } else if (f < (DPLL_UPDATE_HZ * 7.5f)) {
        g.decim = 7u;
    } else if (f < (DPLL_UPDATE_HZ * 8.5f)) {
        g.decim = 8u;
    } else {
        g.decim = 10u;
    }
}

void dpll_on_capture(uint32_t ccr3, uint32_t ccr4)
{
    uint32_t period;
    float f_raw;
    float t_dds;
    float delay;
    float target;
    float e;
    int32_t dds_age;

    g.last_capture_tick = app_ms();

    if (g.first != 0u) {
        g.last_ref = ccr3;
        g.first = 0u;
        return;
    }

    period = ccr3 - g.last_ref;
    g.last_ref = ccr3;
    g.ref_count++;

    if ((period < REF_TICK_MIN) || (period > REF_TICK_MAX)) {
        g.signal_ok = 0u;
        g.locked = 0u;
        g.first = 1u;
        return;
    }
    g.period_ticks = period;
    g.signal_ok = 1u;

    f_raw = REF_TIMER_HZ / (float)period;
    g.f_ref_raw = f_raw;
    if (g.f_ref < 1.0f) {
        g.f_ref = f_raw;
        g.e_filt = 0.0f;
        g.ftw = target_ftw();
        g.armed = 1u;
        apply_asf();
        g.pow_word = (uint16_t)((g.pow_deg * 65536.0f / 360.0f) + 0.5f);
        write_profile();   /* unmute without waiting for a DDS edge */
        g.force_write = 0u;
        set_decim();
    } else {
        g.f_ref += 0.20f * (f_raw - g.f_ref);
        if ((g.ref_count & 0x3Fu) == 0u) {
            set_decim();
        }
    }

    /* Silent CH4 capture: latest DDS zero crossing. */
    dds_age = (int32_t)(ccr3 - ccr4);
    if (dds_age > (int32_t)(2u * period)) {
        g.dds_seen = 0u;
        g.signal_ok = 0u;
        return;
    }
    g.dds_seen = 1u;

    g.dec_cnt++;
    if (g.dec_cnt < g.decim) {
        return;
    }
    g.dec_cnt = 0u;

    recalc_target();
    target = g.target_deg;

    t_dds = (float)period / (float)g.n;
    if (t_dds < 1.0f) {
        return;
    }

    /* Signed delay of the DDS edge relative to the REF edge, folded into one
       DDS period. */
    delay = fmodf((float)(int32_t)(ccr4 - ccr3), t_dds);
    if (delay < 0.0f) {
        delay += t_dds;
    }
    e = (delay * 360.0f) / t_dds - target;
    e = wrap180(e);
    g.e_filt += 0.5f * (e - g.e_filt);

    /* Feed-forward frequency; refresh the tuning word when it drifts. */
    {
        uint32_t ftw_new = target_ftw();
        int32_t diff = (int32_t)(ftw_new - g.ftw);
        if ((diff > 8) || (diff < -8)) {
            g.ftw = ftw_new;
            g.force_write = 1u;
        }
    }

    if (fabsf(g.e_filt) > DPLL_DEADBAND_DEG) {
        g.pow_deg = wrap360(g.pow_deg + DPLL_KP * g.e_filt);
        g.force_write = 1u;
    }

    if (g.force_write != 0u) {
        g.pow_word = (uint16_t)((g.pow_deg * 65536.0f / 360.0f) + 0.5f);
        write_profile();
        g.force_write = 0u;
    }
}

void dpll_task(void)
{
    uint32_t now = app_ms();

    if ((now - g.last_capture_tick) > 50u) {
        g.signal_ok = 0u;
        g.locked = 0u;
        g.lock_cnt = 0u;
        g.first = 1u;
        g.e_filt = 0.0f;
        return;
    }
    if (g.signal_ok == 0u) {
        g.lock_cnt = 0u;
        g.locked = 0u;
        return;
    }
    if (fabsf(g.e_filt) < DPLL_LOCK_DEG) {
        if (g.lock_cnt < (DPLL_LOCK_MS / 10u)) {
            g.lock_cnt++;
        }
    } else {
        g.lock_cnt = 0u;
        g.locked = 0u;
    }
    if (g.lock_cnt >= (DPLL_LOCK_MS / 10u)) {
        g.locked = 1u;
    }
}

void dpll_set_mode(uint8_t mode)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    if (mode > DPLL_MODE_AMP) {
        mode = DPLL_MODE_QUAD;
    }
    g.mode = mode;
    recalc_target();
    g.n = (mode == DPLL_MODE_DOUBLE) ? 2u : 1u;
    g.pow_deg = wrap360(360.0f - g.target_deg);
    g.pow_word = (uint16_t)((g.pow_deg * 65536.0f / 360.0f) + 0.5f);
    g.e_filt = 0.0f;
    g.locked = 0u;
    g.lock_cnt = 0u;
    apply_asf();
    if (g.f_ref > 1.0f) {
        g.ftw = target_ftw();
    }
    g.force_write = 1u;
    g.dec_cnt = 0u;
    __set_PRIMASK(primask);
}

void dpll_set_amp(uint8_t idx)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    if (idx > 3u) {
        idx = 3u;
    }
    g.amp_index = idx;
    apply_asf();
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

void dpll_set_trim_q(float deg)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    g.trim_q = deg;
    recalc_target();
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

void dpll_set_trim_d(float deg)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    g.trim_d = deg;
    recalc_target();
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

void dpll_set_trim_q_slope(float deg_per_100k)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    g.trim_q_slope = deg_per_100k;
    recalc_target();
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

void dpll_set_trim_d_slope(float deg_per_100k)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    g.trim_d_slope = deg_per_100k;
    recalc_target();
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

void dpll_set_gain(float gain)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    g.gain = gain;
    apply_asf();
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

void dpll_set_fsys(float fsys)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    g.fsys = fsys;
    if (g.f_ref > 1.0f) {
        g.ftw = target_ftw();
    }
    g.force_write = 1u;
    __set_PRIMASK(primask);
}

uint8_t dpll_get_mode(void) { return g.mode; }
uint8_t dpll_get_amp(void) { return g.amp_index; }
float   dpll_get_trim_q(void) { return g.trim_q; }
float   dpll_get_trim_d(void) { return g.trim_d; }
float   dpll_get_gain(void) { return g.gain; }
float   dpll_get_fsys(void) { return g.fsys; }

void dpll_get_snapshot(dpll_snapshot_t *out)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    out->mode = g.mode;
    out->amp_index = g.amp_index;
    out->locked = g.locked;
    out->signal_ok = g.signal_ok;
    out->n = g.n;
    out->f_ref = g.f_ref;
    out->phase_err = g.e_filt;
    out->pow_deg = g.pow_deg;
    out->target_deg = g.target_deg;
    out->trim = (g.mode == DPLL_MODE_DOUBLE) ? g.trim_d : g.trim_q;
    out->gain = g.gain;
    out->fsys = g.fsys;
    out->ftw = g.ftw;
    out->asf = g.asf;
    out->pow_word = g.pow_word;
    out->ref_count = g.ref_count;
    out->period_ticks = g.period_ticks;
    __set_PRIMASK(primask);
}
