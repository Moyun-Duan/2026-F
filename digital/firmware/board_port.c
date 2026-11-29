#include "board_port.h"
#include "ad9910.h"
#include "board_config.h"
#include "dpll.h"
#include "ec_vision_input.h"
#include "lcd_view.h"
#include "touch.h"
#include <stdio.h>
#include <string.h>

static TIM_HandleTypeDef timer;
static TIM_HandleTypeDef dpll_timer;
static DMA_HandleTypeDef capture_dma;
static DMA_HandleTypeDef feedback_dma;
enum { FEEDBACK_SIZE = 16, UART_RX_SIZE = 128 };
static volatile uint16_t feedback_captures[FEEDBACK_SIZE];
static uint16_t feedback_cursor, feedback_history;
static volatile uint32_t last_x_edge_ms, dpll_overcaptures;
static volatile bool x_edge_seen;
static UART_HandleTypeDef uart;
static uint16_t captures[128];
static volatile uint32_t capture_sequence;
static volatile uint8_t completed_half;
static volatile bool capture_error;
static uint32_t processed_sequence, dropped_blocks;
static uint8_t rx_byte;
static volatile uint8_t rx_head, rx_tail;
static uint8_t rx_ring[UART_RX_SIZE];
static volatile bool tx_busy;
static char tx_buffer[320];
static ec_frequency meter;
static ec_button buttons[3];
static ec_vision_input vision;
static ec_button open_contact;
static uint32_t last_report_ms, last_buttons_ms, beep_end_ms;
static bool beep_on;
static lcd_controls controls;
static touch_point calibration_points[TOUCH_CAL_POINTS];
static bool actuator_ok = true;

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
    /* Isolate the board W25Q MISO from optional PA6 bench capture. */
    HAL_GPIO_WritePin(GPIOC, GPIO_PIN_0, GPIO_PIN_SET);
    gpio.Pin = GPIO_PIN_0;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOC, &gpio);
    HAL_GPIO_WritePin(EC_Y_MODE_PORT, EC_Y_MODE_PIN, GPIO_PIN_SET);
    gpio.Pin = EC_Y_MODE_PIN;
    HAL_GPIO_Init(EC_Y_MODE_PORT, &gpio);
    HAL_GPIO_WritePin(GPIOB, EC_LED_RED_PIN | EC_LED_GREEN_PIN | EC_LED_BLUE_PIN, GPIO_PIN_SET);
    HAL_GPIO_WritePin(GPIOA, EC_BUZZER_PIN, GPIO_PIN_RESET);
    gpio.Pin = EC_LED_RED_PIN | EC_LED_GREEN_PIN | EC_LED_BLUE_PIN;
    gpio.Mode = GPIO_MODE_OUTPUT_PP; gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOB, &gpio);
    gpio.Pin = EC_BUZZER_PIN; HAL_GPIO_Init(GPIOA, &gpio);
    gpio.Mode = GPIO_MODE_INPUT; gpio.Pull = GPIO_PULLDOWN;
    gpio.Pin = EC_KEY_LINE_PIN; HAL_GPIO_Init(EC_KEY_LINE_PORT, &gpio);
    gpio.Pin = EC_KEY_CIRCLE_PIN; HAL_GPIO_Init(EC_KEY_CIRCLE_PORT, &gpio);
    gpio.Pin = EC_X_OPEN_PIN; HAL_GPIO_Init(EC_X_OPEN_PORT, &gpio);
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

    __HAL_RCC_TIM2_CLK_ENABLE(); __HAL_RCC_DMA1_CLK_ENABLE();
    gpio.Pin = EC_DPLL_X_PIN | EC_DPLL_Y_PIN;
    gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_PULLDOWN;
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

    feedback_dma.Instance = DMA1_Channel7;
    feedback_dma.Init.Direction = DMA_PERIPH_TO_MEMORY;
    feedback_dma.Init.PeriphInc = DMA_PINC_DISABLE;
    feedback_dma.Init.MemInc = DMA_MINC_ENABLE;
    feedback_dma.Init.PeriphDataAlignment = DMA_PDATAALIGN_HALFWORD;
    feedback_dma.Init.MemDataAlignment = DMA_MDATAALIGN_HALFWORD;
    feedback_dma.Init.Mode = DMA_CIRCULAR;
    feedback_dma.Init.Priority = DMA_PRIORITY_VERY_HIGH;
    require(HAL_DMA_Init(&feedback_dma));
    __HAL_LINKDMA(&dpll_timer, hdma[TIM_DMA_ID_CC4], feedback_dma);
    require(HAL_TIM_IC_Start_DMA(&dpll_timer, TIM_CHANNEL_4,
                                 (uint32_t *)(uintptr_t)feedback_captures, FEEDBACK_SIZE));
    /* X samples the ring directly. Y never needs an edge or block interrupt. */
    __HAL_DMA_DISABLE_IT(&feedback_dma, DMA_IT_TC | DMA_IT_HT | DMA_IT_TE);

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
    uart_init(); lcd_view_init(); touch_init();
    (void)ad9910_init(AD9910_DEFAULT_REFCLK_HZ, AD9910_DEFAULT_MULTIPLIER);
    dpll_init(EC_DPLL_TIMER_HZ, ad9910_sysclk_hz());
    dpll_capture_init();
    capture_init();
}

