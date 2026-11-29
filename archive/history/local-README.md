# 2026F 李萨如图形显示控制装置

> 合并前的项目快照。当前统一采用数字锁相和 POWER/X/Y 三板，见[项目状态](../../PROJECT_STATUS.md)。

当前阶段：理论与硬件仿真 + 基础部分固件。A0/A1 完成；A2 的 4046 芯片级已跑（径向 0.55 div、THD 5.46%，留作 fallback）；A2/A3/A4 的 AD9910 数字 PLL **板级闭环**已跑（径向/∞/线偏差 ≤0.054 div；含 32/16/14 位、5 µs SPI、100 ns 捕获）。**2026-10-31：STM32 基础部分固件（要求 1–4）已生成 CubeMX/Keil 工程并编译 0 error/0 warning，离散环路模型 0.010–0.018 div；AD9910 模块未到，实物 bring-up 待做。**

STM32 已可用：基础部分固件工程已建并通过编译；AD9910 模块未到，实物调试待模块到货。仿真文件、固件与教程都放在本目录。

## 先读

- [工作计划](工作计划.md)
- [00 仿真环境与测量口径](../../ad9910-dpll/docs/00_仿真环境与测量口径.md)
- [01 要求 1：直通模式与对角线](../../ad9910-dpll/docs/01_要求1_对角线.md)
- [01A 真实信号链 .asc 操作教程](../../ad9910-dpll/docs/01A_真实信号链_ASC操作.md)
- [03 STM32 板级封装与 DDS 接口](../../ad9910-dpll/docs/03_STM32指南者板级封装与DDS接口.md)
- [04 STM32 固件：接线与调试](../../ad9910-dpll/docs/04_STM32固件_接线与调试.md)
- [三板工程：原理图与仿真](../../hardware/three-board/设计与仿真.md)
- [固件设计_基础部分](../../ad9910-dpll/docs/固件设计_基础部分.md)

## 快速运行 A1

### 看图形（LTspice 原生，推荐）

1. 打开 `sim/ltspice/req1_diagonal/req1_diagonal.asc`，`Simulate > Run`；
2. 在原理图上点击 `X`、`Y` 节点添加 `V(x)`、`V(y)`，然后只保留 `V(y)` 曲线；
3. 把鼠标移到横轴刻度区，光标变成尺子后左键单击（部分版本是右键），打开 `Axis Control`；
4. 把 `Horizontal quantity` 从 `time` 改成 `V(x)`；
5. 横轴、纵轴范围都设为 `-2 V .. 2 V`，按 0.5 V/div 读数。

不需要导出 raw 或写脚本。

### 命令行复现 + 可选测量

```bash
cd "ad9910-dpll/sim/ltspice/req1_diagonal"
"G:/Program Files/ADI/LTspice/LTspice.exe" -b -ascii req1_diagonal.cir

cd "ad9910-dpll/sim/python"
python plot_xy.py "../ltspice/req1_diagonal/req1_diagonal.raw" \
  --freq 1k --tmin 1m --tmax 2m \
  --out "../results/req1/req1_diagonal_xy.png" \
  --metrics-out "../results/req1/req1_diagonal_metrics.json" \
  --title "Requirement 1: Y = X, 0.5 V/div"
```

## A1 结果

| 指标 | 结果 |
|---|---:|
| X 峰峰值 | 7.99998 div |
| Y 峰峰值 | 7.99998 div |
| 斜率 | 1.0000 |
| 到理想对角线最大距离 | 0.0000 div |
| 相位差 | 0.000° |

结果图：`sim/results/req1/req1_diagonal_xy.png`

## 板级闭环（要求 2–4）

STM32F103VET6 板符号（850×860，右侧 VREF/SDIO、I2S/SPI2、SPI1、I2C1/2 四块从上往下；I2S/I2C 保持原 2×6）+ AD9910 模块 + 两路过零比较器 + OPA192 缓冲 + 固件 DPLL。控制字经过 32/16/14 位量化、5 µs SPI 保持延迟和 100 ns 捕获延迟。

- 板级原理图
- A2 90° 圆
- A3 ∞
- A4 幅度档
- 指标 JSON

