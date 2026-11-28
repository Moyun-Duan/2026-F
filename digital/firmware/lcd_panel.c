#include "lcd_panel.h"
#include "stm32f1xx_hal.h"
#include "stm32f1xx_hal_sram.h"

#include <stddef.h>

/* Guide LCD connector and init sequence follow LCD_Reference. On a 16-bit
 * FSMC bus, external A16 is CPU address bit 17. */
#define LCD_COMMAND (*(volatile uint16_t *)0x60000000u)
#define LCD_DATA (*(volatile uint16_t *)0x60020000u)
#define LCD_RESET_PIN GPIO_PIN_1 /* PE1, active low */
#define LCD_BACKLIGHT_PIN GPIO_PIN_12 /* PD12, active low */
#define TOUCH_CS_PIN GPIO_PIN_13 /* PD13, deselected during LCD initialization */

static bool bus_ready;

static void lcd_configure_gpio(void)
{
    GPIO_InitTypeDef pins = {0};

    __HAL_RCC_AFIO_CLK_ENABLE();
    __HAL_RCC_GPIOD_CLK_ENABLE();
    __HAL_RCC_GPIOE_CLK_ENABLE();
    __HAL_RCC_FSMC_CLK_ENABLE();
    __HAL_AFIO_FSMCNADV_DISCONNECTED();

    /* Keep the backlight off and resistive touch deselected during init. */
    HAL_GPIO_WritePin(GPIOD, LCD_BACKLIGHT_PIN | TOUCH_CS_PIN, GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOE, LCD_RESET_PIN, GPIO_PIN_RESET);
    pins.Mode = GPIO_MODE_OUTPUT_PP;
    pins.Speed = GPIO_SPEED_FREQ_LOW;
    pins.Pin = LCD_BACKLIGHT_PIN | TOUCH_CS_PIN;
    HAL_GPIO_Init(GPIOD, &pins);
    pins.Pin = LCD_RESET_PIN;
    HAL_GPIO_Init(GPIOE, &pins);

    pins.Mode = GPIO_MODE_AF_PP;
    pins.Speed = GPIO_SPEED_FREQ_HIGH;
    pins.Pin = GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_7 |
               GPIO_PIN_8 | GPIO_PIN_9 | GPIO_PIN_10 | GPIO_PIN_11 |
               GPIO_PIN_14 | GPIO_PIN_15;
    HAL_GPIO_Init(GPIOD, &pins);
    pins.Pin = GPIO_PIN_7 | GPIO_PIN_8 | GPIO_PIN_9 | GPIO_PIN_10 | GPIO_PIN_11 |
               GPIO_PIN_12 | GPIO_PIN_13 | GPIO_PIN_14 | GPIO_PIN_15;
    HAL_GPIO_Init(GPIOE, &pins);
}

static bool lcd_configure_fsmc(void)
{
    SRAM_HandleTypeDef sram = {0};
    FSMC_NORSRAM_TimingTypeDef write_timing = {
        .AddressSetupTime = 9,
        .AddressHoldTime = 15,
        .DataSetupTime = 9,
        .BusTurnAroundDuration = 15,
        .CLKDivision = 16,
        .DataLatency = 17,
        .AccessMode = FSMC_ACCESS_MODE_A
    };
    FSMC_NORSRAM_TimingTypeDef read_timing = write_timing;

    /* Keep the reference's write cycle and make register reads slower. */
    read_timing.DataSetupTime = 40;
    sram.Instance = FSMC_NORSRAM_DEVICE;
    sram.Extended = FSMC_NORSRAM_EXTENDED_DEVICE;
    sram.Init.NSBank = FSMC_NORSRAM_BANK1;
    sram.Init.DataAddressMux = FSMC_DATA_ADDRESS_MUX_DISABLE;
    sram.Init.MemoryType = FSMC_MEMORY_TYPE_SRAM;
    sram.Init.MemoryDataWidth = FSMC_NORSRAM_MEM_BUS_WIDTH_16;
    sram.Init.BurstAccessMode = FSMC_BURST_ACCESS_MODE_DISABLE;
    sram.Init.WaitSignalPolarity = FSMC_WAIT_SIGNAL_POLARITY_LOW;
    sram.Init.WrapMode = FSMC_WRAP_MODE_DISABLE;
    sram.Init.WaitSignalActive = FSMC_WAIT_TIMING_BEFORE_WS;
    sram.Init.WriteOperation = FSMC_WRITE_OPERATION_ENABLE;
    sram.Init.WaitSignal = FSMC_WAIT_SIGNAL_DISABLE;
    sram.Init.ExtendedMode = FSMC_EXTENDED_MODE_ENABLE;
    sram.Init.AsynchronousWait = FSMC_ASYNCHRONOUS_WAIT_DISABLE;
    sram.Init.WriteBurst = FSMC_WRITE_BURST_DISABLE;

    return HAL_SRAM_Init(&sram, &read_timing, &write_timing) == HAL_OK;
}

