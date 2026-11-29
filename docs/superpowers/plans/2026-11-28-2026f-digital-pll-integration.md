# 2026-F 数字锁相环合并实施计划

> PR #1 合入时的设计快照。下文实施步骤和当时的参数用于追溯。当前固件基于 16 位 TIM2，24 MHz 时基，Y 反馈通过 DMA1 Channel 7。最新接线与构建以[数字锁相接入](../../../digital/DPLL接入.md)为准。

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在队友的 `2026-F` 仓库内，以 `digital/` 为正式固件基座接入本地 AD9910 数字 DPLL，并按增量方式归档本地硬件、仿真和历史成果。

**Architecture:** 保留远端控制状态机、LCD、触控、按键和 AD9910 初始化/Profile 扫描；新增 HAL 版 `dpll.c/h`，用 TIM2_CH3/CH4 捕获 X/Y 过零，经软件鉴相和 FTW/POW 控制 AD9910。只改 6 个既有代码/工程文件，其余都是新增目录。

**Tech Stack:** STM32F103VET6 HAL、Keil MDK、AD9910、LTspice、Python 模型、Git

**Spec:** `docs/superpowers/specs/2026-11-28-2026f-digital-pll-integration-design.md`

## Global Constraints

- 分支固定为 `integration/local-2026f`，不推送。
- 既有远端文件中只允许设计文档第 7 节列出的 6 个适配文件被修改。
- 不修改 `digital/core/`、`analog/`、`demand.md`、根 `README.md`。
- 不纳入 `*.raw`、编译产物、厂商整包工程、过程照片、`.bak`、`__pycache__`。
- 原 `G:\学习\电赛\elec_proj\2026F` 保持不动。
- 正式硬件引脚：AD9910 CS/SCLK/SDIO/UPDATE/RESET = PB12/PB13/PB15/PC6/PC7；X/Y 捕获 = PA2/PA3 TIM2_CH3/CH4。
- AD9910 Profile 使用初始化时扫描到的活动 Profile，不硬编码 Profile 0。
- 系统时钟使用 `ad9910_sysclk_hz()` 返回值，不硬编码 1GHz。
- 本阶段不实现要求 5 的摄像头和视觉闭环。

---

### Task 1: AD9910 引脚迁移与快速 Profile 写入

**Files:**
- Modify: `digital/firmware/ad9910.c`
- Modify: `digital/firmware/ad9910.h`

**Interfaces:**
- Consumes: 现有 `ad9910_init()`、`ad9910_ready()`、`dds.profile_register`
- Produces:
  - `bool ad9910_write_profile_fast(uint16_t asf, uint16_t pow, uint32_t ftw);`

- [ ] **Step 1: 改引脚宏与端口访问**

将文件顶部固定 GPIOA 的五个宏替换为：

```c
#define DDS_CS_PORT    GPIOB
#define DDS_CS_PIN     GPIO_PIN_12
#define DDS_SCLK_PORT  GPIOB
#define DDS_SCLK_PIN   GPIO_PIN_13
#define DDS_SDIO_PORT  GPIOB
#define DDS_SDIO_PIN   GPIO_PIN_15
#define DDS_UPDATE_PORT GPIOC
#define DDS_UPDATE_PIN GPIO_PIN_6
#define DDS_RESET_PORT GPIOC
#define DDS_RESET_PIN  GPIO_PIN_7
```

所有 `GPIOA->BSRR/BRR/IDR/CRL` 操作改为对应端口宏。`sdio_set_output()` 操作 `GPIOB->CRH` 的 bit 28–31（PB15），输出模式写 `0x2`，浮空输入写 `0x4`。

`gpio_init()` 必须使能 GPIOB 和 GPIOC 时钟，CS 默认高，其余控制脚默认低。

- [ ] **Step 2: 增加无回读快速 Profile 写入**

在 `ad9910.c` 加入：

```c
static void write_profile_now(uint16_t asf, uint16_t pow, uint32_t ftw) {
    ad9910_profile p = {ftw, pow, asf};
    uint8_t payload[8];
    if (!ad9910_ready()) return;
    encode_profile(payload, &p);
    register_write(dds.profile_register, payload, sizeof(payload));
    update();
    dds.profile = p;
}

bool ad9910_write_profile_fast(uint16_t asf, uint16_t pow, uint32_t ftw) {
    if (!ad9910_ready()) return false;
    write_profile_now(asf, pow, ftw);
    return true;
}
```

