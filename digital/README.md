# 数字控制固件

当前开发环境为 **Keil MDK + STM32 HAL**。暂按野火 F103 指南者的 STM32F103VET6、8MHz 外部晶振、512KB Flash 和 64KB SRAM 建立工程；实际板卡版本与外部接线尚待核对。模拟部分保留现状，待器件确认后再进行器件级仿真及误差分析。

本版交付可编译的 HAL 固件工程，以及可在 PC 上测试的控制核心。MCU 负责按键、模式与幅度指令、测频、状态监视和提示。高速同步和正弦信号处理仍由模拟链路承担。

使用现有器件时，按[上板测试流程](上板测试流程.md)验证触控、AD9910 10/20 kHz 输出、四档相对幅度和可选 PA6 测频回环。
引脚、电平、板载外设占用及整机待定接口查阅[接口映射](接口映射.md)。

## 已实现与待接入

| 功能 | 当前实现 | 验证范围 |
| --- | --- | --- |
| 三按键 | 独立消抖，25ms、按下一次触发一次 | PC 测试；GPIO 接线待实机核对 |
| 模式与幅度 | 直通、圆、∞，2/4/6/8div 指令；自动运行时锁定人工调节 | PC 测试 |
| 有线测频 | TIM3 输入捕获、DMA 双半缓冲、64 周期倒数法 | HAL 编译；理想计数数据遍历 991 个频点 |
| PLL 监视 | 失锁时等待，稳定参考存在时才允许正常输出 | 控制逻辑已测，锁定信号接口待接 |
| 串口 | 115200、8N1，非阻塞收发和状态报告 | 已在板上读到待发送的报告，CH340 收发待验证 |
| LCD 与触摸 | ILI9341 竖屏，XPT2046 触摸与三点校准，支持 WIRED、AUTO、DDS 页 | 烧录后读到 ILI9341 ID 和刷新时间戳，触摸需实机点按 |
| AD9910 | STM32 读写频率、相位、幅度和静音，触屏 10/20 kHz | Keil 编译及烧录通过，已读回 10/20 kHz 与静音设置，OUT+ 待示波器测量 |
| 声光 | 状态 LED，进入自动保持时提示一次；持续检测 5s 保持 | 控制逻辑已测，实际声光待上板 |
| 视觉自动控制 | 频率捕获、图形验证、保持、失锁重捕获、超时状态机；视觉结果接口 | 使用模拟输入测试；摄像头、识图与光学测频尚未实现 |
| 模拟执行器 | JP2 控制线支持直通、正交、倍频、选择 DDS、Y 静音和幅度档位 | GPIO 代码已编译检查，默认关闭，等待外部模拟板 |

DDS 页可独立联调，启动时静音。正式有线模式需要按 JP2 定义接模拟板并启用控制端口，断线自动模式还需要摄像头和视觉处理。默认工程请求正式模式时显示 `HW NOT READY`。

## 文件入口

| 文件 | 用途 |
| --- | --- |
| `MDK-ARM/ec_f103_hal.uvprojx` | Keil 工程，Arm Compiler 6，STM32F103VE |
| `firmware/main.c` | 初始化和主循环 |
| `firmware/board_config.h` | 暂定引脚与硬件能力 |
| `firmware/board_port.c` | HAL 时钟、GPIO、TIM/DMA、UART、调度 |
| `core/ec_control.h`、`core/ec_control.c` | 与 HAL 无关的控制核心和测频算法 |
| `core/lcd_dashboard.c` → `firmware/lcd_view.c` → `firmware/lcd_panel.c` | 状态文字 → 逐行画面 → ILI9341 总线 |
| `tests/test_control.c` | 可运行的 PC 测试 |
| `vendor/manifest.json` | 官方 HAL/CMSIS 文件来源版本与 SHA-256 |
| `tools/setup_project.py` | 从已安装 CubeF1 包准备依赖并重新生成 Keil 工程 |
| `tools/build.py` | PC 测试、可选 GCC 交叉编译和 Keil 构建 |

