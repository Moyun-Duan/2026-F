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
并按 72MHz 单周期测量。STM32F103 的 TIM2 实际是 16 位；正式固件已改为
36MHz 时基，并在 `dpll.c` 中用 16 位无符号差分测周期。复现 refbase 时必须先修正该假设。