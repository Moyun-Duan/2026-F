#include "dpll.h"
#include "ad9910.h"
#ifndef DPLL_HOST_TEST
#include "stm32f1xx_hal.h"
#endif

#define UPDATE_HZ 4000u
#define REF_MIN_HZ 1000u
#define REF_MAX_HZ 100000u
#define REF_STALE_MS 6u
#define FEEDBACK_TIMEOUT_MS 30u
#define RETRY_INTERVAL_MS 100u
#define REFERENCE_RESTART_MS 5u
#define LOCK_MS 200u
#define LOCK_FILTERED_DEG 1.0f
#define PHASE_DEADBAND_DEG 0.25f

/* Positive if the Y comparator reports the crossing later than X.
 * Set from the measured relative propagation delay, in nanoseconds. */
#ifndef DPLL_Y_MINUS_X_DELAY_NS
#define DPLL_Y_MINUS_X_DELAY_NS 0
#endif

/* Owned by the capture ISR. The main loop detaches a window under a short
 * interrupt mask. Only bounded integer operations run at the X edge rate. */
static volatile struct {
    uint32_t ticks, timestamp_ms, no_feedback_ticks;
    uint16_t count, x, y, y_period, previous_x_period;
    uint8_t primed, discontinuity;
} capture;

static struct {
    uint32_t timer_hz, capture_ticks, period_min, period_max, sysclk_hz;
    uint32_t feedback_ms, lock_start_ms, retry_at_ms;
    uint8_t retry_pending, lock_timing, amplitude_div;
    dpll_mode mode;
    double ftw_per_hz;
    float mean_period, error_filtered, pow_degrees, trim_hz;
    dpll_sample sample;
} loop;

typedef struct {
    uint32_t ticks, timestamp_ms, no_feedback_ticks;
    uint16_t count, x, y, y_period;
    uint8_t discontinuity;
} edge_window;

static uint32_t irq_lock(void) {
#ifndef DPLL_HOST_TEST
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    return primask;
#else
    return 0;
#endif
}

static void irq_restore(uint32_t primask) {
#ifndef DPLL_HOST_TEST
    __set_PRIMASK(primask);
#else
    (void)primask;
#endif
}

static float absolute(float value) { return value < 0.0f ? -value : value; }

static float wrap_phase(float phase) {
    while (phase >= 180.0f) phase -= 360.0f;
    while (phase < -180.0f) phase += 360.0f;
    return phase;
}

static bool phase_mode(void) {
    return loop.mode == DPLL_CIRCLE || loop.mode == DPLL_INFINITY;
}

static uint16_t phase_word(void) {
    float degrees = loop.pow_degrees;
    if (degrees < 0.0f) degrees += 360.0f;
    return (uint16_t)(uint32_t)(degrees * (65536.0f / 360.0f) + 0.5f);
}

static void invalidate_lock(void) {
    loop.sample.locked = 0;
    loop.lock_timing = 0;
}

static void stop_drive(void) {
    if (loop.sample.driving) {
        loop.sample.drive_ok = ad9910_write_profile_fast(0, loop.sample.pow_word, loop.sample.ftw);
        loop.sample.asf = 0;
        loop.sample.driving = 0;
    }
    loop.sample.feedback_ok = 0;
    invalidate_lock();
}

static void reset_phase(void) {
    loop.error_filtered = 0.0f;
    loop.sample.phase_error_mdeg = 0;
    loop.trim_hz = 0.0f;
    /* For a 90-degree lag, seed the DDS phase register to -90 degrees. */
    loop.pow_degrees = loop.mode == DPLL_CIRCLE ? -90.0f : 0.0f;
}

static void wait_to_retry(uint32_t now_ms, uint32_t delay_ms) {
    stop_drive();
    reset_phase();
    loop.retry_pending = 1u;
    loop.retry_at_ms = now_ms + delay_ms;
}

void dpll_init(uint32_t timer_hz, uint32_t sysclk_hz) {
    loop.timer_hz = timer_hz;
    loop.sysclk_hz = sysclk_hz;
    loop.ftw_per_hz = sysclk_hz ? 4294967296.0 / (double)sysclk_hz : 0.0;
    loop.capture_ticks = timer_hz / UPDATE_HZ;
    /* Capture rounding and relative board-clock error at the rated endpoints. */
    loop.period_min = timer_hz / REF_MAX_HZ;
    if (loop.period_min > 1u) loop.period_min -= 1u;
    loop.period_max = timer_hz / REF_MIN_HZ + timer_hz / (REF_MIN_HZ * 200u) + 1u;
    loop.mode = DPLL_OFF;
    loop.amplitude_div = 8u;
    loop.mean_period = 0.0f;
    loop.retry_pending = 0u;
    loop.sample = (dpll_sample){.n = 1u, .drive_ok = 1u};
    reset_phase();
    dpll_reset_capture();
    capture.discontinuity = 0;
}

