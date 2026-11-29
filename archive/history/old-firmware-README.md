# 2026F STM32 固件（基础部分 1–4）

> 历史固件说明。下文的工具链、引脚、模型和测试记录对应旧工程，正式入口见[数字固件](../../digital/README.md)。

- 目标：要求 1–4；要求 5 的摄像头/自动模式未实现。
- 状态：Keil ARMCC V5.06 编译 **0 error / 0 warning**；离散环路模型通过；AD9910 模块未到，实物未验证。
- 设计与接线教程：
  - [固件设计_基础部分](../../ad9910-dpll/docs/固件设计_基础部分.md)
  - [04 STM32 固件：接线与调试](../../ad9910-dpll/docs/04_STM32固件_接线与调试.md)
  - [器件表](../../hardware/bom/器件表.md)

## 目录

```text
firmware/
  2026F_F103.ioc          CubeMX 工程（F103VET6，72 MHz HSE，SPI2/TIM2/USART1/GPIO）
  Inc/ Src/               CubeMX 生成的 HAL 骨架（USER CODE 段可保留）
  MDK-ARM/                Keil MDK 工程（2026F_F103.uvprojx）
  App/
    Inc/ Src/
      app.c               初始化/任务调度/参数应用
      ad9910.c            AD9910 驱动（SPI2 + IO_UPDATE + profile 0）
      dpll.c              TIM2 捕获 + DPLL（FTW 前馈 + POW 相位积分）
      lcd.c               LCD 薄适配层（对外仍是 lcd_* API）
      fonts.c             ASCII 字库
      ui.c                主页/设置页/按键/LED/蜂鸣
      settings.c          Flash 参数（末页，magic+CRC32）
      cli.c               USART1 命令行
    RefLCD/               ref_lcd 的 bsp_ili9341_lcd.c/h（原样，标准库 GPIO/FSMC）
    StdPeriph/            stm32f10x_gpio/fsmc/rcc + 最小 stm32f10x_conf.h
  tools/
    dpll_model.py         离散环路模型（1k/10k/50k/100k）
    patch_project.py      CubeMX 重新生成后恢复 App 组/FSMC 源/头文件路径
```

## 编译与烧录

1. Keil 打开 `MDK-ARM/2026F_F103.uvprojx`，Build → 0 error；Flash → Download（ST-Link V2，SWD）。
2. HEX：`MDK-ARM/2026F_F103/2026F_F103.hex`。
3. 命令行：

```bash
cd "archive/history/old-firmware/MDK-ARM"
"D:/Programming/Keil_v5/UV4/UV4.exe" -b 2026F_F103.uvprojx -j0 -o build.log
```

## CubeMX 重新生成

CubeMX 会覆盖 `MDK-ARM/*.uvprojx`（丢掉 App/RefLCD/StdPeriph 组、stdlib 宏、头文件路径，以及 ref 的 system 文件）。生成后运行：

```bash
cd "archive/history/old-firmware"
python tools/patch_project.py
```

再编译确认 0 error。`App/` 和 `main.c` 的 USER CODE 不会被删除。

## 已核对的关键配置

| 项 | 值 |
|---|---|
| 时钟 | **ref_lcd 的 `system_stm32f10x.c` `SystemInit()`（HSE 8 MHz ×9 = 72 MHz）在 main 之前设置**；HAL 的 system 文件不编译、`SystemClock_Config()` 不调用；LCD 在 `HAL_Init()` 之前初始化 |
| SPI2 | 主机、8 位、MSB、CPOL=0/CPHA=0、NSS 软件、18 MHz |
| TIM2 | 32 位、72 MHz、CH3/CH4 上升沿捕获、IC 滤波 0 |
| USART1 | 115200 8N1（板载 CH340，可选） |
| GPIO | PB12 CS、PC6 IOUP、PC7 RST；PA0/PC13 按键；PB0/1/5 LED；PA8 蜂鸣 |
| LCD | **ref_lcd 驱动原样**：标准库 GPIO/FSMC，BCR/BTR=0x1059/0x10000401；HAL 的 FSMC/SRAM 不参与 |
| DPLL | FTW 前馈 + POW 积分，Kp=0.35，死区 0.3°，更新 ≤10 kHz |

## 验证状态

| 项 | 结果 |
|---|---|
| 编译 | 0 error / 0 warning（Code≈31.8 KB；含 ref LCD + 标准库 GPIO/FSMC/RCC） |
| `tools/dpll_model.py` | 1k/10k/50k/100k、N=1/2：相位 0.30–0.50°，4 div 圆偏差 0.010–0.018 div |
| CubeMX 生成的 init | 逐项核对（时钟/SPI/TIM/USART/GPIO/NVIC） |
| 实物 | **未验证**：按教程 §5 逐项 bring-up |

## 上板前必须确认

1. **P2-7/8/9（PF2/PF1/PF0）接 GND**，否则 profile 0 写得没反应。
2. P2-2/6/12/14/15 接 GND；P2-23..26 接地；模块 5 V/1 A 单独供电、共地。
3. **U5 MODE**：要求 2–4 接 3V3（S2=DDSG），要求 1 接 GND（S1=BUF）；否则 J3 上是 X 直通。
4. 模块时钟二选一：默认 1 GSPS（CFR3=0x050FC132）；若实测 f_out 只有一半，CLI `fsys 500000000`（CFR3=0x010F4132）。
5. 比较器必须从示波器看到的同一节点取信号（X 取 BUF，Y 取 U3 输出）。
6. LCD 由 ref_lcd 驱动按 ID 自动选择 ILI9341/ST7789V，不再强制。白屏时看串口 `status` 的 `lcd stage/id/bcr/btr`；正常 `stage=6, id=0x9341, bcr=0x1059, btr=0x10000401`。