ec_capabilities board_capabilities(void) {
    return (ec_capabilities){true, ad9910_ready(), false};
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
    dpll_set_mode(DPLL_OFF);
    HAL_GPIO_WritePin(EC_Y_MODE_PORT, EC_Y_MODE_PIN, GPIO_PIN_SET);
    if (ad9910_ready()) (void)ad9910_mute();
}

static bool auto_running(const ec_app *app) {
    return app->automatic && app->state != EC_OFF && app->state != EC_FAULT;
}

static void start_shape(ec_app *app, ec_shape shape, bool automatic, uint32_t now_ms) {
    if (auto_running(app)) return;
    if (controls.page == LCD_DDS) stop_output(app);
    dpll_set_mode(DPLL_OFF);
    HAL_GPIO_WritePin(EC_Y_MODE_PORT, EC_Y_MODE_PIN, GPIO_PIN_SET);
    controls.page = automatic ? LCD_AUTO : LCD_WIRED;
    actuator_ok = true;
    (void)ec_app_start(app, shape, automatic, now_ms);
}

static void bench_output(ec_app *app, uint32_t frequency) {
    if (auto_running(app)) return;
    if (controls.page != LCD_DDS) stop_output(app);
    controls.page = LCD_DDS;
    controls.dds_frequency_millihz =
        ad9910_ready() && ad9910_set_div(frequency, 0, app->output.amplitude_div) ? frequency : 0u;
}

static void control_action(ec_app *app, lcd_action action, uint32_t now_ms) {
    if (auto_running(app) && action != LCD_ACTION_STOP) return;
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
    case 'b': bench_output(app, 1000000u); break;
    case 'n': bench_output(app, 50000000u); break;
    case 'h': bench_output(app, 100000000u); break;
    case 'j': bench_output(app, 200000000u); break;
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

static bool x_input_unplugged(uint32_t now_ms) {
    bool open = HAL_GPIO_ReadPin(EC_X_OPEN_PORT, EC_X_OPEN_PIN) == GPIO_PIN_SET;
    bool edge_recent = x_edge_seen && (uint32_t)(now_ms - last_x_edge_ms) < 50u;
    (void)ec_button_step(&open_contact, open, now_ms);
    return open && open_contact.stable && !edge_recent;
}

static bool apply_output(const ec_output *output, uint32_t now_ms) {
    bool direct = output->route == EC_OUTPUT_WIRED && output->shape == EC_DIRECT;
    bool bench = controls.page == LCD_DDS;
    HAL_GPIO_WritePin(EC_Y_MODE_PORT, EC_Y_MODE_PIN,
                      direct && output->enabled ? GPIO_PIN_RESET : GPIO_PIN_SET);
    if (output->route == EC_OUTPUT_WIRED && !direct) {
        dpll_sample sample;
        if (!ad9910_ready()) return false;
        /* Feedback comes from the selected Y path, including during acquisition. */
        dpll_set_mode(output->shape == EC_CIRCLE ? DPLL_CIRCLE : DPLL_INFINITY);
        dpll_set_amplitude(output->amplitude_div);
        dpll_task(now_ms);
        dpll_get_sample(&sample);
        return sample.drive_ok;
    }

    dpll_set_mode(direct ? DPLL_DIRECT : DPLL_OFF);
    dpll_task(now_ms);
    if (bench) return true;
    if (output->route == EC_OUTPUT_INDEPENDENT && output->enabled) {
        uint16_t asf = ad9910_asf_for_div(output->output_millihz, output->amplitude_div);
        uint32_t adjusted = ((uint32_t)asf * output->amplitude_gain_permille + 500u) / 1000u;
        if (adjusted > 16383u) adjusted = 16383u;
        return ad9910_set_output(output->output_millihz, output->phase_mdeg, (uint16_t)adjusted);
    }
    return !ad9910_ready() || ad9910_mute();
}

void board_poll(ec_app *app) {
    ec_inputs input = {0};
    dpll_sample dpll;
    uint32_t now_ms = HAL_GetTick();
    capture_poll(now_ms);
    while (rx_tail != rx_head) {
        uint8_t c = rx_ring[rx_tail];
        rx_tail = (uint8_t)((rx_tail+1u) % sizeof(rx_ring));
        if (!ec_vision_input_feed(&vision, c, HAL_GetTick())) {
            app->caps.calibrated_vision = ec_vision_input_live(&vision, HAL_GetTick());
            app->caps.independent_source = ad9910_ready();
            command(app, c, HAL_GetTick());
        }
    }
    now_ms = HAL_GetTick();
    app->caps.calibrated_vision = ec_vision_input_live(&vision, now_ms);
    app->caps.independent_source = ad9910_ready();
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
    dpll_get_sample(&dpll);
    bool bench = controls.page == LCD_DDS;
    input.wired_frequency_valid = bench ? ec_frequency_fresh(&meter, now_ms) :
        dpll.signal_ok && (uint32_t)(now_ms-dpll.timestamp_ms) <= 6u;
    input.wired_millihz = bench ? meter.millihz : dpll.reference_millihz;
    input.wired_timestamp_ms = bench ? meter.timestamp_ms : dpll.timestamp_ms;
    input.pll_locked = dpll.signal_ok && dpll.feedback_ok && dpll.locked && input.wired_frequency_valid;
    input.input_disconnected = x_input_unplugged(now_ms);
    input.visual = vision.sample;
    input.actuator_ok = actuator_ok;
    ec_app_tick(app, &input, now_ms);
    actuator_ok = apply_output(&app->output, now_ms);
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
            "t=%lu state=%s fault=%u shape=%u amp=%u freq_mHz=%lu valid=%u hold5s=%u "
            "lock=%u fb=%u drive=%u phase_mdeg=%ld disc=%u vis=%u x_over=%lu dma_drop=%lu "
            "lcd_id=%04X dds=%u dds_mHz=%lu fy_mHz=%lu run=%lu\r\n",
            (unsigned long)now_ms, ec_state_name(app->state), (unsigned)app->fault,
            (unsigned)app->output.shape, (unsigned)app->output.amplitude_div,
            (unsigned long)input.wired_millihz, (unsigned)input.wired_frequency_valid,
            (unsigned)app->hold_qualified, (unsigned)input.pll_locked, (unsigned)dpll.feedback_ok,
            (unsigned)dpll.driving, (long)dpll.phase_error_mdeg, (unsigned)input.input_disconnected,
            (unsigned)app->caps.calibrated_vision, (unsigned long)dpll_overcaptures,
            (unsigned long)dropped_blocks,
            (unsigned)lcd_view_panel_id(), (unsigned)ad9910_get_status(),
            (unsigned long)controls.dds_frequency_millihz,
            (unsigned long)(app->output.enabled ? app->output.output_millihz : 0u),
            (unsigned long)(app->automatic ? app->acquisition_start_ms : 0u));
        if (length>0 && (size_t)length<sizeof(tx_buffer)) {
            tx_busy = true;
            if (HAL_UART_Transmit_IT(&uart, (uint8_t *)tx_buffer, (uint16_t)length)!=HAL_OK)
                tx_busy = false;
        }
    }
    lcd_view_poll(app, &input, &controls, now_ms, dropped_blocks);
}

