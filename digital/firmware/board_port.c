#include "board_port.h"
#include "ad9910.h"
#include "board_config.h"
#include "dpll.h"
#include "lcd_view.h"
#include "touch.h"
#include <stdio.h>
#include <string.h>

static TIM_HandleTypeDef timer;
static TIM_HandleTypeDef dpll_timer;
static DMA_HandleTypeDef capture_dma;
static UART_HandleTypeDef uart;
static uint16_t captures[128];
static volatile uint32_t capture_sequence;
static volatile uint8_t completed_half;
static volatile bool capture_error;
static uint32_t processed_sequence, dropped_blocks;
static uint8_t rx_byte;
static volatile uint8_t rx_head, rx_tail;
static uint8_t rx_ring[64];
static volatile bool tx_busy;
static char tx_buffer[224];
static ec_frequency meter;
static ec_button buttons[3];
static ec_visual_sample latest_visual;
static uint32_t last_report_ms, last_buttons_ms, beep_end_ms;
static bool beep_on;
static lcd_controls controls;
static touch_point calibration_points[TOUCH_CAL_POINTS];
static bool actuator_ok = true;

#if EC_ANALOG_CONTROL_AVAILABLE
/* JP2 control interface. Use the external board's pull-up on active-low Y_EN_N. */
#define Y_ENABLE_PIN GPIO_PIN_2                        /* PD2 */
#define Y_BUS_MASK (GPIO_PIN_8 | GPIO_PIN_9 | GPIO_PIN_10 | GPIO_PIN_11 | GPIO_PIN_12)
#define PLL_LOCK_PIN GPIO_PIN_6                        /* PC6 */
#define INPUT_DISCONNECTED_PIN GPIO_PIN_7              /* PC7 */

static void analog_gpio_init(void) {
    GPIO_InitTypeDef pins = {0};
    __HAL_RCC_GPIOD_CLK_ENABLE();
    GPIOD->BSRR = Y_ENABLE_PIN;
    GPIOC->BRR = Y_BUS_MASK;
    pins.Pin = Y_ENABLE_PIN;
    pins.Mode = GPIO_MODE_OUTPUT_PP;
    pins.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOD, &pins);
    pins.Pin = Y_BUS_MASK;
    HAL_GPIO_Init(GPIOC, &pins);
    pins.Pin = PLL_LOCK_PIN | INPUT_DISCONNECTED_PIN;
    pins.Mode = GPIO_MODE_INPUT;
    pins.Pull = GPIO_PULLDOWN;
    HAL_GPIO_Init(GPIOC, &pins);
}
#endif

static void require(HAL_StatusTypeDef status) {
    if (status != HAL_OK) board_error();
}

static void clock_init(void) {
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};
    osc.OscillatorType = RCC_OSCILLATORTYPE_HSE;
    osc.HSEState = RCC_HSE_ON;
    osc.HSEPredivValue = RCC_HSE_PREDIV_DIV1;
    osc.HSIState = RCC_HSI_ON;
    osc.PLL.PLLState = RCC_PLL_ON;
    osc.PLL.PLLSource = RCC_PLLSOURCE_HSE;
    osc.PLL.PLLMUL = RCC_PLL_MUL9;
    require(HAL_RCC_OscConfig(&osc));
    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                    RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV2;
    clk.APB2CLKDivider = RCC_HCLK_DIV1;
    require(HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_2));
}

static void gpio_init(void) {
    GPIO_InitTypeDef gpio = {0};
    __HAL_RCC_AFIO_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOC_CLK_ENABLE();
    __HAL_RCC_GPIOE_CLK_ENABLE();
    /* Preserve SWD; release JTAG only. */
    __HAL_AFIO_REMAP_SWJ_NOJTAG();
    /* The board's W25Q shares PA5/PA6/PA7 with DDS and input capture. */
    HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_SET);
    gpio.Pin = GPIO_PIN_0;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOC, &gpio);
    HAL_GPIO_WritePin(GPIOB, EC_LED_RED_PIN | EC_LED_GREEN_PIN | EC_LED_BLUE_PIN, GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOA, EC_BUZZER_PIN, GPIO_PIN_RESET);
    gpio.Pin = EC_LED_RED_PIN | EC_LED_GREEN_PIN | EC_LED_BLUE_PIN;
    gpio.Mode = GPIO_MODE_OUTPUT_PP; gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOB, &gpio);
    gpio.Pin = EC_BUZZER_PIN; HAL_GPIO_Init(GPIOA, &gpio);
    gpio.Mode = GPIO_MODE_INPUT; gpio.Pull = GPIO_PULLDOWN;
    gpio.Pin = EC_KEY_LINE_PIN; HAL_GPIO_Init(EC_KEY_LINE_PORT, &gpio);
    gpio.Pin = EC_KEY_CIRCLE_PIN; HAL_GPIO_Init(EC_KEY_CIRCLE_PORT, &gpio);
    gpio.Pin = EC_KEY_INFINITY_PIN; gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(EC_KEY_INFINITY_PORT, &gpio);
}