`vendor/` 已包含所需官方依赖，可直接打开 Keil 工程。依赖取自本机 STM32Cube_FW_F1_V1.8.6，保留原始头部和许可证；工程内路径均为相对路径。Keil 需要 STM32F1xx_DFP，当前使用 2.4.1；若本机编译器版本不同，可在 Target Options 中选择已安装的 Arm Compiler 6。

## 控制状态

```text
OFF -> WIRED_WAIT -> WIRED_RUN
          ^             |
          +--- 无参考或失锁

OFF -> AUTO_ACQUIRE -> AUTO_VERIFY -> AUTO_HOLD
          ^               |             |
          +--- 图形不合格 -+             |
          +------ 图像超时或失锁 ---------+

硬件缺失、输出驱动失败、未断开输入或捕获超时 -> FAULT
```

自动模式只消费 `ec_visual_sample`，不会使用有线输入测频结果。启动前要求独立可调输出和视觉标定能力存在，运行时要求确认输入已断开。

软件原型采用至少 5 个不同帧、连续 300ms 合格作为进入保持的条件；合格条件包含幅度误差不超过 0.2div、漂移小于 1div，以及暂定的拟合与相位阈值。进入保持时产生一次提示事件；连续保持 5s 后设置 `hold_qualified`。图像超过 150ms 未更新或失锁会退出保持，回到探测状态，原有保持计时清零。

除题目明确的幅度、漂移和时间要求外，300ms、5 帧、2° 相位等均为本版工程参数，仍需实际图像与执行器延迟验证。相位误差必须由已标定视觉端定义为“Y 相位减目标相位”；当前每帧修正一半误差、最多 3°，仅用于验证闭环软件接口，不能视为已完成控制器整定。

自动捕获的内部超时为 10s，从软件启动或保持失锁后开始。题目从信号源改变频率起计时，实测时还必须计入发现变化、摄像头采集和图像处理的延迟，软件计时不能替代正式计时。

## 暂定引脚

| 功能 | 当前配置 | 接线说明 |
| --- | --- | --- |
| 调试串口 | PA9 / PA10，USART1 | 115200、8N1；使用板载 CH340 时核对跳帽 |
| 数字测频输入 | PA6，TIM3_CH1 | 只接经调理的 0～3.3V 数字边沿；不能直接接正弦或默认 5V PLL 输出 |
| 自动对角线键 | PA0，高电平按下 | 按常见指南者 KEY1 预留 |
| 自动圆形键 | PC13，高电平按下 | 按常见指南者 KEY2 预留 |
| 自动∞键 | PB6 / JP5-1，低电平按下 | 外接独立常开键到 GND。I²C1 保持禁用 |
| RGB LED | PB5 / PB0 / PB1，低有效 | 按常见指南者配置，需核对板卡版本 |
| 蜂鸣器 | PA8，高有效 | 官方指南者底板资料所列引脚 |
| 模拟模式、幅度、Y 使能、锁定和断开检测 | JP2 | 可选端口，按[接口映射](接口映射.md)接到模拟板后才启用 |
| 摄像头 / 外部视觉链路 | 尚未分配 | 未假定已有可用视频驱动 |

DDS 用 PA4/PA5/PA7 做 GPIO 串行通信，PA2/PA3 做更新和复位。固件使板载 W25Q 的 PC0 片选保持高，PA6 继续用于测频。SWD 为 PA13/PA14。

## 测频算法和 DMA

系统时钟为 72MHz，APB1 为 36MHz，TIM3 的时钟因 APB 分频为 72MHz。PSC=1 后计数频率为 36MHz。采用 16 位捕获值的无符号差分，在 1～100kHz 输入下单周期为 36000～360 tick，小于 65536，因此跨计数器回绕仍可恢复周期。

