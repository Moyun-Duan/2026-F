# AD9910 DPLL 参考与证据库

本目录不是正式固件入口。正式固件在 [../digital/](../digital/)，数字锁相环接入见
[../digital/DPLL接入.md](../digital/DPLL接入.md)。

本目录保存本地 AD9910 软件 DPLL 的完整参考实现、仿真、模型和关键结果，用于对照和后续移植。

## 目录

| 目录 | 内容 |
|---|---|
| `firmware/refbase/` | 本地 DPLL 参考固件（标准外设库 + ref_LCD 底座），正式控制的算法来源 |
| `firmware/bringup-dds-demo/` | AD9910 到货后的驱动/触摸 bring-up 工程 |
| `sim/ltspice/` | req1_real_chain、req2_dds 等 LTspice 源 |
| `sim/python/` | 绘图、测量、板符号和封装生成脚本 |
| `tools/dpll_model.py` | 与本地 `dpll.c` 对应的离散模型 |
| `docs/` | 固件设计、仿真教程、AD9910 bring-up 文档 |
| `results/` | 文档实际引用的关键图与指标 JSON |

## DPLL 模型

默认模型按 24 MHz TIM2、800 MHz DDS 和 35 µs 写入延迟运行：

```bash
python ad9910-dpll/tools/dpll_model.py
```

也可显式指定参数：

```bash
DPLL_TIMER_HZ=24000000 DPLL_FSYS_HZ=800000000 DPLL_LATENCY_S=35e-6 \
  python ad9910-dpll/tools/dpll_model.py
```

模型覆盖 1k/10k/50k/100k 和 N=1/2；正式参数下最大相位误差 1.500°，
4div 圆径向偏差不超过 0.053div。注意 STM32F103 的 TIM2 是 16 位计数器，
不能照搬原本地参考固件的“32 位 TIM2”假设。

上面是合入时的离散模型结果。现行固件的事务时序、捕获检查和 C 回归见[数字锁相接入](../digital/DPLL接入.md)，实际锁定由三板实测确认。

## 正式固件与参考固件的关系

- 正式固件在 `digital/`，含 HAL、LCD、触控、AD9910 初始化和数字锁相；
- 本目录 `firmware/refbase/` 提供 DPLL 算法和本地硬件接线的历史实现；
- 两边引脚和 AD9910 时钟配置可能不同，以 `PROJECT_STATUS.md` 和 `digital/DPLL接入.md` 为准；
- 修改正式固件时，不直接覆盖本目录的参考实现。