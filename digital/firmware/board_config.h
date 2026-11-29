#ifndef BOARD_CONFIG_H
#define BOARD_CONFIG_H
#include "stm32f1xx_hal.h"

/* Provisional F103 Guide profile. Verify against the actual board revision. */
#define EC_CAPTURE_TIMER_HZ 36000000u
#define EC_UART_BAUD 115200u
#define EC_CAPTURE_PIN GPIO_PIN_6 /* PA6, TIM3_CH1, DMA1_Channel6 */
#define EC_DPLL_TIMER_HZ 24000000u /* TIM2 is 16-bit; prescaler 2 gives 24 MHz */
#define EC_DPLL_X_PORT GPIOA
#define EC_DPLL_X_PIN GPIO_PIN_2 /* TIM2_CH3 */
#define EC_DPLL_Y_PORT GPIOA
#define EC_DPLL_Y_PIN GPIO_PIN_3 /* TIM2_CH4 */
#define EC_Y_MODE_PORT GPIOA
#define EC_Y_MODE_PIN GPIO_PIN_4 /* JP4-1: Y J4-2. High = DDS, low = XBUF. */
#define EC_X_OPEN_PORT GPIOC
#define EC_X_OPEN_PIN GPIO_PIN_4 /* JP4-8: isolated contact to 3.3 V only while unplugged. */
#define EC_KEY_LINE_PORT GPIOA
#define EC_KEY_LINE_PIN GPIO_PIN_0   /* onboard KEY1, active high */
#define EC_KEY_CIRCLE_PORT GPIOC
#define EC_KEY_CIRCLE_PIN GPIO_PIN_13 /* onboard KEY2, active high */
#define EC_KEY_INFINITY_PORT GPIOB
#define EC_KEY_INFINITY_PIN GPIO_PIN_6 /* JP5-1 external switch to GND; keep I2C1 disabled */
#define EC_LED_RED_PIN GPIO_PIN_5
#define EC_LED_GREEN_PIN GPIO_PIN_0
#define EC_LED_BLUE_PIN GPIO_PIN_1
#define EC_BUZZER_PIN GPIO_PIN_8 /* PA8, active high */

#endif