\[
f=\frac{f_{timer}N}{\sum_{i=1}^{N}\Delta C_i},\quad N=64
\]

结果以 mHz 整数保存，不使用浮点中断运算。128 个半字构成 DMA 环形缓冲，半满和全满回调只记录就绪序号；主循环复制已完成半区并计算。检测到丢块、正在覆盖、捕获溢出或长时间无数据时清除测频窗口，避免沿用失效结果。UART 同样采用中断式非阻塞传输，避免打印阻塞主循环造成 DMA 丢块。

该差分方法以“相邻输入周期小于一次计数器回绕”为前提；不能据此宣称能无歧义识别范围外低频信号或任意漏边沿。实际误差还包含晶振误差、输入抖动、比较器与数字滤波影响，当前未完成上板误差分析。

## 串口调试

命令为单个小写 ASCII 字符，无须换行：

| 命令 | 含义 |
| --- | --- |
| `d` / `q` / `f` | 有线直通 / 圆 / ∞ |
| `l` / `c` / `i` | 自动对角线 / 圆 / ∞ |
| `2` / `4` / `6` / `8` | 设置 Y 或 DDS 测试幅度档位 |
| `u` / `v` | 进入 DDS 测试并设 10 / 20 kHz |
| `t` | 三点触屏校准 |
| `s` | 停止 |
| `?` | 立即请求状态报告 |

报告示例：

```text
t=1000 state=OFF fault=0 shape=0 amp=8 freq_mHz=10000000 valid=1 dma_drop=0 hold5s=0 lcd_id=9341
```

`freq_mHz` 是有线测频值，仅用于有线模式和调试；自动状态机不会读取它。`fault=1` 表示 `EC_UNSUPPORTED`。默认能力未接通时，启动命令出现该故障属于明确报告缺失接口。

## 构建和已验证范围

在项目根目录运行：

```powershell
python digital/tools/build.py
python digital/tools/build.py --keil
python digital/tools/build.py --firmware
```

第一条构建并执行 PC 测试；第二条同时调用 Keil；第三条另外用 ARM GCC 构建 ELF/HEX/BIN，用于独立交叉编译检查，不要求更换用户的 Keil 开发环境。输出保存在 `digital/build/`，Keil 产物在 `digital/MDK-ARM/Objects/`。

PC 测试涵盖按键抖动和长按、计时回绕、16 位捕获回绕、991 个频点、无效参考、PLL 失锁、硬件缺失、自动模式忽略有线测频、错误图形、重放帧、多帧验证、5s 保持与图像失效重捕获。输入均为明确构造的计数和视觉结果，尚未包含真实 GPIO、摄像头图像或模拟输出。

当前固件已在开发板上启动，LCD 接入记录见下文。模拟执行器、摄像头驱动、图像分割/拟合、光学未知频率捕获均待实现。

2026-10-24 验证记录：PC 测试 10 组全部通过，测频计数模型遍历 991 个频点；Keil MDK 5.43 / Arm Compiler 6.24 构建为 0 错误、0 警告。Keil 报告 `Code=12332, RO-data=532, RW-data=12, ZI-data=1916`；具体资源占用将随后续驱动与算法变化。构建日志分别为 `build/host_test_results.txt` 和 `build/keil_build.log`。

### 2026-11-26 复核与 AD9910 台架准备