| 项 | 结果 | 判据 |
|---|---:|---:|
| A2 相位 / 径向 / THD | 90.0000009° / 0.0002204 div / 0.003036% | 90° / ≤0.2 div |
| A3 2f 相位 / ∞ 偏差 | 0.0003433° / 0.083463 div | 0° / ≤0.2 div |
| A4 线偏差（四档） | 0.0000235 / 0.0000344 / 0.0000657 / 0.0001876 div | ≤0.2 div |

```bash
cd "ad9910-dpll/sim/ltspice/req2_dds"
"G:/Program Files/ADI/Ltspice/Ltspice.exe" -b -ascii board_a2.asc
```

详细模型边界见 [03_STM32指南者板级封装与DDS接口.md](../../ad9910-dpll/docs/03_STM32指南者板级封装与DDS接口.md) 的 6.2 节。

## 三板工程（POWER / X / Y）

为便于实际焊接与调试，整机分成三块自制板：POWER（12 V 输入、+12 V 直通、+5 V/2 A、−12 V/100 mA）、X（输入缓冲 + 过零比较 → A2）、Y（AD9910 模块 + ×4 + ADG409 + 输出缓冲 + 过零比较 → A3）。STM32 指南者板与 AD9910 普通版模块为外购/现成板，不计入三块自制板。

- [设计与仿真总文档](../../hardware/three-board/设计与仿真.md)
- X 板原理图、Y 板、POWER 板
- 三板系统图
- LTspice 工程：three_board/
- 指标：system_metrics.json

| 用例 | 三板结果 | 判据 |
|---|---:|---:|
| A2 相位 / 径向 | 90.0000009° / 0.0002206 div | 90° / ≤0.2 div |
| A3 2f 相位 / ∞ 偏差 | 0.0003430° / 0.083494 div | 0° / ≤0.2 div |
| A4 线偏差（2/4/6/8 div） | 0.0000222 / 0.0000368 / 0.0000661 / 0.0001876 div | ≤0.2 div |
| A1 直通幅度误差 | 0.02084 div | ≤0.2 div |
| POWER（5 V 2 A / −12 V 0.1 A） | 4.9446 V / −11.9201 V | ±5% |

电源板 U1 为平均开关模型、U2 为功能级 −12 V 模型；系统仿真用理想电源轨，电源板单独仿真。OPA192 不在器件库清单中，可采购，或用库存 OPA2131/OPA4228 并重调 `PHI_TRIM`（详见文档第 4、7 节）。

## 真实信号链（AD9910 + 直通）

要求 1 的实际装置不是两路理想源。真实信号链包含输入缓冲、AD9910、重建滤波、输出放大、U5 ADG409BNZ 选择、电源和示波器输入：

- 简化系统图：req1_real_schematic.png
- PCB 导向 LTspice 工程（3200×2300，封装块 + J1/J2/J3/J4 连接器）：req1_real_chain.asc
- 封装符号：OPA5.asy、CMP6.asy、ADG409_SPDT.asy、AD9910_MOD.asy、CONN_2.asy、CONN_2_L.asy、CONN_5.asy
- 封装内部模型库：req1_models.lib
- 直通路径命令行版本（MODE=1）：req1_real_chain.cir
- AD9910 路径（MODE=0）：req1_real_chain_dds.cir
- 原理图/ASC 生成脚本：draw_req1_real_schematic.py、build_req1_real_asc.py

| 指标 | 直通 MODE=1 | AD9910 MODE=0 | 判据 |
|---|---:|---:|---:|
| X 峰峰值 | 7.99953 div | 7.99953 div | 8 div |
| Y 峰峰值 | 7.99911 div | 7.99834 div | 8 div |
| 到对角线最大距离 | 0.000599 div | 0.004107 div | ≤0.2 div |
| 相位差 | -0.0118° | -0.0827° | 按图形偏差 |

