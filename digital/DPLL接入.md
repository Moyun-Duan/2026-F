# 数字锁相环接入说明

- 固件入口：`firmware/main.c`
- DPLL：`firmware/dpll.c` / `firmware/dpll.h`
- 板级桥接：`firmware/board_port.c`
- AD9910 快速写入：`firmware/ad9910.c` 的 `ad9910_write_profile_fast()`

## 引脚

| 功能 | STM32 引脚 | 外设 |
|---|---|---|
| X 过零 | PA2 | TIM2_CH3，上升沿捕获中断 |
| Y 过零 | PA3 | TIM2_CH4，直接捕获 |
| AD9910 CS | PB12 | GPIO 输出，低有效 |
| AD9910 SCLK | PB13 | GPIO 位操作时钟 |
| AD9910 SDIO | PB15 | 双向 |
| AD9910 IO_UPDATE | PC6 | GPIO 输出 |
| AD9910 RESET | PC7 | GPIO 输出，高有效 |

AD9910 上电初始化仍会扫描所选 Profile，并对 CFR/Profile 做读回校验。DPLL 的快速更新只写当前扫描到的 Profile，不做每次回读。

## 模式

| 模式 | N | 目标相位 | 执行 |
|---|---:|---:|---|
| `DPLL_DIRECT` | — | — | 只测 X 频率，不驱动 DDS；直通由 U5 硬件选择 |
| `DPLL_CIRCLE` | 1 | 90° | DPLL 控制 AD9910，形成圆/椭圆 |
| `DPLL_INFINITY` | 2 | 0° | DPLL 控制 AD9910，形成“∞” |
| `DPLL_OFF` | — | — | 停止相位环写 DDS |

目标相位是在 Y 输出比较器处观察到的相位。DDS 后级滤波、放大和缓冲的相移由闭环吸收。

## 控制流

1. TIM2_CH3 捕获 X 上升沿。
2. 由相邻 X 边沿算周期和 `f_X`。TIM2 为 16 位，预分频 2 后时基 24MHz；
   1kHz 周期 24000 tick，100kHz 为 240 tick。
3. FTW 前馈：

$$
FTW=\operatorname{round}\left(\frac{N f_X 2^{32}}{f_{\mathrm{sysclk}}}\right)
$$

4. 读取 CH4 最近一次 Y 过零，按 Y 周期折算相位误差。
5. 一阶滤波、0.3° 死区后调整 POW。
6. 捕获中断只更新状态和 pending 标志；`dpll_task()` 在主循环调用
   `ad9910_write_profile_fast()`。
7. `|e|<1°` 持续 200ms 判定锁定；50ms 无 X 捕获判丢信号。

`f_sysclk` 使用 `ad9910_sysclk_hz()` 的实际初始化结果，不硬编码 1GHz。
当前工程默认 `40MHz × 20 = 800MHz`；必须用示波器确认模块时钟与输出频率。

## 直通与 DDS 选择

U5 ADG409 的 `MODE` 仍由 Y 板 J4 跳线控制：

- 要求 1 直通：J4 选 XBUF，固件进入 `DPLL_DIRECT` 并静音 DDS；
- 要求 2–4：J4 选 DDS，固件进入圆/无穷模式；
- 自动模式：必须先固定为 DDS 后再启动。

固件目前不控制 `MODE`。要实现按键自动切换直通/DDS，需要为 `MODE` 分配一个 MCU GPIO，并增加对应板级代码。

## 构建

```bash
"D:/Programming/Keil_v5/UV4/UV4.exe" -b \
  "digital/MDK-ARM/ec_f103_hal.uvprojx" \
  -t F103_Guide_HAL -o digital/build/keil_dpll.log
```

已验证结果：`0 Error(s), 0 Warning(s)`。

主机测试脚本仍由 `tools/build.py` 提供，但本机缺少 host GCC，因此本次只完成 Keil 编译和控制核心源码的保留，未宣称主机测试通过。

## 限制

- 未在实物 X/Y 板上验证锁定和全频段稳定。
- AD9910 的 800MHz 时钟、输出 1–200kHz、四档实际幅度都待示波器测量。
- 快速 Profile 写入使用 GPIO 位操作，更新率上限 10kHz；高占空比下需实测 CPU 余量。
- 要求 5 仍缺少摄像头、图像识别和独立频率捕获。