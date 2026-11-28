#ifndef BOARD_PORT_H
#define BOARD_PORT_H
#include "ec_control.h"
#include "stm32f1xx_hal.h"

void board_init(void);
ec_capabilities board_capabilities(void);
void board_poll(ec_app *app);
void board_error(void);

/* Override together with real wiring/device drivers; defaults report unavailable. */
bool board_analog_apply(const ec_output *output);
bool board_pll_locked(void);
bool board_input_disconnected(void);
bool board_visual_read(ec_visual_sample *sample);

#endif