- [ ] **Step 3: 更新头文件与接口注释**

在 `ad9910.h` 声明快速写入函数，并把接线注释改为：

```text
STM32: PB12=nCS, PB13=SCLK, PB15=bidirectional SDIO,
       PC6=I/O_UPDATE, PC7=MASTER_RESET
```

- [ ] **Step 4: 编译验证**

Run:

```bash
"D:/Programming/Keil_v5/UV4/UV4.exe" -b "./2026-F/digital/MDK-ARM/ec_f103_hal.uvprojx" -t F103_Guide_HAL -o "./2026-F/digital/build/keil_ad9910.log"
```

Expected: 日志含 `0 Error(s)`。本任务不调用新 API。

- [ ] **Step 5: 提交**

```bash
git add digital/firmware/ad9910.c digital/firmware/ad9910.h
git commit -m "feat(AD9910): 迁移控制引脚并增加快速 Profile 写入"
```

---

### Task 2: 新增数字 DPLL 模块

**Files:**
- Create: `digital/firmware/dpll.h`
- Create: `digital/firmware/dpll.c`
- Modify: `digital/tools/setup_project.py`
- Modify: `digital/MDK-ARM/ec_f103_hal.uvprojx`

**Interfaces:**
- Consumes:
  - `ad9910_sysclk_hz()`
  - `ad9910_write_profile_fast(uint16_t asf, uint16_t pow, uint32_t ftw)`
  - HAL tick `HAL_GetTick()`
- Produces:
  - `void dpll_init(uint32_t timer_hz, uint32_t sysclk_hz);`
  - `void dpll_set_mode(dpll_mode mode);`
  - `void dpll_set_amplitude(uint8_t amplitude_div);`
  - `void dpll_on_capture(uint32_t ccr_x, uint32_t ccr_y);`
  - `void dpll_task(uint32_t now_ms);`
  - `void dpll_get_sample(dpll_sample *out);`
  - enum `DPLL_OFF / DPLL_DIRECT / DPLL_CIRCLE / DPLL_INFINITY`

- [ ] **Step 1: 写头文件**

`dpll.h` 至少包含：

```c
typedef enum {
    DPLL_OFF = 0,
    DPLL_DIRECT = 1,
    DPLL_CIRCLE = 2,
    DPLL_INFINITY = 3
} dpll_mode;

typedef struct {
    uint32_t reference_millihz;
    uint32_t timestamp_ms;
    int32_t phase_error_mdeg;
    uint32_t ftw;
    uint16_t pow_word;
    uint16_t asf;
    uint8_t n;
    uint8_t signal_ok;
    uint8_t locked;
} dpll_sample;
```

- [ ] **Step 2: 移植算法**

从 `2026F/firmware_refbase/App/Src/dpll.c` 移植以下部分：

- X 周期：`period = ccr_x - last_ccr_x`，拒绝 `<20` 或 `>3600000` ticks。
- `f_ref = 0.2*f_raw + 0.8*f_ref`。
- 相位：`delay = (ccr_y - ccr_x) mod (period/N)`。
- `e = wrap180(delay*360/T_dds - target_deg)`。
- 一阶滤波：`e_filt += 0.5f*(e-e_filt)`。
- 死区 0.3°，`pow_deg += 0.35f*e_filt`。
- `FTW = round(N*f_ref*2^32/fsys)`。
- 10kHz 更新抽取：`decim = max(1, ceil(f_ref/10000))`。
- 锁定：`|e_filt|<1°` 持续 200ms；50ms 无捕获判丢信号。

适配：

```c
static uint32_t target_ftw(void) {
    if (g.fsys == 0u) return 0u;
    double v = (double)g.f_ref * (double)g.n * 4294967296.0 / (double)g.fsys;
    if (v <= 0.0) return 0u;
    if (v >= 4294967040.0) return 4294967040u;
    return (uint32_t)(v + 0.5);
}
```

捕获中断只算参数并置 `pending_write=1`；`dpll_task()` 负责调用
`ad9910_write_profile_fast(g.asf, g.pow_word, g.ftw)`。`fsys==0` 时
不得写 DDS。

