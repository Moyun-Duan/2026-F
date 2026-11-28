#include "touch.h"

#include <stddef.h>

#include "lcd_panel.h"
#include "stm32f1xx_hal.h"

/* Guide XPT2046 pins, verified against LCD_Reference and the EmbedFire guide. */
#define TOUCH_SCK_PIN GPIO_PIN_0
#define TOUCH_MOSI_PIN GPIO_PIN_2
#define TOUCH_MISO_PIN GPIO_PIN_3
#define TOUCH_PEN_PIN GPIO_PIN_4
#define TOUCH_CS_PIN GPIO_PIN_13

#ifndef TOUCH_RAW_X_LEFT
#define TOUCH_RAW_X_LEFT 200u
#endif
#ifndef TOUCH_RAW_X_RIGHT
#define TOUCH_RAW_X_RIGHT 3900u
#endif
#ifndef TOUCH_RAW_Y_TOP
#define TOUCH_RAW_Y_TOP 3900u
#endif
#ifndef TOUCH_RAW_Y_BOTTOM
#define TOUCH_RAW_Y_BOTTOM 200u
#endif
#ifndef TOUCH_SWAP_AXES
#define TOUCH_SWAP_AXES 0
#endif

enum {
    CMD_X = 0xD0,
    CMD_Y = 0x90,
    SAMPLE_INTERVAL_MS = 2,
    PRESS_DEBOUNCE_MS = 16,
    RELEASE_DEBOUNCE_MS = 20,
    AXIS_SAMPLES = 3,
    MAX_AXIS_SPREAD = 120,
    MIN_CALIBRATION_SPAN = 500
};

typedef enum { TOUCH_IDLE, TOUCH_DEBOUNCE, TOUCH_SAMPLE, TOUCH_HELD, TOUCH_RELEASE } touch_state;

/* The reference maps both axes forward at MADCTL 0x48. The current portrait
 * value 0xC8 changes MY only, so the raw Y endpoints are exchanged. */
static touch_calibration active_calibration = {
    TOUCH_RAW_X_LEFT, TOUCH_RAW_X_RIGHT, TOUCH_RAW_Y_TOP, TOUCH_RAW_Y_BOTTOM, TOUCH_SWAP_AXES
};
static touch_state state;
static uint32_t last_poll_ms, state_since_ms;
static uint16_t samples[2 * AXIS_SAMPLES];
static uint8_t sample_count;

/* Each half-period includes at least 24 cycles at 72 MHz (333 ns), plus
 * loop and GPIO overhead. The shift loop can be interrupted by DMA/UART. */
static void spi_delay(void)
{
    for (unsigned cycle = 0; cycle < 24; ++cycle) {
        __NOP();
    }
}

static uint8_t transfer_byte(uint8_t outgoing)
{
    uint8_t incoming = 0;
    for (unsigned bit = 0; bit < 8; ++bit) {
        GPIOE->BSRR = (outgoing & 0x80u) ? TOUCH_MOSI_PIN : (uint32_t)TOUCH_MOSI_PIN << 16;
        outgoing <<= 1;
        spi_delay();
        GPIOE->BSRR = TOUCH_SCK_PIN;
        spi_delay();
        incoming <<= 1;
        if ((GPIOE->IDR & TOUCH_MISO_PIN) != 0) {
            incoming |= 1u;
        }
        GPIOE->BSRR = (uint32_t)TOUCH_SCK_PIN << 16;
    }
    return incoming;
}

static uint16_t sample_axis(uint8_t command)
{
    /* SPI mode 0: command, null bit, 12 ADC bits and 3 trailing clocks.
     * PD1/PD0 = 00 puts the chip back in auto power-down with PENIRQ enabled. */
    GPIOD->BSRR = (uint32_t)TOUCH_CS_PIN << 16;
    spi_delay();
    (void)transfer_byte(command);
    const uint16_t high = transfer_byte(0);
    const uint16_t low = transfer_byte(0);
    spi_delay();
    GPIOD->BSRR = TOUCH_CS_PIN;
    return (uint16_t)(((high << 8) | low) >> 3) & 0x0FFFu;
}

static bool pressed(void)
{
    return (GPIOE->IDR & TOUCH_PEN_PIN) == 0;
}

