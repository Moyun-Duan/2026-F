#ifndef DPLL_H
#define DPLL_H

#include <stdint.h>

typedef enum {
    DPLL_OFF = 0,
    DPLL_DIRECT = 1,
    DPLL_CIRCLE = 2,
    DPLL_INFINITY = 3
} dpll_mode;

typedef struct {
    uint32_t reference_millihz;
    uint32_t timestamp_ms;
    int32_t phase_error_mdeg;
    uint32_t ftw;
    uint16_t pow_word;
    uint16_t asf;
    uint8_t n;
    uint8_t signal_ok;
    uint8_t feedback_ok;
    uint8_t locked;
    uint8_t drive_ok;
    uint8_t driving;
} dpll_sample;

void dpll_init(uint32_t timer_hz, uint32_t sysclk_hz);
void dpll_set_mode(dpll_mode mode);
void dpll_set_amplitude(uint8_t amplitude_div);
/* TIM2 CH3 ISR. Feedback period comes from two consecutive CH4 DMA entries.
 * Pass zero for a missing/unstable snapshot. The newest Y edge can follow X. */
void dpll_on_capture(uint16_t ccr_x, uint16_t ccr_y, uint16_t y_period_ticks,
                     uint8_t feedback_edges, uint32_t now_ms);
/* TIM2 CH3 overcapture ISR. A lost edge invalidates the current window. */
void dpll_reset_capture(void);
void dpll_task(uint32_t now_ms);
void dpll_get_sample(dpll_sample *out);

#endif
