# DPLL 参考固件

本目录保存两套本地参考工程：

| 工程 | 角色 |
|---|---|
| `refbase/` | 本地 DPLL 参考实现：`App/Src/dpll.c`、AD9910 驱动、UI、CLI、参数 |
| `bringup-dds-demo/` | AD9910 到货后的驱动/触摸 bring-up，不含 DPLL |

正式固件已迁到 [../../digital/](../../digital/)，并在 `digital/firmware/dpll.c`
中适配 TIM2 双捕获和本地引脚。这里保留完整工程用于算法对照、历史回溯和必要时的构建复现。

两套工程的 `Output/`、`Listing/`、编译中间文件均未纳入 Git。

**已知历史缺陷：** `refbase/App/Src/dpll.c` 沿用了“TIM2 是 32 位”的错误前提，
并按 72 MHz 单周期测量。正式固件按 STM32F103 的 16 位 TIM2 使用 24 MHz 时基，用无符号 16 位差分处理回绕。参考工程的旧假设保留于源码，正式操作见[数字锁相接入](../../digital/DPLL接入.md)。