bool lcd_panel_init(void)
{
    static const struct {
        uint8_t command;
        uint8_t size;
        uint8_t data[15];
    } config[] = {
        {0xCF, 3, {0x00, 0xC1, 0x30}},
        {0xED, 4, {0x64, 0x03, 0x12, 0x81}},
        {0xE8, 3, {0x85, 0x10, 0x7A}},
        {0xCB, 5, {0x39, 0x2C, 0x00, 0x34, 0x02}},
        {0xF7, 1, {0x20}},
        {0xEA, 2, {0x00, 0x00}},
        {0xC0, 1, {0x1B}},
        {0xC1, 1, {0x01}},
        {0xC5, 2, {0x30, 0x30}},
        {0xC7, 1, {0xB7}},
        {0x36, 1, {0xC8}}, /* Portrait, BGR, rotate 180 degrees with MY and MX. */
        {0x3A, 1, {0x55}}, /* 16-bit RGB565. */
        {0xB1, 2, {0x00, 0x1A}},
        {0xB6, 2, {0x0A, 0xA2}},
        {0xF2, 1, {0x00}},
        {0x26, 1, {0x01}},
        {0xE0, 15, {0x0F, 0x2A, 0x28, 0x08, 0x0E, 0x08, 0x54, 0xA9,
                    0x43, 0x0A, 0x0F, 0x00, 0x00, 0x00, 0x00}},
        {0xE1, 15, {0x00, 0x15, 0x17, 0x07, 0x11, 0x06, 0x2B, 0x56,
                    0x3C, 0x05, 0x10, 0x0F, 0x3F, 0x3F, 0x0F}},
    };

    lcd_configure_gpio();
    bus_ready = lcd_configure_fsmc();
    if (!bus_ready) {
        return false;
    }

    HAL_Delay(20);
    HAL_GPIO_WritePin(GPIOE, LCD_RESET_PIN, GPIO_PIN_SET);
    HAL_Delay(120);
    LCD_COMMAND = 0x11; /* Sleep Out. */
    HAL_Delay(120);

    for (size_t entry = 0; entry < sizeof(config) / sizeof(config[0]); ++entry) {
        LCD_COMMAND = config[entry].command;
        for (uint8_t index = 0; index < config[entry].size; ++index) {
            LCD_DATA = config[entry].data[index];
        }
    }

    LCD_COMMAND = 0x29; /* Display On. */
    HAL_Delay(20);
    HAL_GPIO_WritePin(GPIOD, LCD_BACKLIGHT_PIN, GPIO_PIN_RESET);
    return true;
}

uint16_t lcd_panel_read_id(void)
{
    if (!bus_ready) {
        return 0;
    }

    LCD_COMMAND = 0xD3;
    (void)LCD_DATA; /* Dummy byte. */
    (void)LCD_DATA; /* Leading zero. */
    const uint16_t high = LCD_DATA & 0xFFu;
    const uint16_t low = LCD_DATA & 0xFFu;
    return (uint16_t)((high << 8) | low);
}

void lcd_panel_write_row(uint16_t y, const uint16_t pixels[LCD_PANEL_WIDTH])
{
    if (!bus_ready || y >= LCD_PANEL_HEIGHT || pixels == NULL) {
        return;
    }

    LCD_COMMAND = 0x2A; /* Column range. */
    LCD_DATA = 0;
    LCD_DATA = 0;
    LCD_DATA = (LCD_PANEL_WIDTH - 1) >> 8;
    LCD_DATA = (LCD_PANEL_WIDTH - 1) & 0xFFu;

    LCD_COMMAND = 0x2B; /* Start and end on the same scanline. */
    LCD_DATA = y >> 8;
    LCD_DATA = y & 0xFFu;
    LCD_DATA = y >> 8;
    LCD_DATA = y & 0xFFu;

    LCD_COMMAND = 0x2C;
    for (size_t x = 0; x < LCD_PANEL_WIDTH; ++x) {
        LCD_DATA = pixels[x];
    }
}
