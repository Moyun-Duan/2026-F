#include "ad9910.h"

/*
 * 3 线模式（CFR1[1]=1）下 SDIO 只作 AD9910 的输入，NWDZ 板的 J2 没有引出 SDO，
 * 所以 MISO(PB14) 上没有驱动源。全双工收发同时跑，每发一字节都必须把接收
 * 缓冲排空，否则 RXNE/OVR 一直挂着——收到的是浮空垃圾，丢弃即可。
 */
static void spi_tx(uint8_t b)
{
    while (SPI_I2S_GetFlagStatus(SPI2, SPI_I2S_FLAG_TXE) == RESET) {
    }
    SPI_I2S_SendData(SPI2, (uint16_t)b);

    while (SPI_I2S_GetFlagStatus(SPI2, SPI_I2S_FLAG_RXNE) == RESET) {
    }
    (void)SPI_I2S_ReceiveData(SPI2);
}

static void spi_wait(void)
{
    while (SPI_I2S_GetFlagStatus(SPI2, SPI_I2S_FLAG_BSY) == SET) {
    }
}

/*
 * 串行地址字节（AD9910_CN.pdf“串行I/O端口”一节）：
 *   [7] = R/W（0 = 写）   [6:5] = X   [4:0] = A4..A0
 * 所以写地址就是 addr 本身，& 0x1F 只是把 R/W 和两位无关位清零。
 */
void ad9910_write_reg(uint8_t addr, const uint8_t *data, uint8_t len)
{
    uint8_t i;

    GPIO_ResetBits(AD_CS_PORT, AD_CS_PIN);
    spi_tx(addr & 0x1Fu);
    for (i = 0; i < len; i++) {
        spi_tx(data[i]);
    }
    spi_wait();
    GPIO_SetBits(AD_CS_PORT, AD_CS_PIN);
}

/*
 * IO_UPDATE 脉宽只要一个建立时间就够，用短忙等。
 * 注意不要用 bsp_SysTick 的 Delay_us()：本工程 SysTick 是 1 kHz 中断，
 * Delay_us(1) 实际是 1 ms，会把每次寄存器写拖慢一个数量级。
 */
void ad9910_io_update(void)
{
    volatile uint32_t i;

    GPIO_SetBits(AD_IOUP_PORT, AD_IOUP_PIN);
    for (i = 0; i < 12u; i++) {
    }
    GPIO_ResetBits(AD_IOUP_PORT, AD_IOUP_PIN);
}

void ad9910_reset(void)
{
    GPIO_SetBits(AD_RST_PORT, AD_RST_PIN);
    app_delay_ms(2u);
    GPIO_ResetBits(AD_RST_PORT, AD_RST_PIN);
    app_delay_ms(10u);
}

static void write_cfr(uint8_t addr, uint32_t value)
{
    uint8_t b[4];

    b[0] = (uint8_t)(value >> 24);
    b[1] = (uint8_t)(value >> 16);
    b[2] = (uint8_t)(value >> 8);
    b[3] = (uint8_t)value;
    ad9910_write_reg(addr, b, 4u);
}

/*
 * profile 0（单音模式，板上 PF2/PF1/PF0 已接 GND -> 活动 profile 恒为 0）：
 *   [63:62] 开路   [61:48] ASF 14 位   [47:32] POW 16 位   [31:0] FTW 32 位
 */
void ad9910_write_profile(uint16_t asf, uint16_t pow_word, uint32_t ftw)
{
    uint8_t b[8];

    b[0] = (uint8_t)((asf >> 8) & 0x3Fu);
    b[1] = (uint8_t)(asf & 0xFFu);
    b[2] = (uint8_t)(pow_word >> 8);
    b[3] = (uint8_t)(pow_word & 0xFFu);
    b[4] = (uint8_t)(ftw >> 24);
    b[5] = (uint8_t)(ftw >> 16);
    b[6] = (uint8_t)(ftw >> 8);
    b[7] = (uint8_t)(ftw & 0xFFu);
    ad9910_write_reg(AD9910_ADDR_PROFILE0, b, 8u);
    ad9910_io_update();
}

void ad9910_write_cfr3(uint32_t cfr3)
{
    write_cfr(AD9910_ADDR_CFR3, cfr3);
    ad9910_io_update();
    app_delay_ms(20u);              /* 等 PLL 重新锁定 */
}

void ad9910_init(uint32_t cfr3)
{
    /* SPI2 与三个控制脚的时钟/模式由 app_hw_init() 配好，这里只管片选与复位初值 */
    GPIO_SetBits(AD_CS_PORT, AD_CS_PIN);
    GPIO_ResetBits(AD_IOUP_PORT, AD_IOUP_PIN);
    GPIO_ResetBits(AD_RST_PORT, AD_RST_PIN);

    ad9910_reset();

    write_cfr(AD9910_ADDR_CFR1, DDS_CFR1_SINE_3WIRE);
    ad9910_io_update();
    app_delay_ms(1u);

    write_cfr(AD9910_ADDR_CFR2, DDS_CFR2_ASF_PROFILE);
    ad9910_io_update();
    app_delay_ms(1u);

    ad9910_write_cfr3(cfr3);

    ad9910_write_profile(0u, 0u, 0u);
}
