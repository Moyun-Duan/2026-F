# 2026-F 数字锁相环与本地成果合并设计

> PR #1 合入时的设计快照。下文实施步骤和当时的参数用于追溯。当前固件基于 16 位 TIM2，24 MHz 时基，Y 反馈通过 DMA1 Channel 7。最新接线与构建以[数字锁相接入](../../../digital/DPLL接入.md)为准。

- 日期：2026-11-28
- 分支：`integration/local-2026f`
- 远端基线：`main` / `8f843cf`
- 状态：架构方向已确认，待实施

## 1. 目标

把本地 `2026F` 中仍有价值的成果并入队友仓库 `2026-F`，形成唯一项目：

- 后续 GitHub Commit / Push 只面对一个仓库。
- 正式方案采用 AD9910 数字锁相环。
- 正式固件以已有 `digital/` 代码为基座，最小改动接入本地 DPLL。
- 不删除或破坏远端已有的模拟 PLL、接口文档和测试记录。
- 不把可重新生成的 1.7GB 过程产物带进 Git。

## 2. 现状与约束

远端已有：

- `analog/`：行为级模拟 PLL 仿真，作为对照路线保留，不参与正式固件。
- `digital/`：HAL 固件、LCD、触控、按键、控制状态机、AD9910 驱动和主机测试。
- `demand.md`：需求与验收分析。

本地独有且要保留：

- AD9910 软件 DPLL 的算法和固件实现。
- POWER / X / Y 三板 LTspice 工程、符号、NET MAP、BOM。
- AD9910 普通版模块封装、接线图和 bring-up 记录。
- 板级仿真、关键指标 JSON、关键结果图。
- 4046 fallback 的源码级归档。

约束：

- 正式固件是 `digital/`，不是再维护一套 refbase 作为上位机入口。
- 远端已有代码只做适配数字锁相环所必需的修改。
- 旧本地目录 `2026F` 保留，不删除、不重命名，作为回滚备份。
- 本阶段不实现要求 5 的摄像头、图像识别和自动搜索。
- 不推送远端；完成后停在集成分支。

## 3. 目标目录

```text
2026-F/
├─ PROJECT_STATUS.md                新增；当前唯一进度口径
├─ analog/                          远端原样
├─ digital/                         远端基座，少量适配
│  ├─ core/                         原则上不改
│  ├─ firmware/
│  │  ├─ board_config.h             修改：引脚与能力
│  │  ├─ board_port.c               修改：TIM2 捕获、DPLL 桥接
│  │  ├─ ad9910.c / ad9910.h        修改：引脚、快速 profile 写入
│  │  ├─ dpll.c / dpll.h            新增：HAL 版数字锁相环
│  │  └─ 其他                        不改
│  ├─ tools/setup_project.py        修改：加入 dpll.c
│  ├─ MDK-ARM/ec_f103_hal.uvprojx   修改：加入 dpll.c
│  └─ DPLL接入.md                   新增：新引脚、模式、限制
├─ hardware/                        新增
│  ├─ README.md
│  ├─ three-board/
│  ├─ stm32-board/
│  ├─ ad9910-module/
│  └─ bom/
├─ ad9910-dpll/                     新增；参考实现与仿真
│  ├─ README.md
│  ├─ docs/
│  ├─ firmware/
│  │  ├─ refbase/                   当前 DPLL 参考固件源码
│  │  └─ bringup-dds-demo/          最新 AD9910 驱动验证
│  ├─ sim/
│  ├─ tools/
│  └─ results/
└─ archive/
   ├─ README.md
   ├─ 4046-fallback/
   └─ history/
```

`analog/`、`digital/` 中未列出的跟踪文件必须保持字节不变。

## 4. 正式固件数据流

```text
外部信号源
  ├─ 示波器 X
  └─ R1 → X → U1 → XBUF
                    ├─ U4 → A2 → PA2 / TIM2_CH3
                    └─ Y 板直通输入 S1

AD9910 → 滤波/×4 → U5 S2 → U3 → Y
                                ├─ 示波器 Y
                                └─ U6 → A3 → PA3 / TIM2_CH4

STM32:
  TIM2_CH3/CH4 捕获
    → dpll_on_capture()
    → 鉴相、频率前馈、相位积分
    → ad9910_write_profile_fast()
    → DPLL 锁定状态 / f_X 快照
    → board_port 提供给 ec_control 和 UI
```

控制关系：

- `EC_DIRECT`：DPLL 只测频，不驱动 DDS；U5 由硬件跳线选直通。
- `EC_CIRCLE`：DPLL 运行，$N=1$，目标相位 90°。
- `EC_INFINITY`：DPLL 运行，$N=2$，目标相位 0°。
- 幅度档：2/4/6/8div 映射到 ASF 的 1/4、1/2、3/4、满幅。
- 自动模式：状态机保留，但因视觉能力未实现，启动仍返回 `EC_UNSUPPORTED`。

## 5. 引脚变更

