# 01A 真实信号链 .asc 操作教程

> 本文对应早期单板 ASC。下文的 J 编号、供电与 MODE 电平保存该模型口径；三板实物用[三板接线](../../hardware/three-board/设计与仿真.md)和[正式 DPLL 接口](../../digital/DPLL接入.md)。

本教程只讲怎么打开、看懂、运行和修改这个封装级原理图：

- 工程文件：`sim/ltspice/req1_real_chain/req1_real_chain.asc`
- 理论背景：`docs/仿真教程/01_要求1_对角线.md` 第 5.4 节
- 文件清单：同教程 6.1 节

## 1. 这个文件是什么

它是要求 1 真实信号链的 **PCB 导向 LTspice 图形工程**，不是最终 PCB Layout。它把器件画成带脚号的封装块，并给出连接器、电源分组和网络标签；封装块内部仍是行为级模型，所以可以先仿真。

三行结构：

| 行 | 内容 |
|---|---|
| y=300 | J1 输入 → R1 → X → U1 输入缓冲 →（BUF 标签）→ U3 输出缓冲 → R11 → J3 输出 |
| y=1000 | J2 AD9910 模块 → R4 → R5/C2/R6 滤波 → U2 ×4 → U5 S2；U5 的 S1 接 BUF，D 接 SEL 回到 y=300 的 U3 输入 |
| y=1800 | J4 电源、C5–C14 去耦、V2/V5 控制/5V 源、U4 输入调理与过零比较 |

U5 ADG409BNZ 画在 U2 封装块右侧，不占 y=300 主行；它通过 `BUF`、`SEL`、`DDSG` 三个同名标签与上下两行相连。要求 1 使用直通行：U5 选 S1（BUF），`MODE=0`；DDS 模式选 S2（DDSG），`MODE=1`。

## 2. 打开前必须一起保留的文件

`.asc` 不是单文件工程，同目录下必须有：

- `OPA5.asy`：U1/U2/U3 的 OPA192 5 脚运放封装块
- `CMP6.asy`：U4 的 TLV3501 6 脚比较器封装块（SOT-23-6）
- `ADG409_SPDT.asy`：U5 的 ADG409BNZ 8 脚功能块（内部 A/B 两组并联作 SPDT）
- `AD9910_MOD.asy`：J2 的 AD9910 模块 2×5 排针块
- `CONN_2.asy`、`CONN_2_L.asy`、`CONN_5.asy`：J1/J3/J4 连接器
- `req1_models.lib`：上述封装块内部的行为级子电路

移动工程时这几个文件要一起移动，否则 LTspice 会找不到符号或子电路。

## 3. 打开与运行

### 3.1 图形界面

1. 双击 `req1_real_chain.asc`，或在 LTspice 里 `File > Open` 选择它；
2. `Simulate > Run`；
3. 波形窗口默认可能是空的，用 `Plot Settings > Add Trace` 添加 `V(X)`、`V(Y)`；
4. 要看李萨如图，把横轴从 `time` 改成 `V(X)`，只保留 `V(Y)`；
5. 调好后 `Plot Settings > Save Plot Settings` 保存。

### 3.2 命令行

```bash
cd "ad9910-dpll/sim/ltspice/req1_real_chain"
"G:/Program Files/ADI/LTspice/LTspice.exe" -b -ascii req1_real_chain.asc
```

`req1_real_chain.log` 里应看到：

```text
vx_pp: PP(V(X) )=3.999767...
vy_pp: PP(V(Y) )=3.999401...
```

对应 0.5 V/div 下的 7.99953 div / 7.99868 div（ADG409 替换后；ADG419 原 7.99880 div）。

## 4. 怎么看懂图上的封装块

### 4.1 OPA5 / CMP6

U1/U2/U3 是 **OPA192**，5 脚 SOT-23-5 封装块；U4 是 **TLV3501**，6 脚 SOT-23-6 封装块。两者型号都写在封装块内部，但脚位不同。

OPA192（U1/U2/U3）：

| 脚号 | 名称 | 作用 |
|---|---|---|
| 1 | OUT | 输出 |
| 2 | V− | 负电源 |
| 3 | IN+ | 同相输入 |
| 4 | IN− | 反相输入 |
| 5 | V+ | 正电源 |

TLV3501（U4，CMP6.asy）：

| 脚号 | 名称 | 作用 |
|---|---|---|
| 1 | IN− | 反相输入 |
| 2 | V− | 负电源（GND） |
| 3 | IN+ | 同相输入 |
| 4 | V+ | 正电源（+5 V） |
| 5 | OUT | 输出 |
| 6 | SHDN | 关断；接地使能 |

封装块内部用 `UniversalOpamp2`（U4 用比较器模型），所以脚位是 PCB 脚，模型是行为级。**TLV3501 的 5 脚封装是错的**：SOT-23-6 必须把 SHDN 接地，否则器件不工作。

