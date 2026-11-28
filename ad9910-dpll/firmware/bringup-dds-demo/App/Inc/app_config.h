#ifndef APP_CONFIG_H
#define APP_CONFIG_H

#include "stm32f10x.h"
#include <stdint.h>
#include <stdbool.h>

/*
 * 接线 = 到货板 AD9910 EVAL BD NWDZ DDS V1.1 的 J2 控制座，按板上丝印命名
 * （2026-11-21 实物照片核对；J2 是双排针，孔位顺序要在板上确认，见教程 05）：
 *   PB12 -> CSB      PB13 -> SCLK     PB15 -> SDIO   (SPI2, 18 MHz)
 *   PC6  -> UPD      PC7  -> RST
 * PR2 / PR1 / PR0 / OSK / DRC / DRH 与模块 GND -> 共地；J2 上的 3V3 针不要接。
 * 模块 5 V 走板上 DC5V 座（按 1 A 准备），不从开发板 3V3 取电。
 */
#define AD_CS_PIN           GPIO_Pin_12
#define AD_CS_PORT          GPIOB
#define AD_IOUP_PIN         GPIO_Pin_6
#define AD_IOUP_PORT        GPIOC
#define AD_RST_PIN          GPIO_Pin_7
#define AD_RST_PORT         GPIOC

/* 控制寄存器：位域按 AD9910_CN.pdf 表18/19/20 拆分 */
#define DDS_CFR1_SINE_3WIRE 0x00010002u  /* [16]=1 正弦输出, [1]=1 3 线 SPI(SDIO 单向) */
#define DDS_CFR2_ASF_PROFILE 0x01000000u /* [24]=1 振幅由 profile 里的 ASF 决定 */

/* CFR3: [26:24]=VCO [21:19]=ICP [15]=输入分频器旁路 [14]=分频器工作 [8]=PLL使能 [7:1]=N */
#define DDS_CFR3_1G         0x050FC132u  /* VCO5(920-1030M) + 旁路分频 + 40M x 25 = 1000M */
#define DDS_CFR3_500M       0x010F4132u  /* VCO1(455-530M)  + /2 分频   + 40M/2 x 25 = 500M */
#define DDS_FSYS_1G         1000000000.0f
#define DDS_FSYS_500M       500000000.0f

#define DDS_F_REF           40000000.0f  /* 板载 40M 晶振 */
#define DDS_PLL_N           25u

#define ASF_FULL            0x3FFFu      /* profile [61:48] 14 位 */
#define POW_LSB_DEG         (360.0f / 65536.0f)

#define F_IN_MIN_HZ         1000u        /* 题目：1k~100k，步进 100 Hz */
#define F_IN_MAX_HZ         100000u

#define LCD_BOOT_TEST       1           /* 开机红->绿->蓝三色，先确认面板/FSMC 通了 */
#define TOUCH_POLL_MS       10u         /* XPT2046_TouchDetect 的去抖计数按 10 ms 调用设计 */
#define APP_FW_VERSION      "dds-demo-1.0"

uint32_t app_ms(void);
void app_delay_ms(uint32_t ms);

#endif
