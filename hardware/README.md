# 硬件资料

本目录保存与数字锁相环硬件直接相关的可复现资料。

| 目录 | 内容 |
|---|---|
| [three-board/](three-board/) | POWER / X / Y 三板 LTspice 工程、NET MAP、BOM、关键结果 |
| [stm32-board/](stm32-board/) | 指南者板 LTspice 符号、pinmap、PCB 对照图 |
| [ad9910-module/](ad9910-module/) | AD9910 普通版符号、接线、封装图和数据手册 |
| [bom/](bom/) | 器件表 |

## 三板连接摘要

```text
POWER: 12V in -> +12V / +5V 2A / -12V
X:     外部源 -> 缓冲 -> X/J3 示波器；XBUF -> Y 板/比较器
Y:     XBUF 或 AD9910 -> U5 -> 缓冲 -> Y/J6
       Y 输出 -> U6 比较器 -> A3
```

关键节点：

- `X`：U1 输入节点，直接送 J3 示波器 X；
- `XBUF`：U1 输出，送 Y 板直通和 U4 比较器；
- `A2`：X 比较器输出，0/3.3V 方波；
- `Y`：U3 输出，送 J6 示波器 Y；
- `A3`：Y 比较器输出，0/3.3V 方波。

这些节点已接入正式固件的 TIM2_CH3/CH4。引脚细节见
[../digital/DPLL接入.md](../digital/DPLL接入.md)。

## 证据边界

三板仿真验证的是板级拓扑和器件参数，不是实物焊接验收。电源 U1/U2 为平均或功能模型；
AD9910 内部为行为级 NCO；摄像头和自动视觉不在本目录。