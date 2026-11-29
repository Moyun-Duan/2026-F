#ifndef EC_CONTROL_H
#define EC_CONTROL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum { EC_DIRECT, EC_CIRCLE, EC_INFINITY } ec_shape;
typedef enum { EC_OFF, EC_WIRED_WAIT, EC_WIRED_RUN, EC_AUTO_ACQUIRE,
               EC_AUTO_VERIFY, EC_AUTO_HOLD, EC_FAULT } ec_state;
typedef enum { EC_OK, EC_UNSUPPORTED, EC_INPUT_CONNECTED, EC_TIMEOUT,
               EC_ACTUATOR_FAILED } ec_fault;
typedef enum { EC_OUTPUT_OFF, EC_OUTPUT_WIRED, EC_OUTPUT_PROBE,
               EC_OUTPUT_INDEPENDENT } ec_route;

typedef struct {
    bool wired_control;
    bool independent_source;
    bool calibrated_vision;
} ec_capabilities;

/* A sample must originate from screen-image analysis, never wired capture. */
typedef struct {
    uint32_t frame_id, timestamp_ms, reference_millihz;
    int32_t phase_error_mdeg; /* Y phase minus target; sign calibrated by vision port */
    uint16_t height_mdiv, fit_error_mdiv, drift_mdiv, confidence_permille;
    ec_shape shape;
    bool frequency_valid, geometry_valid, phase_sign_valid;
} ec_visual_sample;

typedef struct {
    bool input_disconnected, actuator_ok, pll_locked;
    bool wired_frequency_valid;
    uint32_t wired_millihz, wired_timestamp_ms;
    ec_visual_sample visual;
} ec_inputs;

/* Physical GPIO/SPI/DAC mappings belong to the HAL board port, not this core. */
typedef struct {
    ec_route route;
    ec_shape shape;
    bool enabled;
    uint8_t amplitude_div;
    uint16_t amplitude_gain_permille;
    uint32_t reference_millihz, output_millihz;
    int32_t phase_mdeg;
} ec_output;

typedef struct {
    ec_capabilities caps;
    ec_state state;
    ec_fault fault;
    ec_output output;
    uint32_t acquisition_start_ms, verify_start_ms, hold_start_ms;
    uint32_t last_frame_id, last_frame_ms;
    int32_t visual_trim_millihz;
    uint16_t verified_frames;
    bool automatic, seen_frame, success_pulse, hold_qualified;
} ec_app;

void ec_app_init(ec_app *app, ec_capabilities caps);
bool ec_app_start(ec_app *app, ec_shape shape, bool automatic, uint32_t now_ms);
bool ec_app_set_amplitude(ec_app *app, uint8_t div);
void ec_app_stop(ec_app *app);
void ec_app_tick(ec_app *app, const ec_inputs *input, uint32_t now_ms);
const char *ec_state_name(ec_state state);

typedef struct {
    bool candidate, stable;
    uint32_t changed_ms;
} ec_button;
bool ec_button_step(ec_button *button, bool pressed, uint32_t now_ms);

typedef struct {
    uint32_t timer_hz, sum_ticks, millihz, timestamp_ms;
    uint16_t previous, periods, window_periods;
    bool primed, valid;
} ec_frequency;
void ec_frequency_init(ec_frequency *meter, uint32_t timer_hz, uint16_t periods);
void ec_frequency_reset(ec_frequency *meter);
bool ec_frequency_capture(ec_frequency *meter, uint16_t capture, uint32_t now_ms);
bool ec_frequency_fresh(const ec_frequency *meter, uint32_t now_ms);

#endif