U4 的输入调理：BUF 经 C12 10 µF 交流耦合到 R16/R17 10 kΩ 分压，中点 CMPP 接 U4 的 IN+；R17 另一端接 CMPN（2.5 V 偏置，由 R18/R19 10 kΩ 和 C13 10 µF 产生），U4 的 IN− 也接 CMPN。CMPP 为 1.5–3.5 V，过零仍在 BUF=0；C12 高通的转折约 0.8 Hz。U4 输出经 R14 10 kΩ/R20 20 kΩ 分压，ZC 为 0–3.33 V，供 MCU。

U2 的增益网络：DDSF 进 IN+；IN− 经 R7=1 kΩ 接地、R8=3 kΩ 接回 OUT，所以增益为 $1+R8/R7=4$。图上 R8 从输出沿运放上方回到 IN−，R7 从 IN− 节点水平向左接地，输入线单独从 IN+ 进入；三者在运放左侧不再共用同一段竖线。

### 4.2 J2 AD9910 模块

J2 是 2×5 排针。为了不把控制标签压到 R4，符号左侧集中画控制/电源脚，右侧只画 OUT/GND2；**脚号不变**：

| 脚号 | 名称 | 在符号哪一侧 |
|---|---|---|
| 1 | VCC3V3 | 左 |
| 2 | GND | 左 |
| 3 | SCLK | 左 |
| 4 | SDIO | 左 |
| 5 | CS | 左 |
| 6 | IO_UPDATE | 左 |
| 7 | RESET | 左 |
| 8 | PWR_DWN | 左 |
| 9 | OUT | 右 |
| 10 | GND | 右 |

9 脚 OUT 明确接到 R4；R4 之后是 R5/C2/R6 重建滤波，再进 U2。

### 4.3 连接器

| 连接器 | 脚位 |
|---|---|
| J1 输入 | 1 SIG，2 GND |
| J3 输出 | 1 SIG（Y），2 GND |
| J4 电源 | 1 +12V，2 −12V，3 +5V，4 +3V3，5 GND |

### 4.4 电源与网络标签

电源行不是串联的一串器件，而是三组并联去耦：

- `VCC`：J4.1、U1.5、U2.5、U3.5、U5.4、C5、C6
- `VEE`：J4.2、U1.2、U2.2、U3.2、U5.7、C7、C8
- `+5V`：J4.3、U5.5（ADG409 EN，+5 V）、V5、C11、U4.4（TLV3501 V+）、C14、R18
- `+3V3`：J4.4、J2.1、C9、C10
- `GND`：J4.5、J1.2、J3.2、U5.3、U4.2、U4.6，以及所有接地符号
- `BUF`：U1.1、U5.2、C12
- `CMPP`：U4.3、R16、R17
- `CMPN`：U4.1、R17、R18、R19、C13
- `MODE`：U5.6、V2、R15
- `Y`：J3.1、R11、R12、R13、C4
- `SEL`：U5.1、U3.3、R10

图上不再写 `NET MAP` 文本；上面这些列表就是完整对应关系。LTspice 里同名网络标签就是连在一起的，不需要画长线；每个器件脚先留一段短引线再接标签或电源轨。

### 4.5 控制源与 ADG409BNZ

- `V2` 是 `MODE` 的控制电压源，表达式为 `3.3*MODE`，参数填 0/1 时实际输出 0 V/3.3 V；对应 PCB 上 STM32 的 GPIO，不是电源。
- `.asc` 默认 `MODE=0`：U5 选 S1（BUF，直通）；`MODE=1` 时 V2 输出 3.3 V，U5 选 S2（DDSG，DDS）。

S1/S2 已合并为 U5 **ADG409BNZ**（DIP-16）SPDT；A/B 两组并联，型号写在封装块内：

| ADG409BNZ 脚 | 连接 |
|---|---|
| 1 A0 | MODE（0 V=BUF，3.3 V=DDSG；V2 输出 3.3×MODE） |
| 2 EN | +5 V（高有效；低电平全部关断） |
| 3 A1 | GND（只用通道 1/2，A1=0） |
| 4/5 S1A/S1B | BUF（直通） |
| 6/7 S2A/S2B | DDSG（AD9910 路径） |
| 8 VSS | −12 V |
| 9/10 S3B/S3A | GND（未用） |
| 11/12 S4B/S4A | GND（未用） |
| 13/14 OUTB/OUTA | SEL（两输出并联） |
| 15 VDD | +12 V |
| 16 GND | 0 V |

