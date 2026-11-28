#ifndef APP_H
#define APP_H

#include "app_config.h"
#include "settings.h"

void app_hw_init(void);
void app_init(void);
void app_task(void);

void app_set_mode(uint8_t mode);
void app_set_amp(uint8_t idx);
void app_set_trim_q(float deg);
void app_set_trim_d(float deg);
void app_set_trim_q_slope(float deg_per_100k);
void app_set_trim_d_slope(float deg_per_100k);
void app_set_gain(float gain);
void app_set_fsys(float fsys);
void app_save_settings(void);
void app_get_settings(settings_t *out);

#endif