static void uart_init(void) {
    GPIO_InitTypeDef gpio = {0};
    __HAL_RCC_USART1_CLK_ENABLE();
    gpio.Pin = GPIO_PIN_9; gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Speed = GPIO_SPEED_FREQ_HIGH; HAL_GPIO_Init(GPIOA, &gpio);
    gpio.Pin = GPIO_PIN_10; gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_PULLUP; HAL_GPIO_Init(GPIOA, &gpio);
    uart.Instance = USART1;
    uart.Init.BaudRate = EC_UART_BAUD;
    uart.Init.WordLength = UART_WORDLENGTH_8B;
    uart.Init.StopBits = UART_STOPBITS_1;
    uart.Init.Parity = UART_PARITY_NONE;
    uart.Init.Mode = UART_MODE_TX_RX;
    uart.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    uart.Init.OverSampling = UART_OVERSAMPLING_16;
    require(HAL_UART_Init(&uart));
    HAL_NVIC_SetPriority(USART1_IRQn, 3, 0);
    HAL_NVIC_EnableIRQ(USART1_IRQn);
    require(HAL_UART_Receive_IT(&uart, &rx_byte, 1));
}

static void dpll_capture_init(void) {
    TIM_IC_InitTypeDef ic = {0};
    GPIO_InitTypeDef gpio = {0};

    __HAL_RCC_TIM2_CLK_ENABLE();
    gpio.Pin = EC_DPLL_X_PIN | EC_DPLL_Y_PIN;
    gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &gpio);

    dpll_timer.Instance = TIM2;
    dpll_timer.Init.Prescaler = 2; /* TIM2 16-bit: 72 MHz / 3 = 24 MHz */
    dpll_timer.Init.CounterMode = TIM_COUNTERMODE_UP;
    dpll_timer.Init.Period = 0xFFFFu;
    dpll_timer.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    dpll_timer.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    require(HAL_TIM_IC_Init(&dpll_timer));

    ic.ICPolarity = TIM_INPUTCHANNELPOLARITY_RISING;
    ic.ICSelection = TIM_ICSELECTION_DIRECTTI;
    ic.ICPrescaler = TIM_ICPSC_DIV1;
    ic.ICFilter = 0;
    require(HAL_TIM_IC_ConfigChannel(&dpll_timer, &ic, TIM_CHANNEL_3));
    require(HAL_TIM_IC_ConfigChannel(&dpll_timer, &ic, TIM_CHANNEL_4));

    HAL_NVIC_SetPriority(TIM2_IRQn, 0, 0);
    HAL_NVIC_EnableIRQ(TIM2_IRQn);
    require(HAL_TIM_IC_Start_IT(&dpll_timer, TIM_CHANNEL_3));
    require(HAL_TIM_IC_Start(&dpll_timer, TIM_CHANNEL_4));
}

