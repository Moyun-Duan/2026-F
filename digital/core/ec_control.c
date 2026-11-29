#include "ec_control.h"
#include <string.h>

#define VISUAL_MAX_AGE_MS 150u
#define WIRE_MAX_AGE_MS 200u
#define AUTO_DEADLINE_MS 10000u
#define VERIFY_MS 300u
#define HOLD_MS 5000u

static bool in_range(uint32_t millihz) {
    return millihz >= 1000000u && millihz <= 100000000u;
}
static uint32_t magnitude(int32_t value) {
    return value < 0 ? (uint32_t)(-(int64_t)value) : (uint32_t)value;
}
static int32_t wrap_phase(int32_t value) {
    while (value >= 180000) value -= 360000;
    while (value < -180000) value += 360000;
    return value;
}
static int32_t clamp(int32_t value, int32_t low, int32_t high) {
    if (value < low) return low;
    return value > high ? high : value;
}
static void fault(ec_app *app, ec_fault reason) {
    app->state = EC_FAULT;
    app->fault = reason;
    app->output.enabled = false;
    app->output.route = EC_OUTPUT_OFF;
    app->hold_qualified = false;
}
static void probe(ec_app *app) {
    app->state = EC_AUTO_ACQUIRE;
    app->verified_frames = 0;
    app->hold_qualified = false;
    app->output.enabled = false;
    app->output.route = EC_OUTPUT_PROBE;
    app->output.reference_millihz = 0;
    app->output.output_millihz = 0;
    app->output.phase_mdeg = app->output.shape == EC_CIRCLE ? 90000 : 0;
    app->output.amplitude_gain_permille = 1000;
    app->visual_trim_millihz = 0;
}

static void acquire(ec_app *app, uint32_t now_ms) {
    probe(app);
    app->acquisition_start_ms = now_ms;
}

void ec_app_init(ec_app *app, ec_capabilities caps) {
    memset(app, 0, sizeof(*app));
    app->caps = caps;
    app->output.amplitude_div = 8;
    app->output.amplitude_gain_permille = 1000;
}

void ec_app_stop(ec_app *app) {
    ec_capabilities caps = app->caps;
    ec_app_init(app, caps);
}

bool ec_app_set_amplitude(ec_app *app, uint8_t div) {
    if (app->automatic && app->state != EC_OFF && app->state != EC_FAULT) return false;
    if (div != 2 && div != 4 && div != 6 && div != 8) return false;
    if (app->output.route == EC_OUTPUT_WIRED && app->output.shape == EC_DIRECT && div != 8u)
        return false;
    app->output.amplitude_div = div;
    return true;
}

bool ec_app_start(ec_app *app, ec_shape shape, bool automatic, uint32_t now_ms) {
    uint8_t amplitude = app->output.amplitude_div;
    if ((unsigned)shape > EC_INFINITY) return false;
    if (app->automatic && app->state != EC_OFF && app->state != EC_FAULT) return false;
    ec_app_stop(app);
    app->automatic = automatic;
    app->output.shape = shape;
    app->output.amplitude_div = automatic || shape == EC_DIRECT ? 8 : amplitude;
    app->output.phase_mdeg = shape == EC_CIRCLE ? 90000 : 0;
    if (!app->caps.wired_control ||
        (automatic && (!app->caps.independent_source || !app->caps.calibrated_vision))) {
        fault(app, EC_UNSUPPORTED);
        return false;
    }
    if (automatic) acquire(app, now_ms);
    else {
        app->state = EC_WIRED_WAIT;
        app->output.route = EC_OUTPUT_WIRED;
    }
    return true;
}

