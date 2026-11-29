# 数字控制固件

正式工程使用野火 STM32F103VET6、Keil MDK + STM32 HAL。STM32 用数字锁相环控制 AD9910，POWER/X/Y 三板承担模拟接口。入口为 [Keil 工程](MDK-ARM/ec_f103_hal.uvprojx) · [DPLL 接入](DPLL接入.md) · [排针映射](接口映射.md) · [上板测试](上板测试流程.md)。

## 代码入口

| 模块 | 文件 |
| --- | --- |
| 状态、按键和四档幅度 | [核心状态机](core/ec_control.c) |
| TIM2/3、Y 通路、隔离互锁、UART | [板级调度](firmware/board_port.c) |
| 有线数字锁相 | [DPLL](firmware/dpll.c) |
| DDS 启动、Profile 识别、相位/频率/ASF | [AD9910 驱动及标定表](firmware/ad9910.c) |
| 触控界面 | [LCD](firmware/lcd_view.c) · [XPT2046](firmware/touch.c) |
| 视觉串口与相机工具 | [帧接收](core/ec_vision_input.c) · [视觉原型](vision/README.md) |

## 操作

- `WIRED` 页选择 `LINE`、`CIRCLE`、`INF`。`LINE` 通过 `PA4 / MODE` 选 XBUF，供 8×8 div 初始标定。有线 `CIRCLE` 和 `INF` 选择 DDS 并锁定后显示 `WIRED RUN`。四档幅度在有线 DDS 模式及台架 DDS 页可设。
- `DDS` 页从启动读回检测 Profile。`10 KHZ`、`20 KHZ`、`MUTE` 直接操作 DDS，`CAL TOUCH` 做三点触控校准。测频回环只在此页显示 PA6 的结果。
- 板载 KEY1、KEY2 与 PB6 外接键是自动对角线、圆和 ∞ 的三个独立启动键。`AUTO` 需持续视觉帧，PC4 拔线触点确认，且 PA2 最近无电气参考。运行中控制量来自视觉，手动操作仅可停止。

## 串口命令与状态

`USART1` 使用 115200 8N1。ASCII 单字符命令无需换行。

| 命令 | 操作 |
| --- | --- |
| `d / q / f` | 有线直通、圆、∞ |
| `l / c / i` | 自动直线、圆、∞，台架辅助 |
| `2 / 4 / 6 / 8` | DDS 路径幅度档位 |
| `b / u / v / n / h / j` | 独立 DDS 1 / 10 / 20 / 50 / 100 / 200 kHz |
| `s`、`t`、`?` | 停止、触控校准、立即请求状态 |

主控每约 250 ms 报告一次。`freq_mHz` 与 `valid` 是捕获读数。`lock`、`fb`、`drive`、`phase_mdeg` 分别是 DPLL 锁定、Y 周期有效、DDS 有线激励、相位误差。`x_over` 是 TIM2 X 过捕获计数，`dma_drop` 是 PA6 台架环路的丢块。`disc` 是独立断线互锁，`vis` 是视觉帧在线，`run` 是自动尝试的起始毫秒，`fy_mHz` 是当前生效的目标频率。`dds=1` 表示初始化寄存器/Profile 读回通过。`dds_mHz` 是 DDS 页目标设定。

视觉数据使用 [`@V` 帧](vision/README.md) 与单字符命令复用 USART1。长度、CRC、数值范围和序列号通过检查后才更新时间。固件只用新鲜视觉帧调节独立 DDS，失去有效频率时回到静音探测等待。相位有符号才可积分频率与相位，幅度由可信图形高度做有界补偿。

## 构建

在 Keil 打开 `MDK-ARM/ec_f103_hal.uvprojx`，目标 `F103_Guide_HAL`。工程带 HAL/CMSIS，使用 STM32F1xx_DFP 2.4.1 和 Arm Compiler 6。命令行构建可通过 `KEIL_UV4` 指定本机 `UV4.exe`。

```powershell
python digital/tools/build.py
python digital/tools/build.py --keil
python digital/tools/build.py --firmware
python -m unittest discover -s digital/vision -v
```

主机测试需要 GCC，独立 ARM 构建需要 `arm-none-eabi-gcc`。Keil HEX 位于 `digital/MDK-ARM/Objects/ec_f103_hal.hex`。更新的正式版必须按现有排针图重接后才下载。

## 已验证与待测

- 旧台架用当时的独立 SPI 引脚验证 ILI9341 ID、180° 方向、AD9910 活动 Profile 7，以及 10 kHz、20 kHz、静音的寄存器回读。回读调谐字为 `0xD1B7`、`0x1A36E`。这些数据仍作为模块台架证据。 [旧台架记录](https://github.com/Moyun-Duan/2026-F/blob/8f843cf9769f7999f11f39d8633e1fc2a71ce5da/digital/README.md)
- 新主机回归覆盖状态机、画面模型、视觉 UART、实际 C 版 DPLL 的 991 点测频和 12 组闭环仿真。Keil 与 ARM GCC 编译通过。合成视觉测试验证透视校准、轨迹、斜坡测频与实时串口流程。 [进度与验收证据](../PROJECT_STATUS.md)
- 正式 C DPLL 的计时在实物上还需检查 CPU 余量、SPI 延时、边沿失真与幅相标定。真实自动探测和带符号相位仍需解决，10 s / 5 s 只以现场示波器和摄像头的真实反馈验证。
