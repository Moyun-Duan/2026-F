# 硬件资料

本目录保存与数字锁相环硬件直接相关的可复现资料。

| 目录 | 内容 |
|---|---|
| [three-board/](three-board/) | POWER / X / Y 三板 LTspice 工程、NET MAP、BOM、关键结果 |
| [stm32-board/](stm32-board/) | 指南者板 LTspice 符号、pinmap、PCB 对照图 |
| [ad9910-module/](ad9910-module/) | 已到货 NWDZ 2×8 及早期普通版 2×13 资料 |
| [bom/](bom/) | 器件表 |

## 三板连接摘要

```text
POWER: 12V in -> +12V / +5V 2A / -12V
X:     外部源 -> X/J3 示波器；同时经缓冲，XBUF -> Y 板/比较器
Y:     XBUF 或 AD9910 -> U5 -> 缓冲 -> Y/J6
       Y 输出 -> U6 比较器 -> A3
```

关键节点：

- `X`：U1 输入节点，直接送 J3 示波器 X；
- `XBUF`：U1 输出，送 Y 板直通和 U4 比较器；
- `A2`：X 比较器输出，0/3.3V 方波；
- `Y`：U3 输出，送 J6 示波器 Y；
- `A3`：Y 比较器输出，0/3.3V 方波。

正式固件的 X 捕获为 PA2/TIM2_CH3，Y 反馈为 PA3/TIM2_CH4 和 DMA1 Channel 7，两个通道共用 24 MHz 时基。PA4/JP4-1 控制 Y 板 J4-2 的 MODE。PC4/JP4-8 接实际 X 输入座的独立断开触点。接线前先核对 U5 的 5 V 跳线拆除、比较器分压后的电平和 NWDZ 的排针方向。 [正式接线](../digital/接口映射.md) · [数字锁相接入](../digital/DPLL接入.md)

## 证据边界

三板仿真记录板级拓扑和器件条件下的计算结果。电源 U1/U2 为平均或功能模型，AD9910 用行为级 NCO。实物需逐板测供电、比较器电平与相位，再按[上板测试流程](../digital/上板测试流程.md)验收。