上表是 `.cir` 理想开关模型。`.asc` 用 U5 ADG409BNZ，`MODE=0` 直通：Xpp=7.99953 div、Ypp=7.99868 div、斜率 0.999893、最大偏差 0.000820 div（ADG419 原值 Ypp 7.99880、斜率 0.999908、偏差 0.000636 div；差异 <0.0002 div，仍远小于 0.2 div），与 `.cir` 直通列相差不到 0.0003 div。

要求 1 使用直通路径；AD9910 路径为要求 2–5 预留。`.asc` 里：

- U1/U2/U3 是 **OPA192**，5 脚 SOT-23-5 封装块，脚位 `1 OUT、2 V−、3 IN+、4 IN−、5 V+`；U4 是 **TLV3501**，6 脚 SOT-23-6，脚位 `1 IN−、2 V−、3 IN+、4 V+、5 OUT、6 SHDN`，SHDN 接地使能；型号已写在封装块内；
- U4 不再直接接 ±2 V 的 BUF：C12 10 µF 交流耦合，R16/R17 10 kΩ 衰减到 0.5×，R18/R19 10 kΩ + C13 10 µF 给出 2.5 V 偏置，U4 IN+ 为 1.5–3.5 V；U4 输出经 R14 10 kΩ/R20 20 kΩ 分到 0–3.33 V 的 ZC；
- R15 100 kΩ 把 MODE 下拉到 GND，上电默认 S1 直通；R13 10 MΩ 与 X 侧 R3 10 MΩ 对应，X/Y 直流负载都为 909 kΩ；
- J2 是 **AD9910** 模块的 2×5 排针，`9` 脚 OUT 明确接到 R4；
- S1/S2 已合并为 U5 **ADG409BNZ** SPDT（A/B 并联），画在 U2 右侧（`D=SEL、S1=BUF、S2=DDSG、IN=MODE`，±12 V + EN=5 V）；`.asc` 默认 `MODE=0` 选 BUF 直通，`MODE=1` 时 `V2` 输出 3.3 V（MCU GPIO 电平）选 DDSG。J4 已改为 5 脚，J4.3 = +5 V 供 EN；如果实验室电源没有 5 V，可加 78L05。EN 必须为高（+5 V 或 +3V3，ADG409 VIH≈2.4 V）。
- J1/J3/J4 是输入、输出、电源连接器；
- V1、VCC/VEE/V33、R2/C1/R12/C4 是仿真专用，不对应 PCB 器件；R3/R13 10 MΩ 是 PCB 上的 X/Y 阻抗对应电阻。

AD9910 在仿真中是行为级模型（0.5 V peak、50 Ω 输出），实际模块参数需要实测后回填。`.asc` 依赖同目录的 `.asy` 和 `req1_models.lib`，移动时要一起移动；`.cir` 是只依赖 LTspice 自带库的独立网表。LTspice 不是 PCB 工具，封装脚位/连接器映射已给出，实际 Layout 仍需 KiCad/Altium。

## 要求 2–4：PLL 相干源（A2/A3/A4）

自由运行 AD9910 无法稳定保持 90° 和 2f 相位，A2/A3/A4 先用行为级 PLL 验证相干源：

- A2/A3 工程：req2_pll.asc，相位域参考 req2_pll.cir；
- A4 工程：req4_pll.asc；
- 行为块与模型：pll_models.lib，六个 `.asy` 同目录；
- 教程：02_要求2-4_PLL正交圆与倍频.md。

当前结果：A2 `.asc` 相位 90.03°、圆径向偏差 0.052 div；A3 `.cir` 奇对称 0.082 div、`.asc` 0.376 div（待闭合）；A4 `.cir` 四档 2/4/6/8 div 误差 0。硬件落点：STM32 数字 PLL + AD9910 外部 REFCLK，或 4046/74HC74 + 正弦重建。

## AD9910 软件 PLL 路线（2026-10-30 起）

**布局按 PCB 逐像素重绘（全部模块保留）**：pcb_clean_trace.png（原 PCB 照片已删除）；对齐校验：pcb_overlay_compare.png；带 AD9910 连线的叠加：pcb_layout_overlay.png。LTspice 符号只做接线（紧凑）。

