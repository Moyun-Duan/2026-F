# 仿真与模型

> 本目录保存模拟前端和理想 DDS 时序仿真。正式锁相实现与软件回归见[数字锁相接入](../../digital/DPLL接入.md)，验收在三板实物上执行。

| 路径 | 内容 |
|---|---|
| `ltspice/req1_diagonal/` | 要求 1 理想对角线 |
| `ltspice/req1_real_chain/` | 真实信号链直通/DDS 路径 |
| `ltspice/req2_dds/` | AD9910 板级闭环、U5/ADG409、A2/A3/A4 |
| `python/` | 仿真生成、绘图、测量和封装脚本 |

`three-board` 的完整板级工程在 [../../hardware/three-board/](../../hardware/three-board/)。
所有 `.raw`、`.net`、`.log`、`.db` 均未纳入 Git，可从 `.asc/.cir` 重新生成。

## 阅读顺序

1. 板级拓扑：[../../hardware/three-board/设计与仿真.md](../../hardware/three-board/设计与仿真.md)
2. DPLL 参考实现：[../firmware/refbase/](../firmware/refbase/)
3. 算法模型：[../tools/dpll_model.py](../tools/dpll_model.py)
4. 正式固件：[../../digital/DPLL接入.md](../../digital/DPLL接入.md)