static void capture_init(void) {
    TIM_IC_InitTypeDef ic = {0};
    GPIO_InitTypeDef gpio = {0};
    __HAL_RCC_TIM3_CLK_ENABLE(); __HAL_RCC_DMA1_CLK_ENABLE();
    gpio.Pin = EC_CAPTURE_PIN; gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_PULLDOWN; HAL_GPIO_Init(GPIOA, &gpio);
    timer.Instance = TIM3;
    timer.Init.Prescaler = 1; /* TIM3 clock=72MHz, counter=36MHz */
    timer.Init.CounterMode = TIM_COUNTERMODE_UP;
    timer.Init.Period = 65535;
    timer.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
    timer.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    require(HAL_TIM_IC_Init(&timer));
    ic.ICPolarity = TIM_INPUTCHANNELPOLARITY_RISING;
    ic.ICSelection = TIM_ICSELECTION_DIRECTTI;
    ic.ICPrescaler = TIM_ICPSC_DIV1;
    ic.ICFilter = 4;
    require(HAL_TIM_IC_ConfigChannel(&timer, &ic, TIM_CHANNEL_1));
    capture_dma.Instance = DMA1_Channel6;
    capture_dma.Init.Direction = DMA_PERIPH_TO_MEMORY;
    capture_dma.Init.PeriphInc = DMA_PINC_DISABLE;
    capture_dma.Init.MemInc = DMA_MINC_ENABLE;
    capture_dma.Init.PeriphDataAlignment = DMA_PDATAALIGN_HALFWORD;
    capture_dma.Init.MemDataAlignment = DMA_MDATAALIGN_HALFWORD;
    capture_dma.Init.Mode = DMA_CIRCULAR;
    capture_dma.Init.Priority = DMA_PRIORITY_HIGH;
    require(HAL_DMA_Init(&capture_dma));
    __HAL_LINKDMA(&timer, hdma[TIM_DMA_ID_CC1], capture_dma);
    HAL_NVIC_SetPriority(DMA1_Channel6_IRQn, 1, 0);
    HAL_NVIC_EnableIRQ(DMA1_Channel6_IRQn);
    ec_frequency_init(&meter, EC_CAPTURE_TIMER_HZ, 64);
    require(HAL_TIM_IC_Start_DMA(&timer, TIM_CHANNEL_1, (uint32_t *)(void *)captures, 128));
}

void board_init(void) {
    HAL_Init(); clock_init(); gpio_init();
#if EC_ANALOG_CONTROL_AVAILABLE
    analog_gpio_init();
#endif
    uart_init(); lcd_view_init(); touch_init();
    (void)ad9910_init(AD9910_DEFAULT_REFCLK_HZ, AD9910_DEFAULT_MULTIPLIER);
    dpll_init(EC_DPLL_TIMER_HZ, ad9910_sysclk_hz());
    dpll_capture_init();
    capture_init();
}

ec_capabilities board_capabilities(void) {
    return (ec_capabilities){true, ad9910_ready(),
                             EC_CALIBRATED_VISION_AVAILABLE};
}

static void capture_poll(uint32_t now_ms) {
    uint16_t local[64];
    uint32_t seq;
    uint8_t half;
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    seq = capture_sequence; half = completed_half;
    if (__HAL_TIM_GET_FLAG(&timer, TIM_FLAG_CC1OF)) {
        __HAL_TIM_CLEAR_FLAG(&timer, TIM_FLAG_CC1OF);
        ec_frequency_reset(&meter); processed_sequence = seq; ++dropped_blocks;
        __set_PRIMASK(primask); return;
    }
    if (capture_error) {
        ec_frequency_reset(&meter); ++dropped_blocks; capture_error = false;
    }
    if (seq == processed_sequence) { __set_PRIMASK(primask); return; }
    /* Do not read the half that DMA has already started to overwrite. */
    if ((__HAL_DMA_GET_COUNTER(&capture_dma) > 64u ? 0u : 1u) == half) {
        ec_frequency_reset(&meter); processed_sequence = seq; ++dropped_blocks;
        __set_PRIMASK(primask); return;
    }
    if ((uint32_t)(seq-processed_sequence) != 1u) {
        ec_frequency_reset(&meter); ++dropped_blocks;
    }
    memcpy(local, &captures[half*64u], sizeof(local));
    processed_sequence = seq;
    if ((__HAL_DMA_GET_COUNTER(&capture_dma) > 64u ? 0u : 1u) == half) {
        ec_frequency_reset(&meter); ++dropped_blocks;
        __set_PRIMASK(primask); return;
    }
    __set_PRIMASK(primask);
    for (size_t i=0; i<64; ++i) (void)ec_frequency_capture(&meter, local[i], now_ms);
}

static void stop_output(ec_app *app) {
    ec_app_stop(app);
    actuator_ok = true;
    controls.dds_frequency_millihz = 0;
    if (ad9910_ready()) (void)ad9910_mute();
}

static void start_shape(ec_app *app, ec_shape shape, bool automatic, uint32_t now_ms) {
    if (controls.page == LCD_DDS) stop_output(app);
    controls.page = automatic ? LCD_AUTO : LCD_WIRED;
    actuator_ok = true;
    (void)ec_app_start(app, shape, automatic, now_ms);
}