void dpll_set_mode(dpll_mode mode) {
    if (mode == loop.mode) return;
    /* Synchronous handover. Once OFF, later task calls leave DDS to its owner. */
    stop_drive();
    loop.mode = mode;
    loop.sample.n = mode == DPLL_INFINITY ? 2u : 1u;
    loop.sample.drive_ok = !phase_mode() || loop.sysclk_hz != 0u;
    loop.retry_pending = 0u;
    reset_phase();
}

void dpll_set_amplitude(uint8_t amplitude_div) {
    if (amplitude_div >= 2u && amplitude_div <= 8u && (amplitude_div % 2u) == 0u)
        loop.amplitude_div = amplitude_div;
}

void dpll_reset_capture(void) {
    capture.primed = 0u;
    capture.discontinuity = 1u;
    capture.ticks = 0u;
    capture.count = 0u;
    capture.previous_x_period = 0u;
    capture.y_period = 0u;
    capture.no_feedback_ticks = 0u;
}

void dpll_on_capture(uint16_t ccr_x, uint16_t ccr_y, uint16_t y_period_ticks,
                     uint8_t feedback_edges, uint32_t now_ms) {
    uint16_t period = (uint16_t)(ccr_x - capture.x);
    uint32_t gap_ms = now_ms - capture.timestamp_ms;
    uint32_t previous = capture.previous_x_period;
    int32_t delta = (int32_t)period - (int32_t)previous;
    int32_t step_limit = (int32_t)(previous / 32u + 2u);
    if (capture.primed && (gap_ms > 2u || period < loop.period_min ||
        period > loop.period_max || (previous && (delta > step_limit || delta < -step_limit))))
        dpll_reset_capture();

    capture.x = ccr_x;
    capture.timestamp_ms = now_ms;
    if (!capture.primed) {
        capture.primed = 1u;
        return;
    }

    capture.previous_x_period = period;
    if (capture.count < UINT16_MAX) {
        capture.ticks += period;
        capture.count++;
    }
    if (feedback_edges && y_period_ticks) {
        capture.y = ccr_y;
        capture.y_period = y_period_ticks;
        capture.no_feedback_ticks = 0;
    } else {
        capture.no_feedback_ticks += period;
        if (capture.no_feedback_ticks > UINT16_MAX) {
            capture.no_feedback_ticks = UINT16_MAX;
            capture.y_period = 0;
        }
    }
}

static bool take_window(edge_window *window) {
    if (!capture.discontinuity && capture.ticks < loop.capture_ticks) return false;
    uint32_t primask = irq_lock();
    *window = (edge_window){
        capture.ticks, capture.timestamp_ms, capture.no_feedback_ticks,
        capture.count, capture.x, capture.y, capture.y_period, capture.discontinuity
    };
    capture.ticks = 0u;
    capture.count = 0u;
    capture.discontinuity = 0u;
    irq_restore(primask);
    return true;
}

static bool write_profile(float output_hz) {
    uint32_t ftw = (uint32_t)(output_hz * loop.ftw_per_hz + 0.5);
    uint16_t pow = phase_word();
    uint16_t asf = ad9910_asf_for_div((uint32_t)(output_hz * 1000.0f + 0.5f),
                                    loop.amplitude_div);
    if (loop.sample.driving && ftw == loop.sample.ftw &&
        pow == loop.sample.pow_word && asf == loop.sample.asf) return true;
    if (!ad9910_write_profile_fast(asf, pow, ftw)) {
        stop_drive();
        loop.sample.drive_ok = 0u;
        return false;
    }
    loop.sample.ftw = ftw;
    loop.sample.pow_word = pow;
    loop.sample.asf = asf;
    loop.sample.driving = 1u;
    return true;
}

static bool phase_error(const edge_window *window, float expected_period, float *error) {
    if (window->y_period == 0u) return false;
    if (absolute((float)window->y_period - expected_period) > 2.0f + 0.025f * expected_period)
        return false;
    /* An interrupt can see a Y edge a few ticks after X. Signed modular
     * subtraction handles that case and the 16-bit counter wrap. */
    uint16_t delta = (uint16_t)(window->x - window->y);
    int32_t age = delta < 0x8000u ? delta : (int32_t)delta - 65536;
    if ((float)window->no_feedback_ticks > 2.0f * expected_period ||
        (float)age > 1.1f * expected_period || (float)age < -0.45f * expected_period)
        return false;
    const float target = loop.mode == DPLL_CIRCLE ? 90.0f : 0.0f;
    const float calibrated_delay = (float)DPLL_Y_MINUS_X_DELAY_NS * 1e-9f * loop.timer_hz;
    *error = wrap_phase(-360.0f * ((float)age + calibrated_delay) / expected_period - target);
    return true;
}

