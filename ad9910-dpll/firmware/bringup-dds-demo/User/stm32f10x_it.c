#include "stm32f10x.h"

extern volatile uint32_t g_ms;
extern void TimingDelay_Decrement(void);

void SysTick_Handler(void)
{
    g_ms++;
    TimingDelay_Decrement();
}
