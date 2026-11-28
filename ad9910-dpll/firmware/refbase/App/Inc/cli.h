#ifndef CLI_H
#define CLI_H

#include "app_config.h"

void cli_init(void);
void cli_task(void);
void cli_rx_isr(void);
void cli_printf(const char *fmt, ...);

#endif
