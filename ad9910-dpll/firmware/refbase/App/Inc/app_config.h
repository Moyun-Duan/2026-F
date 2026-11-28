#ifndef APP_CONFIG_H
#define APP_CONFIG_H

#include "stm32f10x.h"
#include <stdint.h>
#include <stdbool.h>
#include <math.h>

#define AD_CS_PIN       GPIO_Pin_12
#define AD_CS_PORT      GPIOB
#define AD_IOUP_PIN     GPIO_Pin_6
#define AD_IOUP_PORT    GPIOC
#define AD_RST_PIN      GPIO_Pin_7
#define AD_RST_PORT     GPIOC

#define LED_R_PIN       GPIO_Pin_5
#define LED_G_PIN       GPIO_Pin_0
#define LED_B_PIN       GPIO_Pin_1
#define LED_PORT        GPIOB

#define BEEP_PIN        GPIO_Pin_8
#define BEEP_PORT       GPIOA

#define KEY1_PIN        GPIO_Pin_0
#define KEY1_PORT       GPIOA
#define KEY2_PIN        GPIO_Pin_13
#define KEY2_PORT       GPIOC

#define REF_TIMER_HZ        72000000.0f
#define REF_TICK_MIN        20u
#define REF_TICK_MAX        3600000u
#define AD_FSYS_1G          1000000000.0f
#define AD_FSYS_500M        500000000.0f

#define DPLL_KP             0.35f
#define DPLL_DEADBAND_DEG   0.30f
#define DPLL_LOCK_DEG       1.00f
#define DPLL_LOCK_MS        200u
#define DPLL_UPDATE_HZ      10000.0f

#define UI_PERIOD_MS        200u
#define KEY_DEBOUNCE_MS     20u
#define KEY_LONG_MS         1200u

#define SETTINGS_FLASH_ADDR 0x0807F800u
#define SETTINGS_MAGIC      0x46303236u

#define LCD_BOOT_TEST       1
#ifndef APP_FW_VERSION
#define APP_FW_VERSION "1.1.0"
#endif

uint32_t app_ms(void);
void app_delay_ms(uint32_t ms);

#endif
