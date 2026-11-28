#include "app.h"
#include "ad9910.h"
#include "dpll.h"
#include "lcd.h"
#include "ui.h"
#include "cli.h"
#include "led/bsp_led.h"
#include "usart/bsp_usart.h"
#include "SysTick/bsp_SysTick.h"

volatile uint32_t g_ms;

static settings_t g_set;

uint32_t app_ms(void)
{
    return g_ms;
}

void app_delay_ms(uint32_t ms)
{
    uint32_t start = g_ms;
    while ((g_ms - start) < ms) {
    }
}

static void app_gpio_init(void)
{
    GPIO_InitTypeDef gpio = {0};

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOB |
                           RCC_APB2Periph_GPIOC | RCC_APB2Periph_AFIO, ENABLE);

    GPIO_SetBits(AD_CS_PORT, AD_CS_PIN);
    GPIO_ResetBits(AD_IOUP_PORT, AD_IOUP_PIN);
    GPIO_ResetBits(AD_RST_PORT, AD_RST_PIN);

    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    gpio.GPIO_Mode = GPIO_Mode_Out_PP;

    gpio.GPIO_Pin = AD_CS_PIN;
    GPIO_Init(AD_CS_PORT, &gpio);

    gpio.GPIO_Pin = AD_IOUP_PIN | AD_RST_PIN;
    GPIO_Init(AD_IOUP_PORT, &gpio);

    gpio.GPIO_Pin = BEEP_PIN;
    GPIO_Init(BEEP_PORT, &gpio);

    gpio.GPIO_Speed = GPIO_Speed_2MHz;
    gpio.GPIO_Mode = GPIO_Mode_IPU;
    gpio.GPIO_Pin = KEY1_PIN;
    GPIO_Init(KEY1_PORT, &gpio);
    gpio.GPIO_Pin = KEY2_PIN;
    GPIO_Init(KEY2_PORT, &gpio);
}

static void app_spi2_init(void)
{
    GPIO_InitTypeDef gpio = {0};
    SPI_InitTypeDef spi = {0};

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_SPI2, ENABLE);

    gpio.GPIO_Pin = GPIO_Pin_13 | GPIO_Pin_15;
    gpio.GPIO_Mode = GPIO_Mode_AF_PP;
    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOB, &gpio);

    gpio.GPIO_Pin = GPIO_Pin_14;
    gpio.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOB, &gpio);

    spi.SPI_Direction = SPI_Direction_2Lines_FullDuplex;
    spi.SPI_Mode = SPI_Mode_Master;
    spi.SPI_DataSize = SPI_DataSize_8b;
    spi.SPI_CPOL = SPI_CPOL_Low;
    spi.SPI_CPHA = SPI_CPHA_1Edge;
    spi.SPI_NSS = SPI_NSS_Soft;
    spi.SPI_BaudRatePrescaler = SPI_BaudRatePrescaler_4;   /* 72 MHz / 4 = 18 MHz */
    spi.SPI_FirstBit = SPI_FirstBit_MSB;
    spi.SPI_CRCPolynomial = 7;
    SPI_Init(SPI2, &spi);
    SPI_Cmd(SPI2, ENABLE);
}

static void app_tim2_init(void)
{
    GPIO_InitTypeDef gpio = {0};
    TIM_TimeBaseInitTypeDef tb = {0};
    TIM_ICInitTypeDef ic = {0};

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA, ENABLE);
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM2, ENABLE);

    gpio.GPIO_Pin = GPIO_Pin_2 | GPIO_Pin_3;   /* TIM2_CH3 / TIM2_CH4 */
    gpio.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA, &gpio);

    tb.TIM_Prescaler = 0;
    tb.TIM_CounterMode = TIM_CounterMode_Up;
    tb.TIM_Period = 0xFFFF;
    tb.TIM_ClockDivision = TIM_CKD_DIV1;
    tb.TIM_RepetitionCounter = 0;
    TIM_TimeBaseInit(TIM2, &tb);
    /* Stdlib TIM2 fields are 16-bit (shared TIM_TypeDef); ARR must be a
       32-bit access or the counter wraps at 65535. */
    *(volatile uint32_t *)&TIM2->ARR = 0xFFFFFFFFu;
    TIM_GenerateEvent(TIM2, TIM_EventSource_Update);

    ic.TIM_ICPolarity = TIM_ICPolarity_Rising;
    ic.TIM_ICSelection = TIM_ICSelection_DirectTI;
    ic.TIM_ICPrescaler = TIM_ICPSC_DIV1;
    ic.TIM_ICFilter = 0;
    ic.TIM_Channel = TIM_Channel_3;
    TIM_ICInit(TIM2, &ic);
    ic.TIM_Channel = TIM_Channel_4;
    TIM_ICInit(TIM2, &ic);

    TIM_ITConfig(TIM2, TIM_IT_CC3, DISABLE);
    TIM_Cmd(TIM2, DISABLE);
}