| 功能 | 远端旧固件 | 本地实际硬件 |
|---|---|---|
| AD9910 CS | PA4 | PB12 |
| AD9910 SCLK | PA5 | PB13 |
| AD9910 SDIO | PA7 | PB15 |
| AD9910 IO_UPDATE | PA2 | PC6 |
| AD9910 RESET | PA3 | PC7 |
| X 过零捕获 | PA6 / TIM3_CH1 | PA2 / TIM2_CH3 |
| Y 过零捕获 | 无 | PA3 / TIM2_CH4 |

PA2/PA3 从 AD9910 控制脚改为 TIM2 双捕获；原 JP2 模拟板接口不再编译。

AD9910 的 Profile 选择保持远端“上电扫描所选 Profile”的策略，不假定本地一定是 Profile 0。系统时钟以 `ad9910_sysclk_hz()` 的实际配置计算 FTW，不硬编码 1GHz。

## 6. DPLL 模块边界

新增 `firmware/dpll.c/h`，从本地 `dpll.c` 移植，保留：

- 16 位 TIM2 时基：预分频 2，计数频率 24MHz，1kHz 周期 24000 tick。
- X 周期测量与一阶滤波。
- `FTW = round(N·f_X·2^32/f_sys)` 频率前馈。
- X/Y 过零时差鉴相。
- 一阶误差滤波、0.3° 死区、POW 积分。
- 1°/200ms 锁定判据、50ms 丢信号判据。
- 10kHz 上限的更新抽取。

适配点：

- 计时基准改为 HAL tick / TIM2。
- Profile 写入使用 AD9910 当前扫描到的 Profile。
- 捕获中断只更新状态和 pending 标志；长 SPI 写操作在 `dpll_task()` 中执行，避免在 100kHz 捕获中断里做长写。
- 频率控制字使用 `ad9910_sysclk_hz()`。
- 不移植本地 Flash 参数、LCD 页面和 CLI；这些由远端 `digital/` 已有设施承担。

## 7. 对远端代码的最小改动

| 文件 | 改动 |
|---|---|
| `digital/firmware/board_config.h` | 新引脚、TIM2 常量、DPLL 能力开关 |
| `digital/firmware/board_port.c` | TIM2 初始化；DPLL 捕获回调；用 DPLL 快照替代原模拟板执行器；启用数字执行器能力 |
| `digital/firmware/ad9910.c` | 控制引脚改 B/C 口；增加无回读的快速 Profile 写入；保持上电读回和 Profile 扫描 |
| `digital/firmware/ad9910.h` | 声明快速写入接口 |
| `digital/tools/setup_project.py` | `APP_SOURCES` 增加 `firmware/dpll.c` |
| `digital/MDK-ARM/ec_f103_hal.uvprojx` | 加入 `dpll.c` |

不改：

- `digital/core/ec_control.c/h`
- `digital/core/lcd_dashboard.c`
- `digital/tests/` 中现有测试
- `analog/`
- `demand.md`
- 根 `README.md`
- 远端 `.gitignore`

## 8. 文档口径

新增 `PROJECT_STATUS.md`，写明：

- 正式有线方案：AD9910 数字 DPLL。
- `analog/` 是保留的模拟对照路线，不代表当前固件。
- `digital/` 是正式控制基座。
- `ad9910-dpll/` 是参考固件、仿真和证据库。
- 要求 5 尚未实现。

新增文档使用相对链接，不保留本机绝对路径。

## 9. 新增资产范围

纳入：

- 所有自写 C、LTspice 源、Python、Markdown。
- 文档引用的关键 PNG/PDF。
- 指标 JSON、BOM、NET MAP、最终板符号。
- refbase 与 dds_demo 的可构建源码（去掉 Output/Objects/Listings）。
- 4046 fallback 的 `.asc/.cir` 和说明。

排除：

- `*.raw`、Keil 编译产物、`.o/.axf/.hex/.crf/.dep`、`uvguix`。
- `.bak`、`__pycache__`、重复 CMSIS/HAL 库。
- 厂商 LCD 整包与 demo 副本。
- 过程照片、板图变体、未引用的大图。
- 旧 `firmware/` 整体；只提取 `.ioc` 与 `dpll_model.py`。

目标是新增约 30MB，避免 1.7GB 历史生成物进入 Git。

## 10. 验证

必须完成：

1. 在分支上提交后，`git diff --name-status main...HEAD` 只允许：
   - 新增文件 `A`；
   - 第 7 节列出的 6 个既有文件为 `M`；
   - 不得出现删除 `D` 或其他既有文件修改。
2. 用 Keil 重新构建 `digital/MDK-ARM/ec_f103_hal.uvprojx`，要求 0 error；若本机工具链阻塞，明确记录，不宣称通过。
3. 远端原有 PC 测试因本机无 host GCC 无法执行时，保留基线失败证据，不伪造通过。
4. 静态检查新增文档中的相对链接和绝对路径残留。
5. 不推送；等待人工检查后再决定 push。

## 11. 回滚

- 现有本地 `2026F` 不动。
- 所有合并改动在 `integration/local-2026f`，`main` 不受影响。
- 删除该分支即可撤销全部合并。