static void bench_output(ec_app *app, uint32_t frequency) {
    if (controls.page != LCD_DDS) stop_output(app);
    controls.page = LCD_DDS;
    controls.dds_frequency_millihz =
        ad9910_ready() && ad9910_set_div(frequency, 0, app->output.amplitude_div) ? frequency : 0u;
}

static void control_action(ec_app *app, lcd_action action, uint32_t now_ms) {
    switch (action) {
    case LCD_ACTION_WIRED:
    case LCD_ACTION_AUTO:
        if (controls.page == LCD_DDS) stop_output(app);
        controls.page = action == LCD_ACTION_WIRED ? LCD_WIRED : LCD_AUTO;
        break;
    case LCD_ACTION_DDS:
        if (controls.page != LCD_DDS) stop_output(app);
        controls.page = LCD_DDS;
        break;
    case LCD_ACTION_LINE:
    case LCD_ACTION_CIRCLE:
    case LCD_ACTION_INFINITY:
        start_shape(app, (ec_shape)(action - LCD_ACTION_LINE), controls.page == LCD_AUTO, now_ms);
        break;
    case LCD_ACTION_AMP_2:
    case LCD_ACTION_AMP_4:
    case LCD_ACTION_AMP_6:
    case LCD_ACTION_AMP_8:
        if (ec_app_set_amplitude(app, (uint8_t)(2u * (action - LCD_ACTION_AMP_2 + 1u))) &&
            controls.page == LCD_DDS && controls.dds_frequency_millihz)
            bench_output(app, controls.dds_frequency_millihz);
        break;
    case LCD_ACTION_STOP:
        stop_output(app);
        if (controls.page == LCD_CAL) controls.page = LCD_DDS;
        break;
    case LCD_ACTION_DDS_10: bench_output(app, 10000000u); break;
    case LCD_ACTION_DDS_20: bench_output(app, 20000000u); break;
    case LCD_ACTION_CAL:
        stop_output(app);
        controls.page = LCD_CAL;
        controls.calibration_step = 0;
        controls.calibration_status = NULL;
        break;
    case LCD_ACTION_NONE: break;
    }
}

static void command(ec_app *app, uint8_t c, uint32_t now_ms) {
    switch (c) {
    case 'd': start_shape(app, EC_DIRECT, false, now_ms); break;
    case 'q': start_shape(app, EC_CIRCLE, false, now_ms); break;
    case 'f': start_shape(app, EC_INFINITY, false, now_ms); break;
    case 'l': start_shape(app, EC_DIRECT, true, now_ms); break;
    case 'c': start_shape(app, EC_CIRCLE, true, now_ms); break;
    case 'i': start_shape(app, EC_INFINITY, true, now_ms); break;
    case '2': case '4': case '6': case '8':
        control_action(app, (lcd_action)(LCD_ACTION_AMP_2 + (c-'2')/2), now_ms);
        break;
    case 's': control_action(app, LCD_ACTION_STOP, now_ms); break;
    case 'u': control_action(app, LCD_ACTION_DDS_10, now_ms); break;
    case 'v': control_action(app, LCD_ACTION_DDS_20, now_ms); break;
    case 't': case 'T': control_action(app, LCD_ACTION_CAL, now_ms); break;
    case '?': last_report_ms = now_ms-250u; break;
    }
}

static void poll_touch(ec_app *app, uint32_t now_ms) {
    touch_point point;
    if (!touch_poll(now_ms, &point)) return;
    if (controls.page != LCD_CAL) {
        control_action(app, lcd_view_action(controls.page, point.x, point.y), now_ms);
        return;
    }
    calibration_points[controls.calibration_step++] = point;
    if (controls.calibration_step == TOUCH_CAL_POINTS) {
        controls.calibration_status = touch_calibrate(calibration_points) ? "TOUCH CAL OK" : "RETRY TOUCH CAL";
        controls.calibration_step = 0;
        controls.page = LCD_DDS;
    }
}

