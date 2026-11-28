#include "board_port.h"
#include "board_config.h"

int main(void) {
    ec_app app;
    board_init();
    ec_app_init(&app, board_capabilities());
    for (;;) board_poll(&app);
}

void SysTick_Handler(void) { HAL_IncTick(); }
void NMI_Handler(void) { }
void HardFault_Handler(void) { for (;;) { } }
void MemManage_Handler(void) { for (;;) { } }
void BusFault_Handler(void) { for (;;) { } }
void UsageFault_Handler(void) { for (;;) { } }
void SVC_Handler(void) { }
void DebugMon_Handler(void) { }
void PendSV_Handler(void) { }
