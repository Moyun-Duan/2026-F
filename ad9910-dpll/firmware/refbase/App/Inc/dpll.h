#ifndef DPLL_H
#define DPLL_H

#include "app_config.h"

typedef enum {
    DPLL_MODE_QUAD = 0,
    DPLL_MODE_DOUBLE = 1,
    DPLL_MODE_AMP = 2
} dpll_mode_t;

typedef struct {
    uint8_t  mode;
    uint8_t  amp_index;
    uint8_t  locked;
    uint8_t  signal_ok;
    uint8_t  n;
    float    f_ref;
    float    phase_err;
    float    pow_deg;
    float    target_deg;
    float    trim;
    float    gain;
    float    fsys;
    uint32_t ftw;
    uint16_t asf;
    uint16_t pow_word;
    uint32_t ref_count;
    uint32_t period_ticks;
} dpll_snapshot_t;

void dpll_init(void);
void dpll_start(void);
void dpll_task(void);
void dpll_kick(void);
void dpll_pause(void);
void dpll_resume(void);

void dpll_set_mode(uint8_t mode);
void dpll_set_amp(uint8_t idx);
void dpll_set_trim_q(float deg);
void dpll_set_trim_d(float deg);
void dpll_set_trim_q_slope(float deg_per_100k);
void dpll_set_trim_d_slope(float deg_per_100k);
void dpll_set_gain(float gain);
void dpll_set_fsys(float fsys);

uint8_t dpll_get_mode(void);
uint8_t dpll_get_amp(void);
float   dpll_get_trim_q(void);
float   dpll_get_trim_d(void);
float   dpll_get_gain(void);
float   dpll_get_fsys(void);
void    dpll_get_snapshot(dpll_snapshot_t *out);

void dpll_on_capture(uint32_t ccr3, uint32_t ccr4);

#endif
