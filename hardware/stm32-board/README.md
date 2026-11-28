# STM32 指南者板级资料

- `STM32F103VET6_BOARD.asy`：LTspice 板符号，最终 850×860 布局。
- `stm32_board_columns_clean.png`：最终列式板符号预览。
- `stm32_board_pinmap*.png`：排针对照和 JP7/JP8 映射。
- `pcb_clean_trace.png`：矢量重绘的板级走线。
- `pcb_header_map_ltspice.png`：排针映射图。
- `pcb_overlay_compare.png`、`pcb_layout_overlay.png`：与原图/AD9910 连线的叠加校验。

AD9910 实际控制引脚为 PB12/PB13/PB15/PC6/PC7；X/Y 捕获为 PA2/PA3。
详见 [../../digital/DPLL接入.md](../../digital/DPLL接入.md)。