static bool apply_output(const ec_output *output) {
    if (controls.page != LCD_DDS && output->enabled && output->route == EC_OUTPUT_INDEPENDENT) {
        if (!ad9910_set_div(output->output_millihz, output->phase_mdeg, output->amplitude_div)) {
            const ec_output off = {0};
            (void)board_analog_apply(&off);
            return false;
        }
    } else if (controls.page != LCD_DDS &&
               (output->route == EC_OUTPUT_OFF || output->route == EC_OUTPUT_PROBE) &&
               ad9910_ready() && !ad9910_mute()) {
        const ec_output off = {0};
        (void)board_analog_apply(&off);
        return false;
    }
    return board_analog_apply(output);
}

void board_poll(ec_app *app) {
    ec_inputs input = {0};
    dpll_sample dpll;
    uint32_t now_ms = HAL_GetTick();
    capture_poll(now_ms);
    dpll_task(now_ms);
    dpll_get_sample(&dpll);
    while (rx_tail != rx_head) {
        uint8_t c = rx_ring[rx_tail];
        rx_tail = (uint8_t)((rx_tail+1u) % sizeof(rx_ring));
        command(app, c, now_ms);
    }
    poll_touch(app, now_ms);
    if ((uint32_t)(now_ms-last_buttons_ms) >= 1u) {
        bool levels[3] = {
            HAL_GPIO_ReadPin(EC_KEY_LINE_PORT, EC_KEY_LINE_PIN)==GPIO_PIN_SET,
            HAL_GPIO_ReadPin(EC_KEY_CIRCLE_PORT, EC_KEY_CIRCLE_PIN)==GPIO_PIN_SET,
            HAL_GPIO_ReadPin(EC_KEY_INFINITY_PORT, EC_KEY_INFINITY_PIN)==GPIO_PIN_RESET
        };
        last_buttons_ms = now_ms;
        for (unsigned i=0; i<3; ++i)
            if (ec_button_step(&buttons[i], levels[i], now_ms) && controls.page != LCD_CAL)
                start_shape(app, (ec_shape)i, true, now_ms);
    }
    input.wired_frequency_valid =
        dpll.signal_ok && (uint32_t)(now_ms-dpll.timestamp_ms) <= 200u;
    input.wired_millihz = dpll.reference_millihz;
    input.wired_timestamp_ms = dpll.timestamp_ms;
    input.pll_locked = board_pll_locked();
    input.input_disconnected = board_input_disconnected();
    {
        ec_visual_sample incoming = {0};
        if (board_visual_read(&incoming)) latest_visual = incoming;
        input.visual = latest_visual;
    }
    input.actuator_ok = actuator_ok;
    ec_app_tick(app, &input, now_ms);
    actuator_ok = apply_output(&app->output);
    controls.dds_ready = ad9910_ready();
    if (app->success_pulse) { beep_on = true; beep_end_ms = now_ms+150u; }
    if (beep_on && (int32_t)(now_ms-beep_end_ms)>=0) beep_on = false;
    HAL_GPIO_WritePin(GPIOA, EC_BUZZER_PIN, beep_on ? GPIO_PIN_SET : GPIO_PIN_RESET);
    HAL_GPIO_WritePin(GPIOB, EC_LED_RED_PIN, app->state==EC_FAULT ? GPIO_PIN_RESET : GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOB, EC_LED_GREEN_PIN,
        app->state==EC_AUTO_HOLD || app->state==EC_WIRED_RUN ? GPIO_PIN_RESET : GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOB, EC_LED_BLUE_PIN, (now_ms/500u)%2u ? GPIO_PIN_SET : GPIO_PIN_RESET);
    if (!tx_busy && (uint32_t)(now_ms-last_report_ms)>=250u) {
        int length;
        last_report_ms = now_ms;
        length = snprintf(tx_buffer, sizeof(tx_buffer),
            "t=%lu state=%s fault=%u shape=%u amp=%u freq_mHz=%lu valid=%u dma_drop=%lu hold5s=%u lcd_id=%04X dds=%u dds_mHz=%lu\r\n",
            (unsigned long)now_ms, ec_state_name(app->state), (unsigned)app->fault,
            (unsigned)app->output.shape, (unsigned)app->output.amplitude_div,
            (unsigned long)dpll.reference_millihz, (unsigned)input.wired_frequency_valid,
            (unsigned long)dropped_blocks, (unsigned)app->hold_qualified,
            (unsigned)lcd_view_panel_id(), (unsigned)ad9910_get_status(),
            (unsigned long)controls.dds_frequency_millihz);
        if (length>0 && (size_t)length<sizeof(tx_buffer)) {
            tx_busy = true;
            if (HAL_UART_Transmit_IT(&uart, (uint8_t *)tx_buffer, (uint16_t)length)!=HAL_OK)
                tx_busy = false;
        }
    }
    lcd_view_poll(app, &input, &controls, now_ms, dropped_blocks);
}

