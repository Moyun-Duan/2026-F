#include "app.h"
#include "ad9910.h"
#include "ui.h"
#include "lcd.h"
#include "led/bsp_led.h"
#include "usart/bsp_usart.h"
#include "SysTick/bsp_SysTick.h"
#include <stdio.h>

volatile uint32_t g_ms;

static dds_t s_dds;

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

static void gpio_init(void)
{
    GPIO_InitTypeDef gpio;

    /* 只用到 PB / PC；PA 的时钟由 bsp_usart 自己开 */
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB | RCC_APB2Periph_GPIOC |
                           RCC_APB2Periph_AFIO, ENABLE);

    /* 先给静态电平，再交出去做输出，避免上电毛刺 */
    GPIO_SetBits(AD_CS_PORT, AD_CS_PIN);
    GPIO_ResetBits(AD_IOUP_PORT, AD_IOUP_PIN);
    GPIO_ResetBits(AD_RST_PORT, AD_RST_PIN);

    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    gpio.GPIO_Mode = GPIO_Mode_Out_PP;
    gpio.GPIO_Pin = AD_CS_PIN;
    GPIO_Init(AD_CS_PORT, &gpio);
    gpio.GPIO_Pin = AD_IOUP_PIN | AD_RST_PIN;
    GPIO_Init(AD_IOUP_PORT, &gpio);
}

/* 18 MHz（72 MHz / 4），CPOL=0 CPHA=0，MSB 先行，软件片选 */
static void spi2_init(void)
{
    GPIO_InitTypeDef gpio;
    SPI_InitTypeDef spi;

    RCC_APB1PeriphClockCmd(RCC_APB1Periph_SPI2, ENABLE);

    gpio.GPIO_Pin = GPIO_Pin_13 | GPIO_Pin_15;
    gpio.GPIO_Mode = GPIO_Mode_AF_PP;
    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOB, &gpio);

    /* MISO(PB14)：3 线模式下模块 SDO 悬空，加下拉，别让它浮空乱跳 */
    gpio.GPIO_Pin = GPIO_Pin_14;
    gpio.GPIO_Mode = GPIO_Mode_IPD;
    gpio.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOB, &gpio);

    spi.SPI_Direction = SPI_Direction_2Lines_FullDuplex;
    spi.SPI_Mode = SPI_Mode_Master;
    spi.SPI_DataSize = SPI_DataSize_8b;
    spi.SPI_CPOL = SPI_CPOL_Low;
    spi.SPI_CPHA = SPI_CPHA_1Edge;
    spi.SPI_NSS = SPI_NSS_Soft;
    spi.SPI_BaudRatePrescaler = SPI_BaudRatePrescaler_4;
    spi.SPI_FirstBit = SPI_FirstBit_MSB;
    spi.SPI_CRCPolynomial = 7u;
    SPI_Init(SPI2, &spi);
    SPI_Cmd(SPI2, ENABLE);
}

static void dds_recompute(void)
{
    uint32_t f_out = s_dds.f_in * (uint32_t)s_dds.mult;
    double raw = ((double)f_out * 4294967296.0) / (double)s_dds.fsys;

    s_dds.f_out = f_out;
    s_dds.ftw = (uint32_t)(raw + 0.5);
    s_dds.asf = (uint16_t)(((uint32_t)ASF_FULL * (uint32_t)(s_dds.amp_idx + 1u)) / 4u);
}

static void dds_log(void)
{
    float deg = dds_pow_deg();
    int   d = (int)deg;

    printf("[%lu] CFR3=%08lX FTW=%08lX f_out=%lu ASF=%04X POW=%04X=%d.%03d%s\r\n",
           (unsigned long)g_ms,
           (unsigned long)s_dds.cfr3,
           (unsigned long)s_dds.ftw,
           (unsigned long)s_dds.f_out,
           (unsigned)s_dds.asf,
           (unsigned)s_dds.pow_word,
           d, (int)((deg - (float)d) * 1000.0f),
           (s_dds.mute != 0u) ? " MUTE" : "");
}

static void dds_apply(void)
{
    dds_recompute();
    ad9910_write_profile((s_dds.mute != 0u) ? 0u : s_dds.asf,
                         s_dds.pow_word, s_dds.ftw);
    dds_log();
    ui_invalidate();
}

const dds_t *dds_get(void)
{
    return &s_dds;
}

void dds_nudge_f_in(int32_t delta_hz)
{
    int32_t v = (int32_t)s_dds.f_in + delta_hz;

    if (v < (int32_t)F_IN_MIN_HZ) {
        v = (int32_t)F_IN_MIN_HZ;
    }
    if (v > (int32_t)F_IN_MAX_HZ) {
        v = (int32_t)F_IN_MAX_HZ;
    }
    s_dds.f_in = (uint32_t)v;   /* 所有 delta 都是 100 的整数倍，天然守住 100 Hz 步进 */
    dds_apply();
}

void dds_set_mult(uint8_t mult)
{
    s_dds.mult = (mult == 2u) ? 2u : 1u;
    dds_apply();
}

void dds_set_amp(uint8_t idx)
{
    if (idx > 3u) {
        idx = 3u;
    }
    s_dds.amp_idx = idx;
    dds_apply();
}

void dds_set_pow_deg(float deg)
{
    while (deg < 0.0f) {
        deg += 360.0f;
    }
    while (deg >= 360.0f) {
        deg -= 360.0f;
    }
    s_dds.pow_word = (uint16_t)(deg * (65536.0f / 360.0f) + 0.5f);
    dds_apply();
}

void dds_set_fsys(float fsys)
{
    s_dds.fsys = fsys;
    s_dds.cfr3 = (fsys >= 900000000.0f) ? DDS_CFR3_1G : DDS_CFR3_500M;
    ad9910_write_cfr3(s_dds.cfr3);
    dds_apply();
}

void dds_set_mute(uint8_t on)
{
    s_dds.mute = (on != 0u) ? 1u : 0u;
    dds_apply();
}

float dds_pow_deg(void)
{
    return (float)s_dds.pow_word * POW_LSB_DEG;
}

void app_hw_init(void)
{
    SysTick_Init();
    LED_GPIO_Config();
    gpio_init();
    spi2_init();
    USART_Config();
}

void app_init(void)
{
    s_dds.cfr3 = DDS_CFR3_1G;
    s_dds.fsys = DDS_FSYS_1G;
    s_dds.mult = 1u;
    s_dds.f_in = 10000u;
    s_dds.amp_idx = 3u;
    s_dds.pow_word = 0u;
    s_dds.mute = 0u;

    ui_init();                    /* 触摸初始化 + 首次校正 + 画界面 */

    ad9910_init(s_dds.cfr3);
    printf("2026F DDS demo %s  40MHz x %u -> fsys %lu MHz\r\n",
           APP_FW_VERSION, (unsigned)DDS_PLL_N,
           (unsigned long)(s_dds.fsys / 1000000.0f));
    dds_apply();
}

void app_task(void)
{
    ui_task();
}