void board_error(void) { __disable_irq(); for (;;) { } }
void USART1_IRQHandler(void) { HAL_UART_IRQHandler(&uart); }
void DMA1_Channel6_IRQHandler(void) { HAL_DMA_IRQHandler(&capture_dma); }

static uint8_t snapshot_feedback(uint16_t *edge, uint16_t *period) {
    /* Stable CNDTR brackets reads of the last two completed halfwords. */
    uint32_t count = DMA1_Channel7->CNDTR;
    uint16_t cursor = (uint16_t)((FEEDBACK_SIZE - count) & (FEEDBACK_SIZE - 1u));
    uint16_t advanced = (uint16_t)((cursor - feedback_cursor) & (FEEDBACK_SIZE - 1u));
    if ((DMA1->ISR & DMA_ISR_TEIF7) || !advanced) return 0;
    uint16_t newest = feedback_captures[(cursor - 1u) & (FEEDBACK_SIZE - 1u)];
    uint16_t previous = feedback_captures[(cursor - 2u) & (FEEDBACK_SIZE - 1u)];
    if (DMA1_Channel7->CNDTR != count) return 0;
    feedback_cursor = cursor;
    if (feedback_history < 2u) feedback_history += advanced;
    if (feedback_history < 2u) return 0;
    *edge = newest;
    *period = (uint16_t)(newest - previous);
    return advanced > 1u ? 2u : 1u;
}

void TIM2_IRQHandler(void) {
    if (!(TIM2->SR & (TIM_SR_CC3IF | TIM_SR_CC3OF))) return;
    uint16_t x = (uint16_t)TIM2->CCR3;
    uint32_t status = TIM2->SR;
    uint32_t now_ms = HAL_GetTick();
    x_edge_seen = true;
    last_x_edge_ms = now_ms;
    if (status & TIM_SR_CC3OF) {
        TIM2->SR = (uint16_t)~TIM_SR_CC3OF;
        ++dpll_overcaptures;
        dpll_reset_capture();
        return;
    }
    uint16_t y = 0, period = 0;
    uint8_t fresh = snapshot_feedback(&y, &period);
    if (status & TIM_SR_CC4OF) {
        TIM2->SR = (uint16_t)~TIM_SR_CC4OF;
        feedback_history = 0;
        fresh = 0;
        period = 0;
    }
    dpll_on_capture(x, y, period, fresh, now_ms);
}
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
    if (handle->Instance == TIM3) { completed_half=1; ++capture_sequence; }
}
void HAL_TIM_ErrorCallback(TIM_HandleTypeDef *handle) {
    if (handle->Instance==TIM3) capture_error=true;
}