static void follow_visual(ec_app *app, const ec_visual_sample *v) {
    uint32_t reference = v->reference_millihz;
    uint32_t ratio = app->output.shape == EC_INFINITY ? 2u : 1u;
    if (v->geometry_valid && v->shape == app->output.shape) {
        if (v->phase_sign_valid) {
            int32_t phase_step = clamp(v->phase_error_mdeg / 2, -3000, 3000);
            int32_t freq_step = clamp(v->phase_error_mdeg / 500, -50, 50);
            app->output.phase_mdeg = wrap_phase(app->output.phase_mdeg - phase_step);
            app->visual_trim_millihz = clamp(app->visual_trim_millihz - freq_step, -10000, 10000);
        }
        if (v->height_mdiv >= 1000u) {
            int32_t height_error = 8000 - (int32_t)v->height_mdiv;
            if (magnitude(height_error) > 80u) {
                int32_t step = clamp(height_error / 16, -50, 50);
                app->output.amplitude_gain_permille = (uint16_t)clamp(
                    (int32_t)app->output.amplitude_gain_permille + step, 250, 1800);
            }
        }
    }
    app->output.enabled = true;
    app->output.route = EC_OUTPUT_INDEPENDENT;
    app->output.reference_millihz = reference;
    app->output.output_millihz = (uint32_t)clamp(
        (int32_t)(reference * ratio) + app->visual_trim_millihz, 1000000, 200000000);
}

void ec_app_tick(ec_app *app, const ec_inputs *input, uint32_t now_ms) {
    bool fresh, new_frame, geometry_good;
    const ec_visual_sample *v = &input->visual;
    app->success_pulse = false;
    if (app->state == EC_OFF || app->state == EC_FAULT) return;
    if (!input->actuator_ok) { fault(app, EC_ACTUATOR_FAILED); return; }
    if (!app->automatic) {
        bool ready = input->wired_frequency_valid && in_range(input->wired_millihz) &&
                     (uint32_t)(now_ms-input->wired_timestamp_ms) <= WIRE_MAX_AGE_MS;
        app->output.reference_millihz = ready ? input->wired_millihz : 0;
        app->output.output_millihz = app->output.reference_millihz *
                                   (app->output.shape == EC_INFINITY ? 2u : 1u);
        if (app->output.shape != EC_DIRECT) ready = ready && input->pll_locked;
        app->output.enabled = ready;
        app->state = ready ? EC_WIRED_RUN : EC_WIRED_WAIT;
        return;
    }
    if (!input->input_disconnected) { fault(app, EC_INPUT_CONNECTED); return; }
    fresh = (uint32_t)(now_ms-v->timestamp_ms) <= VISUAL_MAX_AGE_MS &&
            (int32_t)(v->timestamp_ms-app->acquisition_start_ms) >= 0 &&
            v->confidence_permille >= 800u;
    new_frame = fresh && (!app->seen_frame || (int32_t)(v->frame_id-app->last_frame_id) > 0);
    if (new_frame) {
        app->seen_frame = true;
        app->last_frame_id = v->frame_id;
        app->last_frame_ms = v->timestamp_ms;
    }
    fresh = fresh && app->seen_frame && v->frame_id == app->last_frame_id &&
            v->timestamp_ms == app->last_frame_ms;
    geometry_good = fresh && v->frequency_valid && in_range(v->reference_millihz) &&
                    v->geometry_valid && v->shape == app->output.shape &&
                    magnitude((int32_t)v->height_mdiv-8000) <= 200u &&
                    v->fit_error_mdiv <= 200u && v->drift_mdiv < 1000u &&
                    magnitude(v->phase_error_mdeg) <= 2000u;
    if (fresh && v->frequency_valid && in_range(v->reference_millihz) &&
        app->output.reference_millihz && magnitude(
        (int32_t)v->reference_millihz - (int32_t)app->output.reference_millihz) >= 50000u) {
        geometry_good = false;
        if (app->state != EC_AUTO_HOLD && new_frame && v->frequency_valid) probe(app);
    }
    if (app->state == EC_AUTO_HOLD && !geometry_good) {
        acquire(app, now_ms);
        return;
    }
    if (app->state != EC_AUTO_HOLD &&
        (uint32_t)(now_ms-app->acquisition_start_ms) >= AUTO_DEADLINE_MS) {
        fault(app, EC_TIMEOUT);
        return;
    }
    if ((!fresh || !v->frequency_valid || !in_range(v->reference_millihz)) &&
        app->output.route == EC_OUTPUT_INDEPENDENT) {
        /* Preserve the current acquisition deadline; bad images cannot extend it forever. */
        probe(app);
    }
    if (new_frame && v->frequency_valid && in_range(v->reference_millihz)) {
        follow_visual(app, v);
    }
    if (app->state == EC_AUTO_HOLD) {
        app->hold_qualified = (uint32_t)(now_ms-app->hold_start_ms) >= HOLD_MS;
        return;
    }
    if (!geometry_good) {
        app->state = EC_AUTO_ACQUIRE;
        app->verified_frames = 0;
        return;
    }
    if (app->state != EC_AUTO_VERIFY) {
        app->state = EC_AUTO_VERIFY;
        app->verify_start_ms = now_ms;
        app->verified_frames = 0;
    }
    if (new_frame && app->verified_frames < 65535u) ++app->verified_frames;
    if ((uint32_t)(now_ms-app->verify_start_ms) >= VERIFY_MS && app->verified_frames >= 5u) {
        app->state = EC_AUTO_HOLD;
        app->hold_start_ms = now_ms;
        app->success_pulse = true;
    }
}

