#include "ad9910.h"

#define CS_HIGH()   (AD_CS_PORT->BSRR = AD_CS_PIN)
#define CS_LOW()    (AD_CS_PORT->BRR  = AD_CS_PIN)
#define IOUP_HIGH() (AD_IOUP_PORT->BSRR = AD_IOUP_PIN)
#define IOUP_LOW()  (AD_IOUP_PORT->BRR  = AD_IOUP_PIN)
#define RST_HIGH()  (AD_RST_PORT->BSRR = AD_RST_PIN)
#define RST_LOW()   (AD_RST_PORT->BRR  = AD_RST_PIN)

static void spi_tx(uint8_t b)
{
    while ((SPI2->SR & SPI_SR_TXE) == 0u) {
    }
    SPI2->DR = (uint16_t)b;
}

static void spi_flush(void)
{
    while ((SPI2->SR & SPI_SR_BSY) != 0u) {
    }
    (void)SPI2->DR;
    (void)SPI2->SR;
}

void ad9910_gpio_init(void)
{
    CS_HIGH();
    IOUP_LOW();
    RST_LOW();
}

void ad9910_reset(void)
{
    RST_HIGH();
    app_delay_ms(2u);
    RST_LOW();
    app_delay_ms(10u);
}

void ad9910_io_update(void)
{
    volatile uint32_t i;

    IOUP_HIGH();
    for (i = 0; i < 12u; i++) {
    }
    IOUP_LOW();
}

void ad9910_write_reg(uint8_t addr, const uint8_t *data, uint8_t len)
{
    uint8_t i;

    CS_LOW();
    spi_tx(addr & 0x1Fu);
    for (i = 0; i < len; i++) {
        spi_tx(data[i]);
    }
    spi_flush();
    CS_HIGH();
}

static void write_u32(uint8_t addr, uint32_t value)
{
    uint8_t b[4];
    b[0] = (uint8_t)(value >> 24);
    b[1] = (uint8_t)(value >> 16);
    b[2] = (uint8_t)(value >> 8);
    b[3] = (uint8_t)value;
    ad9910_write_reg(addr, b, 4);
}

void ad9910_set_profile(uint16_t asf, uint16_t pow, uint32_t ftw)
{
    uint8_t b[8];
    b[0] = (uint8_t)((asf >> 8) & 0x3Fu);
    b[1] = (uint8_t)(asf & 0xFFu);
    b[2] = (uint8_t)(pow >> 8);
    b[3] = (uint8_t)(pow & 0xFFu);
    b[4] = (uint8_t)(ftw >> 24);
    b[5] = (uint8_t)(ftw >> 16);
    b[6] = (uint8_t)(ftw >> 8);
    b[7] = (uint8_t)(ftw & 0xFFu);
    ad9910_write_reg(AD9910_REG_PROFILE0, b, 8);
    ad9910_io_update();
}

void ad9910_mute(void)
{
    ad9910_set_profile(0u, 0u, 0u);
}

void ad9910_init(float fsys)
{
    uint32_t cfr3;

    ad9910_gpio_init();
    SPI_Cmd(SPI2, ENABLE);
    ad9910_reset();

    /* CFR1: sine output (bit16), SDIO input only / 3-wire (bit1) */
    write_u32(AD9910_REG_CFR1, 0x00010002u);
    ad9910_io_update();
    app_delay_ms(1u);

    /* CFR2: amplitude scale from single tone profiles (bit24) */
    write_u32(AD9910_REG_CFR2, 0x01000000u);
    ad9910_io_update();
    app_delay_ms(1u);

    /* CFR3: 40 MHz REF_CLK, PLL x25, VCO5/1 GHz with input divider bypassed.
       500 MSPS fallback uses VCO1 with the divider in path. */
    if (fsys >= 900000000.0f) {
        cfr3 = 0x050FC132u;   /* VCO5, ICP=1, div bypass, N=25 */
    } else {
        cfr3 = 0x010F4132u;   /* VCO1, ICP=1, div selected, N=25 */
    }
    write_u32(AD9910_REG_CFR3, cfr3);
    ad9910_io_update();

    app_delay_ms(20u);        /* PLL lock */

    ad9910_set_profile(0u, 0u, 0u);
}
