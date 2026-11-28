#include "stm32f10x.h"
#include "app.h"
#include "dpll.h"
#include "cli.h"
#include "./SysTick/bsp_SysTick.h"

extern volatile uint32_t g_ms;
extern void TimingDelay_Decrement(void);

void SysTick_Handler(void)
{
    g_ms++;
    TimingDelay_Decrement();
}

void TIM2_IRQHandler(void)
{
    if (TIM_GetITStatus(TIM2, TIM_IT_CC3) != RESET) {
        /* 32-bit accesses: stdlib TIM_TypeDef declares CCR as uint16_t. */
        uint32_t c3 = *(volatile uint32_t *)&TIM2->CCR3;
        uint32_t c4 = *(volatile uint32_t *)&TIM2->CCR4;
        TIM_ClearITPendingBit(TIM2, TIM_IT_CC3);
        dpll_on_capture(c3, c4);
    }
}

void USART1_IRQHandler(void)
{
    cli_rx_isr();
}
