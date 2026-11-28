#ifndef AD9910_H
#define AD9910_H

#include "app_config.h"

#define AD9910_REG_CFR1     0x00u
#define AD9910_REG_CFR2     0x01u
#define AD9910_REG_CFR3     0x02u
#define AD9910_REG_PROFILE0 0x0Eu

void ad9910_gpio_init(void);
void ad9910_reset(void);
void ad9910_write_reg(uint8_t addr, const uint8_t *data, uint8_t len);
void ad9910_io_update(void);
void ad9910_init(float fsys);
void ad9910_set_profile(uint16_t asf, uint16_t pow, uint32_t ftw);
void ad9910_mute(void);

#endif