- [ ] **Step 3: 幅度四档与模式映射**

```c
static uint16_t asf_for_div(uint8_t div) {
    if (div < 2u) div = 2u;
    if (div > 8u) div = 8u;
    return (uint16_t)(((uint32_t)AD9910_FULL_SCALE_ASF * div + 4u) / 8u);
}
```

`DPLL_CIRCLE` 使用 `n=1,target=90°`；`DPLL_INFINITY` 使用 `n=2,target=0°`；
`DPLL_DIRECT/DPLL_OFF` 禁止相位环写入，但仍测量 `f_ref`。

- [ ] **Step 4: 加入构建系统**

`digital/tools/setup_project.py` 的 `APP_SOURCES` 增加：

```python
"firmware/dpll.c",
```

在 `digital/MDK-ARM/ec_f103_hal.uvprojx` 的 Application 文件组加入
`..\\firmware\\dpll.c`。若 Keil 工程由脚本重新生成，先运行
`python tools/setup_project.py`，再核对该项仍存在。

- [ ] **Step 5: 编译验证**

Run: 同 Task 1 的 Keil 命令。
Expected: `0 Error(s)`；`dpll.c` 已被编译。

- [ ] **Step 6: 提交**

```bash
git add digital/firmware/dpll.c digital/firmware/dpll.h digital/tools/setup_project.py digital/MDK-ARM/ec_f103_hal.uvprojx
git commit -m "feat(DPLL): 新增 HAL 版数字锁相环模块"
```

---

### Task 3: 接入 TIM2 捕获与正式控制流

**Files:**
- Modify: `digital/firmware/board_config.h`
- Modify: `digital/firmware/board_port.c`

**Interfaces:**
- Consumes: Task 2 的 `dpll_*` 接口
- Produces: `board_pll_locked()` 返回 DPLL 锁定；`wired_millihz` 来自 DPLL 快照

**关键约束:** `board_port.c` 中旧的 `#if EC_ANALOG_CONTROL_AVAILABLE`
模拟板执行器块及其 `#else` 弱符号必须整块移除，改为本节给出的强符号
DPLL 实现；否则会与新的 `board_analog_apply()` 重定义。

- [ ] **Step 1: 更新引脚配置**

`board_config.h` 增加：

```c
#define EC_DPLL_TIMER_HZ 72000000u
#define EC_DPLL_X_PORT GPIOA
#define EC_DPLL_X_PIN GPIO_PIN_2   /* TIM2_CH3 */
#define EC_DPLL_Y_PORT GPIOA
#define EC_DPLL_Y_PIN GPIO_PIN_3   /* TIM2_CH4 */
```

保留原 `EC_CAPTURE_PIN` 仅作旧 TIM3 调试支路；正式 UI 频率改用 DPLL。

- [ ] **Step 2: 初始化 TIM2**

在 `board_port.c` 增加静态 `TIM_HandleTypeDef dpll_timer`，实现
`dpll_capture_init()`：

- 使能 TIM2、GPIOA 时钟。
- PA2/PA3 配置为输入浮空。
- TIM2 Prescaler=2（72 MHz / 3 = 24 MHz）、CounterMode=UP、Period=0xFFFF。
- CH3/CH4 都是上升沿、DirectTI、无滤波。
- CH3 开捕获中断，CH4 只捕获不中断。
- NVIC 优先级 0，启动 CH3 IT 与 CH4 捕获。

`board_init()` 顺序：

```c
(void)ad9910_init(AD9910_DEFAULT_REFCLK_HZ, AD9910_DEFAULT_MULTIPLIER);
dpll_init(EC_DPLL_TIMER_HZ, ad9910_sysclk_hz());
dpll_capture_init();
... 原有 capture_init();
```

- [ ] **Step 3: 捕获回调**

`HAL_TIM_IC_CaptureCallback` 增加：

```c
if (handle->Instance == TIM2 && handle->Channel == HAL_TIM_ACTIVE_CHANNEL_3) {
    dpll_on_capture(HAL_TIM_ReadCapturedValue(handle, TIM_CHANNEL_3),
                    HAL_TIM_ReadCapturedValue(handle, TIM_CHANNEL_4));
}
```

