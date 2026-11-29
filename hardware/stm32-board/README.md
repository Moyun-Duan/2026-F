# STM32 指南者板级资料

- `STM32F103VET6_BOARD.asy`：LTspice 板符号，最终 850×860 布局。
- `stm32_board_columns_clean.png`：最终列式板符号预览。
- `stm32_board_pinmap*.png`：排针对照和 JP7/JP8 映射。
- `pcb_clean_trace.png`：矢量重绘的板级走线。
- `pcb_header_map_ltspice.png`：排针映射图。
- `pcb_overlay_compare.png`、`pcb_layout_overlay.png`：与原图/AD9910 连线的叠加校验。

AD9910 正式接口为 JP3-1/2/4/5/6 上的 PB12/PB13/PB15/PC6/PC7。X/Y 捕获为 JP5-5/7 的 PA2/PA3。另有 JP4-1 的 PA4 控制通路、JP4-8 的 PC4 读取断开触点和 JP5-1 的 PB6 作为第三键。PB12/13/15、PC6/7、PA2/3 同时引至板上摄像头座。PC4 还接相机 C_WRST、NRF CE 和 J9-1。正式装配保持 CAMERA、NRF 插座空置，J9 不短接。 [排针映射](../../digital/接口映射.md) · [数字锁相接入](../../digital/DPLL接入.md)