A2–A4 主路线改为 **STM32F103VET6（野火指南者）+ AD9910**：STM32 做鉴相/环路滤波，AD9910 当 NCO；不再需要 20–120 kHz 可切换滤波器和 VGA。4046 路线保留为纯硬件 fallback，A2 结果仍有效。

封装按 **PCB 丝印**：LTspice 符号是紧凑连接器面板 1400×1000（右侧 5 个 JP 两列：**VREF / SDIO / I2S/SPI2 / SPI1 / I2C1/2-USART2/3**；顶部 **6路ADC / CAMERA**；底部 **JP8**；**ONBOARD/MCU** 居中）；脚名直接用封装丝印 `B12/C6/A2/VR/3V3/5V/GND`，不出现 `JP3_`/`PA2/PB12` 别名；完整逐孔图见 PNG。AD9910 接 **I2S/SPI2** 的 `B12/B13/B15/C6/C7/B8/3V3/5V/GND`，输入捕获接 **I2C1/2-USART2/3** 的 `A2/A3`；孔旁丝印就是接线依据，不用原理图的 IO1/CS/CE 名字。

- 板级封装：STM32F103VET6_BOARD.asy
- 模型与接线：req2_dds.lib、stm32_board_wiring.asc
- 引脚表/冲突/供电：03_STM32指南者板级封装与DDS接口.md
- 引脚图：stm32_board_pinmap.png
- 闭环模型：dpll_loop.asc、STM32_DPLL.asy、AD9910_NCO.asy
- 结果图：A2 90° 圆、A3 ∞ 形、A4 四档

| 项 | AD9910 闭环结果 | 判据 |
|---|---:|---:|
| A2 相位 / 径向偏差 | +90.0000° / 0.0003 div | 90° / ≤0.2 div |
| A3 2f 相位 / ∞ 偏差 | −0.0003° / 0.0013 div | 0° / ≤0.2 div |
| A4 斜率 / Ypp | 0.25/0.5/0.75/1；2/4/6/8 div | 同左 |
| A4 线偏差 | ≤0.0019 div | ≤0.2 div |

> 建模注意：把 5 µs SPI 延迟直接塞进反馈会造出 36°/72°/162° 的假相移；该延迟应从理想控制律中移除，固定值在校准表里抵消。

## STM32 固件（基础部分 1–4）

2026-10-31 起进入阶段 B。烧录工程在 `firmware_refbase/`（整份野火 ref_LCD 工程 + 标准库 App 层）：

- 设计：[固件设计_基础部分](../../ad9910-dpll/docs/固件设计_基础部分.md)
- 接线与调试教程：[04_STM32固件_接线与调试.md](../../ad9910-dpll/docs/04_STM32固件_接线与调试.md)
- 工程：BH-F103.uvprojx
- 环路模型：dpll_model.py
- 器件表：[器件表.md](../../hardware/bom/器件表.md)
- 旧的 CubeMX/HAL 工程：firmware/（保留对照，不再烧录）

状态：编译 0 error/0 warning；**2026-10-31 实机点亮 LCD**；1k/10k/50k/100k、N=1/2 模型相位 0.30–0.50°（4 div 圆 0.010–0.018 div）；AD9910 模块未到。

```bash
cd "ad9910-dpll/firmware/refbase/Project/RVMDK（uv5）"
"D:/Programming/Keil_v5/UV4/UV4.exe" -r BH-F103.uvprojx -j0 -o rebuild.log
```

## 目录

```text
docs/
  工作计划.md
  仿真教程/
sim/
  ltspice/       LTspice 工程与运行产物
  multisim/      可导入的 SPICE 网表与搭建说明
  python/        可选：raw 解析、自动测量、报告图
  results/       图与 JSON 指标
```

固件（F103VE + AD9910）已在 `firmware_refbase/` 建好（基础部分 1–4，纯标准库 + ref_LCD 整包工程）；视觉（PC + USB 摄像头）等要求 5 阶段再建。

## 工具

- LTspice 26：`G:\Program Files\ADI\LTspice\LTspice.exe`
- Multisim 14.3：`C:\Program Files (x86)\National Instruments\Circuit Design Suite 14.3\multisim.exe`
- Python 3.13：`D:\Anaconda\python.exe`