保留 TIM3 原有分支。

- [ ] **Step 4: 替换模拟板执行器**

删除 `EC_ANALOG_CONTROL_AVAILABLE` 条件块对正式流程的作用，保留宏但不启用，
并实现强符号：

```c
bool board_analog_apply(const ec_output *output) {
    static dpll_mode active_mode = DPLL_OFF;
    static uint8_t active_div;
    dpll_mode mode;

    if (controls.page == LCD_DDS) {
        dpll_set_mode(DPLL_OFF);
        active_mode = DPLL_OFF;
        return true;
    }
    if (!output->enabled || output->route == EC_OUTPUT_PROBE ||
        output->route == EC_OUTPUT_OFF) {
        if (active_mode != DPLL_OFF) {
            dpll_set_mode(DPLL_OFF);
            active_mode = DPLL_OFF;
        }
        return ad9910_ready() ? ad9910_mute() : true;
    }
    if (output->shape == EC_DIRECT && output->route == EC_OUTPUT_WIRED) {
        if (active_mode != DPLL_DIRECT) {
            dpll_set_mode(DPLL_DIRECT);
            active_mode = DPLL_DIRECT;
        }
        return ad9910_ready() ? ad9910_mute() : true;
    }
    if (!ad9910_ready()) return false;

    mode = output->shape == EC_CIRCLE ? DPLL_CIRCLE : DPLL_INFINITY;
    if (mode != active_mode) {
        dpll_set_mode(mode);
        active_mode = mode;
    }
    if (output->amplitude_div != active_div) {
        dpll_set_amplitude(output->amplitude_div);
        active_div = output->amplitude_div;
    }
    return true;
}
```

禁止在 `controls.page == LCD_DDS` 时静音，否则会覆盖 DDS 调试输出。
还必须修改旧 `apply_output()`：在 `page != LCD_DDS` 时，只在
`route == EC_OUTPUT_OFF/PROBE` 调用 `ad9910_mute()`；WIRED 路线交给
`board_analog_apply()`，否则每轮轮询都会把正在运行的 DPLL 静音。

- [ ] **Step 5: 锁定、测频与快照**

```c
bool board_pll_locked(void) {
    dpll_sample s;
    dpll_get_sample(&s);
    return s.signal_ok && s.locked;
}
```

`board_capabilities()` 返回：

```c
return (ec_capabilities){true, ad9910_ready(), EC_CALIBRATED_VISION_AVAILABLE};
```

`board_poll()` 中：

- 每轮调用 `dpll_task(now_ms)`。
- `wired_millihz`、`wired_timestamp_ms`、`wired_frequency_valid` 改取
  `dpll_get_sample()`。
- UART 报告中的 `freq_mHz` 使用 DPLL 快照。
- 原 `capture_poll`、TIM3、`meter` 可以保留，但不再作为正式测频来源。

- [ ] **Step 6: 编译与主机控制测试**

Keil：

```bash
"D:/Programming/Keil_v5/UV4/UV4.exe" -b "./2026-F/digital/MDK-ARM/ec_f103_hal.uvprojx" -t F103_Guide_HAL -o "./2026-F/digital/build/keil_dpll.log"
```

Expected: `0 Error(s)`。

主机测试用本机 Visual Studio 2019 的 `cl.exe` 编译现有
`core/ec_control.c + tests/test_control.c`，不修改测试源。若 `cl.exe`
路径或运行环境不可用，记录具体失败原因，不宣称测试通过。

- [ ] **Step 7: 提交**

```bash
git add digital/firmware/board_config.h digital/firmware/board_port.c
git commit -m "feat(DPLL): 接入 TIM2 捕获与正式控制执行器"
```

---

### Task 4: 新增硬件、参考固件与历史归档

**Files:**
- Create: `PROJECT_STATUS.md`
- Create: `digital/DPLL接入.md`
- Create: `hardware/**`
- Create: `ad9910-dpll/**`
- Create: `archive/**`

**Interfaces:**
- Consumes: 本地 `2026F` 资产
- Produces: 可追溯的源文件、关键结果和统一状态说明

- [ ] **Step 1: 写统一状态文件**

`PROJECT_STATUS.md` 必须写明：