static void update_loop(const edge_window *window, float ref_hz, float elapsed_s,
                        uint32_t now_ms) {
    float output_hz = loop.sample.n * ref_hz;
    if (!loop.sample.drive_ok) return;
    if (loop.retry_pending) {
        if ((int32_t)(now_ms - loop.retry_at_ms) < 0) return;
        loop.retry_pending = 0u;
    }
    if (!loop.sample.driving) {
        /* Y feedback sits after the output stage and needs a short excitation
         * interval before the PLL can measure an edge. */
        loop.feedback_ms = now_ms;
        (void)write_profile(output_hz);
        return;
    }

    float error;
    float expected_period = loop.mean_period / loop.sample.n;
    loop.sample.feedback_ok = phase_error(window, expected_period, &error);
    if (!loop.sample.feedback_ok) {
        invalidate_lock();
        if ((uint32_t)(now_ms - loop.feedback_ms) >= FEEDBACK_TIMEOUT_MS)
            wait_to_retry(now_ms, RETRY_INTERVAL_MS);
        return;
    }
    loop.feedback_ms = now_ms;

    /* Compare wrapped phase before smoothing. An unwrapped moving average
     * would cancel samples either side of a half-period and could false-lock. */
    loop.error_filtered = wrap_phase(loop.error_filtered
        + 0.5f * wrap_phase(error - loop.error_filtered));
    float error_abs = absolute(loop.error_filtered);
    loop.sample.phase_error_mdeg = (int32_t)(loop.error_filtered * 1000.0f);

    if (error_abs > PHASE_DEADBAND_DEG) {
        /* The phase command damps the loop. Frequency trim removes residual
         * phase drift due to independent STM32 and DDS clocks. */
        loop.pow_degrees = wrap_phase(loop.pow_degrees + 200.0f * elapsed_s * loop.error_filtered);
        loop.trim_hz += 18000.0f * elapsed_s * loop.error_filtered / 360.0f;
        float limit = 0.005f * output_hz;
        if (loop.trim_hz > limit) loop.trim_hz = limit;
        if (loop.trim_hz < -limit) loop.trim_hz = -limit;
    }

    if (!write_profile(output_hz + loop.trim_hz)) return;
    float resolution_deg = 360.0f / expected_period;
    float lock_threshold = LOCK_FILTERED_DEG + 0.5f * resolution_deg;
    if (error_abs < lock_threshold && absolute(error) <= LOCK_FILTERED_DEG + resolution_deg) {
        if (!loop.lock_timing) {
            loop.lock_timing = 1u;
            loop.lock_start_ms = now_ms;
        } else if ((uint32_t)(now_ms - loop.lock_start_ms) >= LOCK_MS) {
            loop.sample.locked = 1u;
        }
    } else {
        invalidate_lock();
    }
}

void dpll_task(uint32_t now_ms) {
    edge_window window;
    bool received = take_window(&window);
    /* TIM2 may publish an edge after the caller sampled SysTick. */
    if (received && window.count && (int32_t)(now_ms - window.timestamp_ms) < 0)
        now_ms = window.timestamp_ms;
    bool fresh = received && window.count &&
        (uint32_t)(now_ms - window.timestamp_ms) < REF_STALE_MS;
    if ((received && window.discontinuity) || (!fresh && loop.sample.signal_ok &&
        (uint32_t)(now_ms - loop.sample.timestamp_ms) >= REF_STALE_MS)) {
        loop.mean_period = 0.0f;
        loop.sample.signal_ok = 0u;
        loop.sample.reference_millihz = 0u;
        if (phase_mode()) wait_to_retry(now_ms, REFERENCE_RESTART_MS);
    }
    if (!fresh || !window.ticks || !loop.timer_hz) return;

    float period = (float)window.ticks / window.count;
    float elapsed_s = (float)window.ticks / (float)loop.timer_hz;
    if (elapsed_s > 0.005f) elapsed_s = 0.005f;
    if (loop.mean_period == 0.0f) loop.mean_period = period;
    else loop.mean_period += 35.0f * elapsed_s * (period - loop.mean_period);
    float ref_hz = (float)loop.timer_hz / loop.mean_period;
    uint32_t millihz = (uint32_t)(ref_hz * 1000.0f + 0.5f);
    /* Report nominal endpoint values in range within the input capture guard.
     * The loop continues to use the unclamped measured period. */
    if (millihz < REF_MIN_HZ * 1000u) millihz = REF_MIN_HZ * 1000u;
    if (millihz > REF_MAX_HZ * 1000u) millihz = REF_MAX_HZ * 1000u;
    loop.sample.reference_millihz = millihz;
    loop.sample.timestamp_ms = window.timestamp_ms;
    loop.sample.signal_ok = 1u;
    if (phase_mode()) update_loop(&window, ref_hz, elapsed_s, now_ms);
}

void dpll_get_sample(dpll_sample *out) {
    if (out) *out = loop.sample;
}