void app_hw_init(void)
{
    NVIC_InitTypeDef nvic = {0};

    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);

    SysTick_Init();
    LED_GPIO_Config();          /* LEDs off, active low */
    GPIO_ResetBits(BEEP_PORT, BEEP_PIN);

    app_gpio_init();
    app_spi2_init();
    app_tim2_init();

    USART_Config();
    USART_ITConfig(DEBUG_USARTx, USART_IT_RXNE, ENABLE);

    nvic.NVIC_IRQChannel = TIM2_IRQn;
    nvic.NVIC_IRQChannelPreemptionPriority = 0;
    nvic.NVIC_IRQChannelSubPriority = 0;
    nvic.NVIC_IRQChannelCmd = ENABLE;
    NVIC_Init(&nvic);

    nvic.NVIC_IRQChannel = USART1_IRQn;
    nvic.NVIC_IRQChannelPreemptionPriority = 1;
    NVIC_Init(&nvic);
}

void app_init(void)
{
    ad9910_gpio_init();

    (void)settings_load(&g_set);

    dpll_init();
    dpll_set_fsys(g_set.fsys);
    dpll_set_trim_q(g_set.trim_q);
    dpll_set_trim_d(g_set.trim_d);
    dpll_set_trim_q_slope(g_set.trim_q_slope);
    dpll_set_trim_d_slope(g_set.trim_d_slope);
    dpll_set_gain(g_set.gain);

    ui_init();

    ad9910_init(g_set.fsys);
    dpll_set_mode(g_set.mode);
    dpll_set_amp(g_set.amp_index);
    dpll_start();
    cli_init();
}

void app_task(void)
{
    dpll_task();
    ui_task();
    cli_task();
}

void app_set_mode(uint8_t mode)
{
    if (mode > DPLL_MODE_AMP) {
        mode = DPLL_MODE_QUAD;
    }
    g_set.mode = mode;
    dpll_set_mode(mode);
}

void app_set_amp(uint8_t idx)
{
    if (idx > 3u) {
        idx = 3u;
    }
    g_set.amp_index = idx;
    dpll_set_amp(idx);
}

void app_set_trim_q(float deg)
{
    g_set.trim_q = deg;
    dpll_set_trim_q(deg);
}

void app_set_trim_d(float deg)
{
    g_set.trim_d = deg;
    dpll_set_trim_d(deg);
}

void app_set_trim_q_slope(float deg_per_100k)
{
    g_set.trim_q_slope = deg_per_100k;
    dpll_set_trim_q_slope(deg_per_100k);
}

void app_set_trim_d_slope(float deg_per_100k)
{
    g_set.trim_d_slope = deg_per_100k;
    dpll_set_trim_d_slope(deg_per_100k);
}

void app_set_gain(float gain)
{
    g_set.gain = gain;
    dpll_set_gain(gain);
}

void app_set_fsys(float fsys)
{
    if ((fsys < 100000000.0f) || (fsys > 2000000000.0f)) {
        return;
    }
    g_set.fsys = fsys;
    dpll_pause();
    ad9910_init(fsys);
    dpll_set_fsys(fsys);
    dpll_set_mode(g_set.mode);
    dpll_set_amp(g_set.amp_index);
    dpll_kick();
    dpll_resume();
}

void app_save_settings(void)
{
    (void)settings_save(&g_set);
}

void app_get_settings(settings_t *out)
{
    *out = g_set;
}