- 当前正式方案为 AD9910 数字 DPLL。
- 正式固件位于 `digital/`。
- `analog/` 为对照路线。
- `ad9910-dpll/` 保存参考固件、仿真和结果。
- 要求 5 视觉部分未实现。
- 同步日期与分支。

- [ ] **Step 2: 复制硬件资产**

从 `2026F/sim/ltspice/three_board/` 复制：

- `*.asc`、`*.asy`、`*.lib`、`README.md`
- 不复制 `.raw/.net/.log/.db/.op.raw`

从 `2026F/sim/results/three_board/` 只复制：

- `x_board.png`、`y_board.png`、`power_board.png`、`system.png`
- 对应 PDF（若存在）
- `system_metrics.json`

从 `2026F/docs/三板工程/设计与仿真.md` 复制到 `hardware/three-board/`。

STM32 板符号、AD9910 模块符号、接线、pinmap、BOM 按设计第 3 节目录放入
`hardware/`，只保留最终版制造脚本和最终图。

- [ ] **Step 3: 复制 AD9910 DPLL 参考资产**

- 固件：`firmware_refbase` 只复制 `App/Inc`、`App/Src`、`User`、
  `Project`、必要 `Libraries`；排除 `Output/Listing/Objects/*.bak`。
- bring-up：`firmware_dds_demo` 同样只复制可构建源码和工程，排除 Output。
- 仿真：复制 `req1_real_chain`、`req2_dds`、`three_board` 相关源；不复制
  `req2_pll_chip` 的 raw。
- 结果：只复制文档引用的 PNG 和 `*metrics*.json`。
- 文档：复制 `docs/仿真教程/00–05`、`docs/固件设计_基础部分.md`、
  `docs/器件表.md`。
- Python：复制 DPLL 模型和生成/测量脚本，去掉 `__pycache__`。

- [ ] **Step 4: 历史归档**

- `archive/4046-fallback/`：复制 `req2_pll_chip` 的 `.asc/.cir/.asy/.lib`
  和 `器件表_4046_fallback_2026-10-29.md`。
- `archive/history/`：复制旧 `README.md`、`工作计划.md`、`ref_pII/`。
- 不复制任何 `*.raw`。

- [ ] **Step 5: 链接与体积检查**

Run:

```bash
find hardware ad9910-dpll archive -type f | wc -l
du -sh hardware ad9910-dpll archive
grep -R "file:///G:" hardware ad9910-dpll archive PROJECT_STATUS.md digital/DPLL接入.md || true
```

Expected: 总体约 30MB；无本机绝对链接；无 `.raw`。

- [ ] **Step 6: 提交**

```bash
git add PROJECT_STATUS.md digital/DPLL接入.md hardware ad9910-dpll archive
git commit -m "feat(资料): 并入三板、AD9910-DPLL 与历史成果"
```

---

### Task 5: 完整校验与收尾

**Files:**
- Verify only

- [ ] **Step 1: 检查修改面**

Run:

```bash
git diff --name-status main...HEAD
```

Expected:
- 仅 `A` 新增；
- 既有文件只允许 `M`：
  - `digital/firmware/ad9910.c`
  - `digital/firmware/ad9910.h`
  - `digital/firmware/board_config.h`
  - `digital/firmware/board_port.c`
  - `digital/tools/setup_project.py`
  - `digital/MDK-ARM/ec_f103_hal.uvprojx`
- 无 `D`。

- [ ] **Step 2: 检查大文件**

Run:

```bash
find . -path ./.git -prune -o -type f -size +15M -print
```

Expected: 只允许远端原有的 CMSIS 数学库；不得出现新增 raw 或编译目录。

- [ ] **Step 3: 最终 Keil 构建**

Run 同 Task 3 的 Keil 命令，Expected `0 Error(s)`。

- [ ] **Step 4: 主机测试**

用 VS2019 Developer Command Prompt 运行现有两组测试，记录输出。
若环境不可用，记录阻塞，不声称通过。

- [ ] **Step 5: 输出摘要**

列出：

- 分支和设计记录加 4 个实施提交；
- 6 个修改文件；
- 新增目录与体积；
- Keil/主机测试结果；
- 未验证项：实物 DPLL 锁定、AD9910 实际频幅、摄像头/要求 5；
- 未 push。

不执行 `git push`。