# 2026-F 李萨如图形显示控制装置

正式路线采用 **STM32F103 数字锁相环 + AD9910 + POWER/X/Y 三板**。有线模式用 X/Y 过零反馈锁定同频正交和相干二倍频，直通保留 XBUF 实际通路。旧模拟锁相环与 4046 方案保留为历史资料。

| 从哪里开始 | 入口 |
| --- | --- |
| 题目要求与完成度 | [赛题原文](F题_李萨如图形显示控制装置.pdf) · [需求分析](demand.md) · [项目状态](PROJECT_STATUS.md) |
| 接线、编译与上板 | [排针对照](digital/接口映射.md) · [Keil 工程](digital/MDK-ARM/ec_f103_hal.uvprojx) · [上板流程](digital/上板测试流程.md) |
| 数字锁相算法与固件 | [DPLL 接入](digital/DPLL接入.md) · [固件说明](digital/README.md) |
| 三板与 DDS 模块 | [硬件总览](hardware/README.md) · [三板设计](hardware/three-board/设计与仿真.md) · [BOM](hardware/bom/器件表.md) |
| 断线视觉实验 | [摄像头与串口原型](digital/vision/README.md) |
| 参考模型与历史 | [DPLL 参考](ad9910-dpll/README.md) · [旧模拟 PLL](analog/README.md) · [归档](archive/README.md) |

## 当前进展

- 已合入 PR #1 的数字方案，并修正 X/Y 周期鉴别、失锁重试、U5 电子切换及幅度标定入口。正式捕获用 PA2/PA3，DDS 控制改用 PB12/13/15、PC6/7。烧录前按正式引脚重新接线。
- 主机测试覆盖 991 个输入频点和 12 组 DPLL 闭环工况。Keil 可生成 HEX，三板的七个 LTspice 系统用例可复跑。
- AD9910 已有旧版实板寄存器回读证据。正式三板的正弦输出、闭环锁定与幅度精度还需示波器验收。断线视觉原型可处理相机画面和发串口数据，真实探测激励和带符号跟踪尚待实验。 [详细验收状态](PROJECT_STATUS.md)