void touch_init(void)
{
    GPIO_InitTypeDef pin = {0};
    __HAL_RCC_GPIOD_CLK_ENABLE();
    __HAL_RCC_GPIOE_CLK_ENABLE();

    HAL_GPIO_WritePin(GPIOD, TOUCH_CS_PIN, GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOE, TOUCH_SCK_PIN | TOUCH_MOSI_PIN, GPIO_PIN_RESET);
    pin.Mode = GPIO_MODE_OUTPUT_PP;
    pin.Speed = GPIO_SPEED_FREQ_LOW;
    pin.Pin = TOUCH_CS_PIN;
    HAL_GPIO_Init(GPIOD, &pin);
    pin.Pin = TOUCH_SCK_PIN | TOUCH_MOSI_PIN;
    HAL_GPIO_Init(GPIOE, &pin);

    pin.Mode = GPIO_MODE_INPUT;
    pin.Pull = GPIO_PULLUP;
    pin.Pin = TOUCH_MISO_PIN | TOUCH_PEN_PIN;
    HAL_GPIO_Init(GPIOE, &pin);

    state = TOUCH_IDLE;
    last_poll_ms = 0;
    sample_count = 0;
    /* Send one conversion after power-up so PENIRQ can signal the first press. */
    (void)sample_axis(CMD_X);
}

static bool valid_calibration_axis(uint16_t start, uint16_t end)
{
    const int32_t span = (int32_t)end - start;
    return start <= 4095 && end <= 4095 &&
           (span >= MIN_CALIBRATION_SPAN || span <= -MIN_CALIBRATION_SPAN);
}

bool touch_set_calibration(const touch_calibration *calibration)
{
    if (calibration == NULL ||
        !valid_calibration_axis(calibration->x_at_left, calibration->x_at_right) ||
        !valid_calibration_axis(calibration->y_at_top, calibration->y_at_bottom)) {
        return false;
    }
    active_calibration = *calibration;
    return true;
}

static int32_t magnitude(int32_t value)
{
    return value < 0 ? -value : value;
}

static bool estimate_axis(uint16_t first, uint16_t second, int32_t pixel_first,
                          int32_t pixel_second, int32_t pixel_maximum,
                          uint16_t *raw_start, uint16_t *raw_end)
{
    const int32_t raw_span = (int32_t)second - first;
    const int32_t pixel_span = pixel_second - pixel_first;
    if (magnitude(raw_span) < MIN_CALIBRATION_SPAN) return false;

    int32_t start = first - raw_span * pixel_first / pixel_span;
    int32_t end = first + raw_span * (pixel_maximum - pixel_first) / pixel_span;
    /* Allow a little extrapolation from interior targets. Reject points
     * that would place a substantial part of the panel beyond the ADC. */
    if (start < -250 || start > 4345 || end < -250 || end > 4345) return false;
    if (start < 0) start = 0;
    if (start > 4095) start = 4095;
    if (end < 0) end = 0;
    if (end > 4095) end = 4095;
    *raw_start = (uint16_t)start;
    *raw_end = (uint16_t)end;
    return valid_calibration_axis(*raw_start, *raw_end);
}

bool touch_calibrate(const touch_point points[TOUCH_CAL_POINTS])
{
    if (points == NULL) return false;
    for (unsigned i = 0; i < TOUCH_CAL_POINTS; ++i) {
        if (points[i].raw_x > 4095 || points[i].raw_y > 4095) return false;
    }

    const touch_point *left_top = &points[0];
    const touch_point *right_top = &points[1];
    const touch_point *left_bottom = &points[2];
    const int32_t right_x = (int32_t)right_top->raw_x - left_top->raw_x;
    const int32_t right_y = (int32_t)right_top->raw_y - left_top->raw_y;
    const int32_t down_x = (int32_t)left_bottom->raw_x - left_top->raw_x;
    const int32_t down_y = (int32_t)left_bottom->raw_y - left_top->raw_y;

    touch_calibration next = {0};
    next.swap_axes = magnitude(right_y) > magnitude(right_x);
    const int32_t horizontal = magnitude(next.swap_axes ? right_y : right_x);
    const int32_t horizontal_leak = magnitude(next.swap_axes ? right_x : right_y);
    const int32_t vertical = magnitude(next.swap_axes ? down_x : down_y);
    const int32_t vertical_leak = magnitude(next.swap_axes ? down_y : down_x);
    if (horizontal < MIN_CALIBRATION_SPAN || vertical < MIN_CALIBRATION_SPAN ||
        horizontal_leak * 4 > horizontal || vertical_leak * 4 > vertical) {
        return false;
    }

    if (!estimate_axis(next.swap_axes ? left_top->raw_y : left_top->raw_x,
                       next.swap_axes ? right_top->raw_y : right_top->raw_x,
                       TOUCH_CAL_LEFT, TOUCH_CAL_RIGHT, LCD_PANEL_WIDTH - 1,
                       &next.x_at_left, &next.x_at_right) ||
        !estimate_axis(next.swap_axes ? left_top->raw_x : left_top->raw_y,
                       next.swap_axes ? left_bottom->raw_x : left_bottom->raw_y,
                       TOUCH_CAL_TOP, TOUCH_CAL_BOTTOM, LCD_PANEL_HEIGHT - 1,
                       &next.y_at_top, &next.y_at_bottom)) {
        return false;
    }

    return touch_set_calibration(&next);
}

