#ifndef SETTINGS_H
#define SETTINGS_H

#include "app_config.h"

typedef struct {
    uint32_t magic;
    uint16_t version;
    uint16_t pad0;
    float    trim_q;
    float    trim_d;
    float    trim_q_slope;
    float    trim_d_slope;
    float    gain;
    float    fsys;
    uint8_t  mode;
    uint8_t  amp_index;
    uint16_t pad1;
    uint32_t crc;
} settings_t;

void settings_defaults(settings_t *s);
bool settings_load(settings_t *s);
bool settings_save(const settings_t *s);

#endif
