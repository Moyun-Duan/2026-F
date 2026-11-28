# 2026-F 李萨如图形显示控制装置

本工程包含 LTspice 模拟仿真、野火 STM32F103VET6 指南者固件和台架联调资料。

| 从哪里开始 | 文件 |
| --- | --- |
| 查看题目与验收条件 | [赛题原文](F题_李萨如图形显示控制装置.pdf) · [需求与实现分析](demand.md) |
| 运行模拟 PLL 仿真 | [模拟工程说明](analog/README.md) · [LTspice 原理图](analog/pll_analog.asc) · [仿真结果](analog/results/) |
| 编译数字固件 | [数字工程说明](digital/README.md) · [Keil 工程](digital/MDK-ARM/ec_f103_hal.uvprojx) |
| 接线和上板 | [排针对照](digital/接口映射.md) · [上板测试流程](digital/上板测试流程.md) |

## 当前进展

- 模拟部分已建好行为级 PLL 仿真，可检查有线直通、正交同频、相干倍频和幅度档位。实际器件选型和器件级误差分析待做。
- 数字部分使用 Keil MDK + STM32 HAL。屏幕支持触控，指南者可控制 AD9910。台架已验证模块的 Profile 7 和 10 kHz、20 kHz、静音设置的寄存器回读，`OUT+` 的实际频率和幅度待用示波器测量。
- 正式有线模式还需接入模拟 PLL 与输出级。断线自动模式还需摄像头、光学测频和闭环调节。

Keil 工程带有 HAL 与 CMSIS 源码。打开工程后安装匹配的 STM32F1xx Device Pack，再按上板流程选择 ST-LINK、构建和下载。本地构建日志会写入 `digital/build/`。