static bool stable_axis(const uint16_t axis[AXIS_SAMPLES], uint16_t *middle)
{
    uint16_t low = 4095, high = 0;
    uint32_t sum = 0;
    for (unsigned i = 0; i < AXIS_SAMPLES; ++i) {
        if (axis[i] < low) low = axis[i];
        if (axis[i] > high) high = axis[i];
        sum += axis[i];
    }
    if (low < 30 || high > 4065 || (high - low) > MAX_AXIS_SPREAD) {
        return false;
    }
    *middle = (uint16_t)(sum - low - high);
    return true;
}

static uint16_t map_axis(uint16_t value, uint16_t start, uint16_t end, int32_t maximum)
{
    const int32_t pixel = ((int32_t)value - start) * maximum / ((int32_t)end - start);
    if (pixel < 0) return 0;
    if (pixel > maximum) return (uint16_t)maximum;
    return (uint16_t)pixel;
}

static bool sample_point(touch_point *point)
{
    samples[sample_count] = sample_axis(sample_count < AXIS_SAMPLES ? CMD_X : CMD_Y);
    if (++sample_count < 2 * AXIS_SAMPLES) return false;
    sample_count = 0;

    uint16_t raw_x, raw_y;
    if (!stable_axis(samples, &raw_x) || !stable_axis(samples + AXIS_SAMPLES, &raw_y)) {
        return false;
    }

    const uint16_t x = active_calibration.swap_axes ? raw_y : raw_x;
    const uint16_t y = active_calibration.swap_axes ? raw_x : raw_y;
    point->x = map_axis(x, active_calibration.x_at_left, active_calibration.x_at_right,
                        LCD_PANEL_WIDTH - 1);
    point->y = map_axis(y, active_calibration.y_at_top, active_calibration.y_at_bottom,
                        LCD_PANEL_HEIGHT - 1);
    point->raw_x = raw_x;
    point->raw_y = raw_y;
    return true;
}

bool touch_poll(uint32_t now_ms, touch_point *point)
{
    if (point == NULL || (uint32_t)(now_ms - last_poll_ms) < SAMPLE_INTERVAL_MS) {
        return false;
    }
    last_poll_ms = now_ms;
    const bool is_pressed = pressed();

    switch (state) {
    case TOUCH_IDLE:
        if (is_pressed) {
            state = TOUCH_DEBOUNCE;
            state_since_ms = now_ms;
        }
        break;
    case TOUCH_DEBOUNCE:
        if (!is_pressed) {
            state = TOUCH_IDLE;
        } else if ((uint32_t)(now_ms - state_since_ms) >= PRESS_DEBOUNCE_MS) {
            sample_count = 0;
            state = TOUCH_SAMPLE;
        }
        break;
    case TOUCH_SAMPLE:
        if (!is_pressed) {
            state = TOUCH_IDLE;
        } else if (sample_point(point)) {
            state = TOUCH_HELD;
            return true;
        }
        break;
    case TOUCH_HELD:
        if (!is_pressed) {
            state = TOUCH_RELEASE;
            state_since_ms = now_ms;
        }
        break;
    case TOUCH_RELEASE:
        if (is_pressed) {
            state = TOUCH_HELD;
        } else if ((uint32_t)(now_ms - state_since_ms) >= RELEASE_DEBOUNCE_MS) {
            state = TOUCH_IDLE;
        }
        break;
    }

    return false;
}
