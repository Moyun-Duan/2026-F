#ifndef BOARD_PORT_H
#define BOARD_PORT_H
#include "ec_control.h"
#include "stm32f1xx_hal.h"

void board_init(void);
ec_capabilities board_capabilities(void);
void board_poll(ec_app *app);
void board_error(void);

#endif