ADG409BNZ 是 4 通道差分 4:1 多路开关；把 A/B 两组同相并联后当 SPDT 用，等效 Ron≈50 Ω（单片 100 Ω 并联）。U5 后面是 U3 的高阻输入，串联 Ron 不影响幅度；切换仍是先断后合。A1 的 8 脚功能符号 `ADG409_SPDT.asy` 保留原布局，实际 16 脚按上表接线；`EN` 接 +5 V，`A1` 接 GND，未用的 S3/S4 接地。旧的 `ADG419.asy` 仅作备份，不再用于 A1。

`R15` 100 kΩ 从 MODE 到 GND：MCU 复位或 GPIO 高阻时，ADG409 的 A0 被拉到 0 V，上电默认选 S1（直通）。仿真里 V2 是理想源，不接 R15 也看不出问题，但实物必须有。

### 4.6 U4 输入调理、输出分压与 Y 匹配

- `C12` 10 µF 从 BUF 到 R16；`R16`/`R17` 10 kΩ 把交流信号衰减到 0.5×；`R18`/`R19` 10 kΩ 给出 2.5 V 偏置，`C13` 10 µF 把偏置做成交流地。U4 的 IN+（CMPP）为 2.5 V ± 1 V（1.5–3.5 V），IN−（CMPN）为 2.5 V；过零仍在 BUF=0。
- U4 的 V+ 接 +5 V，SHDN 接 GND；输出经 `R14` 10 kΩ/`R20` 20 kΩ 分压，ZC 为 0–3.33 V，供 STM32。
- `R13` 10 MΩ 从 Y 到 GND，与 X 侧的 R3 10 MΩ 对应，使两路直流负载都为 909 kΩ；仿真斜率 0.999893（ADG409 替换后；ADG419 原 0.999908）。
- 这些网络在图上用 `CMPP`/`CMPN` 标签与 U4 相连；C12/C13 上电约 0.2 s 建立偏置，MCU 应等稳定后再测过零。

## 5. 修改模式

### 5.1 在 `.asc` 里改

在图右侧的指令文本里找：

```text
.param MODE=0
```

直通：`MODE=0`（V2 输出 0 V，U5 选 S1/BUF）。
DDS 模式：`MODE=1`（V2 输出 3.3 V，U5 选 S2/DDSG）。

### 5.2 用命令行版本

- 直通：`req1_real_chain.cir`（旧理想开关模型，`MODE=1` 表示直通）
- DDS：`req1_real_chain_dds.cir`（旧理想开关模型，`MODE=0` 表示 DDS）

注意：`.cir` 的 `MODE=1` 是旧拓扑的直通；`.asc` 的 `MODE=0` 是 U5 的 S1 直通，两者编号相反。

## 6. 修改电路时的规则

1. **每个器件两端都留导线**：不要把电阻/电容的脚直接放在另一条导线、结点或接地符号上；先拉一段 30–40 单位的支线。
2. **电源/控制标签同名才相连**：改 `VCC`/`VEE`/`+3V3`/`+5V`/`MODE` 时，要同时改所有同名标签。
3. **不要穿过封装框**：输入/输出线从引脚端头进出，不要在封装框内部绕线。
4. **移动封装块时保持引脚坐标对齐**：LTspice 不会自动拉伸导线；移动后要重新接引脚。
5. **改 `.asy` 后重启 LTspice**：符号会被缓存，关闭整个 LTspice 再打开才会刷新。

## 7. 常见问题

### 7.1 看到 `;5 V+` 或引脚像悬空

自定义 `.asy` 的 `TEXT` 行不能写 `;`，否则分号会原样显示；`PIN` 坐标还要用 `LINE` 连到封装框。当前 `.asy` 已修好，若仍看到旧样子，说明 LTspice 加载了缓存的旧符号：完全关闭 LTspice 后重开。

### 7.2 运行时报找不到符号/子电路

确认 `.asc` 同目录下仍有 `OPA5.asy`、`CMP6.asy`、`ADG409_SPDT.asy`（旧 `ADG419.asy` 备份）、`AD9910_MOD.asy`、`CONN_2.asy`、`CONN_2_L.asy`、`CONN_5.asy`、`req1_models.lib`。移动工程时不能只移动 `.asc`。

### 7.3 波形窗口没有曲线

用 `Plot Settings > Add Trace` 添加 `V(X)`、`V(Y)`；或点击原理图上的 `X`、`Y` 节点。

### 7.4 想看李萨如图

把横轴从 `time` 改为 `V(X)`，只保留 `V(Y)`；详细步骤见 `01_要求1_对角线.md` 6.2 节。

## 8. 与本教程配套的文件

- 理论教程：`docs/仿真教程/01_要求1_对角线.md`
- 简化系统图：`sim/results/req1_real/req1_real_schematic.png`
- 直通 `.cir`：`sim/ltspice/req1_real_chain/req1_real_chain.cir`
- DDS `.cir`：`sim/ltspice/req1_real_chain/req1_real_chain_dds.cir`
- 生成 `.asc` 的脚本：`sim/python/build_req1_real_asc.py`
