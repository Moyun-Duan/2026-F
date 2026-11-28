# 2026-F 项目状态

- 更新日期：2026-11-28
- 集成分支：`integration/local-2026f`
- 远端基线：`main` / `8f843cf`

本文件是合并后的当前口径。原有远端 README 和模拟方案说明保留历史内容，不覆盖。

## 当前正式路线

**有线方案统一采用 AD9910 数字锁相环。**

```text
外部信号源
  ├─ 示波器 X
  └─ X 板缓冲/过零比较 → PA2 / TIM2_CH3
AD9910 → 输出链 → Y → U6 过零比较 → PA3 / TIM2_CH4
STM32：TIM2 双捕获 + 软件鉴相 + FTW 前馈 + POW 积分
```

- 正式固件：[digital/](digital/)
- DPLL 引脚与控制说明：[digital/DPLL接入.md](digital/DPLL接入.md)
- 三板硬件与指标：[hardware/three-board/](hardware/three-board/)
- AD9910 模块封装、接线和资料：[hardware/ad9910-module/](hardware/ad9910-module/)

## 各目录的角色

| 目录 | 角色 |
|---|---|
| `digital/` | 当前正式固件；HAL、LCD、触控、按键、状态机、AD9910 与 DPLL |
| `hardware/` | POWER/X/Y 三板、板级符号、接线、BOM、关键仿真图 |
| `ad9910-dpll/` | DPLL 参考固件、LTspice 仿真、模型、关键结果与历史文档 |
| `analog/` | 原模拟 PLL 原型；保留作对照和 fallback，不参与正式固件 |
| `archive/` | 4046 fallback、旧固件、早期方案；只保留源码级资料 |

## 已完成的验证

- `digital/` 在 Keil MDK 5.43 / Arm Compiler 6.24 下编译：
  - `0 Error(s), 0 Warning(s)`
  - 含新增 `firmware/dpll.c`
- 远端原有控制核心测试源码未修改。
- 正式 DPLL 使用 TIM2 的 16 位计数器，预分频 2，实际时基 24MHz；
  1kHz 整周期为 24000 tick，100kHz 为 240 tick。
- DPLL 离散模型覆盖 1k/10k/50k/100k 和 N=1/2：
  - 正式时基 24MHz、800MHz DDS、35us 写入延迟下最大相位误差 1.500°；
  - 对应 4div 圆径向偏差不超过 0.053div；
  - 这仍是模型边界，不替代实物锁定测试。
- 这些是模型和编译证据，不是实物闭环验收。

## 尚未完成

- AD9910 实际系统时钟（40MHz×20=800MHz）与输出频率/幅度需示波器实测。
- 数字 DPLL 需在实物 X/Y 板上验证捕获、锁定和 1–100kHz 全频段稳定。
- U5 `MODE` 仍由 Y 板跳线选择直通/DDS；要自动切换需增加 MCU 控制线。
- 要求 5 的摄像头、图像识别、光学频率捕获和自动保持未实现。
- 自动模式在视觉能力缺失时按原状态机返回 `EC_UNSUPPORTED`。

## 提交与回滚

- 原本地工作区 `2026F` 未删除，仍可作为回滚参考。
- 所有集成在 `integration/local-2026f`；`main` 未改变。
- 未经确认不推送远端。