const char *ec_state_name(ec_state state) {
    static const char *const names[] = {
        "OFF", "WIRED_WAIT", "WIRED_RUN", "AUTO_ACQUIRE", "AUTO_VERIFY", "AUTO_HOLD", "FAULT"
    };
    return (unsigned)state <= EC_FAULT ? names[state] : "INVALID";
}

bool ec_button_step(ec_button *button, bool pressed, uint32_t now_ms) {
    if (pressed != button->candidate) {
        button->candidate = pressed;
        button->changed_ms = now_ms;
    }
    if (button->stable != button->candidate && (uint32_t)(now_ms-button->changed_ms) >= 25u) {
        button->stable = button->candidate;
        return button->stable;
    }
    return false;
}

void ec_frequency_reset(ec_frequency *meter) {
    meter->sum_ticks = 0;
    meter->periods = 0;
    meter->primed = false;
    meter->valid = false;
}

void ec_frequency_init(ec_frequency *meter, uint32_t timer_hz, uint16_t periods) {
    memset(meter, 0, sizeof(*meter));
    meter->timer_hz = timer_hz;
    meter->window_periods = periods ? periods : 64;
}

bool ec_frequency_capture(ec_frequency *meter, uint16_t capture, uint32_t now_ms) {
    uint16_t delta;
    uint64_t numerator;
    if (meter->primed && (uint32_t)(now_ms-meter->timestamp_ms) > WIRE_MAX_AGE_MS)
        ec_frequency_reset(meter);
    meter->timestamp_ms = now_ms;
    if (!meter->primed) { meter->primed = true; meter->previous = capture; return false; }
    delta = (uint16_t)(capture-meter->previous);
    meter->previous = capture;
    if (!delta) { ec_frequency_reset(meter); return false; }
    meter->sum_ticks += delta;
    if (++meter->periods < meter->window_periods) return false;
    numerator = (uint64_t)meter->timer_hz * meter->periods * 1000u;
    meter->millihz = (uint32_t)((numerator+meter->sum_ticks/2u)/meter->sum_ticks);
    meter->valid = in_range(meter->millihz);
    meter->sum_ticks = 0;
    meter->periods = 0;
    return true;
}

bool ec_frequency_fresh(const ec_frequency *meter, uint32_t now_ms) {
    return meter->valid && (uint32_t)(now_ms-meter->timestamp_ms) <= WIRE_MAX_AGE_MS;
}
