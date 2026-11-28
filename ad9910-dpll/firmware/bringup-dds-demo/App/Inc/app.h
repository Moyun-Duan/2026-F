#ifndef APP_H
#define APP_H

#include "app_config.h"

typedef struct {
    uint32_t cfr3;          /* 实际写进 0x02 的值 */
    float    fsys;
    uint8_t  mult;          /* 1 = f_out = f_in, 2 = 二倍频 */
    uint32_t f_in;          /* Hz，题目 1k~100k / 步进 100 Hz */
    uint8_t  amp_idx;       /* 0..3 -> 2/4/6/8 div */
    uint16_t pow_word;      /* 16 位相位字 */
    uint8_t  mute;
    uint32_t f_out;         /* mult * f_in */
    uint32_t ftw;
    uint16_t asf;
} dds_t;

void app_hw_init(void);
void app_init(void);
void app_task(void);

const dds_t *dds_get(void);
void dds_nudge_f_in(int32_t delta_hz);
void dds_set_mult(uint8_t mult);
void dds_set_amp(uint8_t idx);
void dds_set_pow_deg(float deg);
void dds_set_fsys(float fsys);
void dds_set_mute(uint8_t on);
float dds_pow_deg(void);

#endif