bool board_analog_apply(const ec_output *output) {
    static dpll_mode active_mode = DPLL_OFF;
    static uint8_t active_div;
    dpll_mode mode;

    if (controls.page == LCD_DDS) {
        if (active_mode != DPLL_OFF) {
            dpll_set_mode(DPLL_OFF);
            active_mode = DPLL_OFF;
        }
        return true;
    }

    if (output->route == EC_OUTPUT_INDEPENDENT) {
        if (active_mode != DPLL_OFF) {
            dpll_set_mode(DPLL_OFF);
            active_mode = DPLL_OFF;
        }
        return true; /* bench_output() owns the DDS profile in this route */
    }

    if (output->route == EC_OUTPUT_WIRED && output->shape != EC_DIRECT) {
        if (!ad9910_ready()) return false;
        mode = output->shape == EC_CIRCLE ? DPLL_CIRCLE : DPLL_INFINITY;
        if (active_mode != mode) {
            dpll_set_mode(mode);
            active_mode = mode;
        }
        if (active_div != output->amplitude_div) {
            dpll_set_amplitude(output->amplitude_div);
            active_div = output->amplitude_div;
        }
        return true;
    }

    if (output->route == EC_OUTPUT_WIRED && output->shape == EC_DIRECT) {
        if (active_mode != DPLL_DIRECT) {
            dpll_set_mode(DPLL_DIRECT);
            active_mode = DPLL_DIRECT;
        }
        return ad9910_ready() ? ad9910_mute() : true;
    }

    if (active_mode != DPLL_OFF) {
        dpll_set_mode(DPLL_OFF);
        active_mode = DPLL_OFF;
    }
    return ad9910_ready() ? ad9910_mute() : true;
}

bool board_pll_locked(void) {
    dpll_sample sample;
    dpll_get_sample(&sample);
    return sample.signal_ok && sample.locked;
}

bool board_input_disconnected(void) { return false; }
__weak bool board_visual_read(ec_visual_sample *sample) { (void)sample; return false; }

void board_error(void) { __disable_irq(); for (;;) { } }
void USART1_IRQHandler(void) { HAL_UART_IRQHandler(&uart); }
void DMA1_Channel6_IRQHandler(void) { HAL_DMA_IRQHandler(&capture_dma); }
void TIM2_IRQHandler(void) { HAL_TIM_IRQHandler(&dpll_timer); }
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *handle) {
    uint8_t next;
    if (handle->Instance != USART1) return;
    next = (uint8_t)((rx_head+1u)%sizeof(rx_ring));
    if (next != rx_tail) { rx_ring[rx_head] = rx_byte; rx_head = next; }
    (void)HAL_UART_Receive_IT(handle, &rx_byte, 1);
}
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *handle) {
    if (handle->Instance==USART1) tx_busy=false;
}
void HAL_UART_ErrorCallback(UART_HandleTypeDef *handle) {
    if (handle->Instance==USART1) (void)HAL_UART_Receive_IT(handle, &rx_byte, 1);
}
void HAL_TIM_IC_CaptureHalfCpltCallback(TIM_HandleTypeDef *handle) {
    if (handle->Instance==TIM3) { completed_half=0; ++capture_sequence; }
}
void HAL_TIM_IC_CaptureCallback(TIM_HandleTypeDef *handle) {
    if (handle->Instance == TIM2 && handle->Channel == HAL_TIM_ACTIVE_CHANNEL_3) {
        if (__HAL_TIM_GET_FLAG(handle, TIM_FLAG_CC3OF)) {
            __HAL_TIM_CLEAR_FLAG(handle, TIM_FLAG_CC3OF);
            dpll_reset_capture();
        } else {
            dpll_on_capture(HAL_TIM_ReadCapturedValue(handle, TIM_CHANNEL_3),
                            HAL_TIM_ReadCapturedValue(handle, TIM_CHANNEL_4));
        }
    }
    if (handle->Instance == TIM3) { completed_half=1; ++capture_sequence; }
}
void HAL_TIM_ErrorCallback(TIM_HandleTypeDef *handle) {
    if (handle->Instance==TIM3) capture_error=true;
}