- 使用 Keil `Rebuild` 完整编译、链接并生成 `MDK-ARM/Objects/ec_f103_hal.hex`，结果为 0 错误、0 警告。传输记录校验和、Flash 地址范围和启动向量均通过检查。PC 再次通过 10 组软件测试。记录见 `build/keil_rebuild.log` 与 `build/host_test_results.txt`。
- ST-LINK 以 SWD 热插拔模式读到设备 ID `0x414`，识别为 STM32F101/F103 高密度系列，Flash 为 512 KB，目标电压约 3.19 V。启动区前 32 字节与本次 HEX 不同。本次只进行连接和读取，未写入目标 Flash，也尚未验证固件在板运行。
- 用户已拿到 AD9910 信号发生器。接入测频台架前，应先在实际负载下用示波器检查 1 kHz、10 kHz、100 kHz 的幅度、偏置和波形。若信号发生器提供可独立设置的输出，可先通过自身面板或上位机设频。PA6 接收经比较器等电路整形后的 0～3.3 V 数字边沿。
- 台架测频可先用 10 kHz、37.6 kHz、99.9 kHz，观察 `freq_mHz`、`valid` 与 `dma_drop`。例如 10 kHz 应读到约 `10000000`，稳态 `valid=1`，移除输入后 `valid` 应回到 `0`。软件模型的量化误差没有计入 MCU 晶振和实物源的频差。精确测试 1 kHz 和 100 kHz 时，实际频差可能让结果越过固件的严格范围边界，应同时记录原始 `freq_mHz` 和参考频率。
- 评估 AD9910 作为断线模式的独立 Y 源时，需要确认具体模块的控制接口、系统时钟、1～200 kHz 输出，以及在实际负载下可达到的峰峰幅值。芯片的单频配置支持频率、相位和幅度设置。1 GHz 系统时钟下频率字的步进约 0.233 Hz，固定输出遇到独立信号源的频差会随时间积累相对相位，稳定图形仍需要视觉反馈。参考 [ADI AD9910 数据手册](https://www.analog.com/media/en/technical-documentation/data-sheets/AD9910.pdf)。

### 2026-11-26 Keil 烧录排查

- `Internal DLL Error` 发生在下载环节。报错时 Keil 状态栏和工程配置都指向 ULINK2/ME，实际连接的是 ST-LINK。已把工程的下载器和本机工程的调试器改为 ST-LINK，使用 SWD，内部 Flash 算法为 `STM32F10x_512.FLM`，基址 `0x08000000`，大小 512 KiB。生成脚本也显式指定 ST-LINK 下载器。
- 下载前已读取并保留原有 512 KiB 内部 Flash 镜像，见 `build/pre_flash_7ceqolbm/stm32f103_flash.bin`。Keil 实际下载的结果为 `Erase Done.Programming Done.Verify OK.`，见 `build/keil_stlink_download.log`。另通过 SWD 读回了 HEX 覆盖的全部 12,880 字节，和本地固件逐字节一致。
- 板上复位后仍选择了系统 ROM 启动。SWD 读到 PC `0x1FFFF3B6`，启动地址 `0x00000000` 的向量与系统 ROM 相同。将 `BOOT0` 设为 `0` 并复位，才能从内部 Flash 正常启动。参考 [STM32F1 参考手册 RM0008 第 3.4 节](https://www.st.com/resource/en/reference_manual/rm0008-.pdf)。
- 如果已经打开的 Keil 窗口仍显示 ULINK2/ME，可在 `Options for Target → Debug` 选择 `ST-Link Debugger`，在 `Settings` 选择 `SW`，然后保存。`Utilities` 使用 `Use Debug Driver`，其 Flash Download 设置应使用上面的 512 KiB 算法。

### 2026-11-26 LCD 接入

按 `LCD_Reference/` 接入 ILI9341。界面使用 240×320 竖屏、RGB565、NE1/A16、PE1 复位和 PD12 低有效背光。初始化后由触摸驱动接管 PD13/PE0/PE2/PE3/PE4。旧版第三键原接 PE2，本版移到 PB6。主循环每次最多写 240 个像素的单行，每 250 ms 更新待显示状态，并跳过内容未变化的区域。

实屏反馈为整页左右镜像，驱动将 `MADCTL` 从 `0x48` 改为 `0x08`，清除列地址方向位 `MX`。修正版本已重新烧录、读回并确认刷新继续运行，记录见 `build/lcd_orientation_verify.txt`。画面方向由现场目视确认。

按实际安装方向，当前版本在 `0x08` 的基础上同时翻转行、列方向，`MADCTL=0xC8`，画面旋转 180°。已烧录、读回并确认刷新继续运行，记录见 `build/lcd_rotation_verify.txt`。

Keil 构建为 0 错误和 0 警告，原 10 组控制测试和新增 LCD 状态映射测试通过。当前版烧入指南者后，SWD 读回的 20,448 字节与 HEX 一致。复位后读得 LCD ID `0x9341`，系统计时、LCD 刷新和待发送串口报告的时间戳均在推进。见 `build/keil_build.log`、`build/keil_lcd_download.log`、`build/lcd_swd_runtime.txt`。实屏外观、CH340 收发、按键以及带信号时 DMA 与 LCD 的并发仍需台架验证。旧版应用的受影响 Flash 页已保存在 `build/pre_lcd_program.bin`。

## 首轮上板顺序

1. 核对板卡型号、8MHz 晶振、暂定引脚和第三个外接按键。
2. 先检查串口状态报告、心跳 LED、三按键消抖；默认硬件能力保持不可用。
3. 给 PA6 输入经电平调理的数字方波，检查 1kHz、中间频点、100kHz、断线与恢复，以及 `dma_drop`。
4. 模拟选型确定后，实现 `board_analog_apply` 和 `board_pll_locked`，接入模式、幅度、换档及输出使能。
5. 确定摄像头和独立可调输出后，实现视觉端与断线确认，标定坐标、相位符号和执行器延迟，再整定自动控制。

## 官方资料

- [野火 F103 指南者资料](https://doc.embedfire.com/mcu/stm32/f103zhinanzhe/std/zh/latest/about_us.html)：STM32F103VET6 与 72MHz 主控信息。
- [指南者底板使用说明](https://doc.embedfire.com/stm32_products/must_read/zh/latest/doc/introduction_of_stm32/STM32/ebf_stm32f103_zhinanzhe/stm32f103_zhinanzhe.html)：串口跳帽、摄像头接口与蜂鸣器引脚。
- [STM32F103VE 官方资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f103ve.html)。
- [STM32CubeF1](https://www.st.com/en/embedded-software/stm32cubef1.html)：HAL 与 CMSIS 官方依赖。

## DDS 与触屏版验证

Keil 0 错误、0 警告，PC 控制测试与 LCD 状态测试通过。已通过 ST-LINK 烧录并校验，备份旧应用到 `build/pre_dds_touch_program.bin`。新固件实际读到 ILI9341 ID 为 `0x9341`，板载 Flash 片选 PC0 为高，首次 DDS 验证返回 `AD9910_READBACK_FAILED`（串口 `dds=3`）。板间接线后按上板流程实测触控、10/20 kHz、静音和 Vpp。日志见 `build/keil_build.log`、`build/keil_dds_touch_download.log` 和 `build/dds_touch_swd_runtime.txt`。

### DDS 已供电时的 UNVERIFIED 排查

接线供电后通过 SWD 重启，观察到 `CFR1/2/3` 均正确读回，但 Profile 0 读回全零。AD9910 要求 Profile 引脚与读回地址一致。驱动改为启动时写入 8 组静音标记，扫描并验证当前所选 Profile，板上实测为 Profile 7（地址 `0x15`），DDS 状态恢复为 `dds=1`。

通过 SWD 向固件命令队列发出 `u / v / s`，实板对 10 kHz、20 kHz 和静音的寄存器回读均通过。按配置时钟计算的调谐字依次为 `0xD1B7`、`0x1A36E`，静音时幅度字为 0。示波器仍需确认 OUT+ 的实际周期和幅度，实板最后停留在 DDS 页静音。记录见 `build/dds_profile_swd.txt` 和 `build/dds_profile_tone_swd.txt`。
