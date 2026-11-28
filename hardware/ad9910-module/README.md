# AD9910 普通版模块资料

- `AD9910_NWDZ.asy`：到货板符号，针名按丝印。
- `AD9910_MODULE.asy`：整体模块符号。
- `wiring_nwdz_stm32.asc` / `.png`：模块与指南者的接线。
- `req2_dds.lib`：模块行为模型。
- `AD9910普通版.pdf`：模块资料。
- `AD9910_datasheet.pdf`：AD9910 数据手册。
- `05_AD9910模块Bringup_STM32例程与触摸UI.md`：到货与 bring-up 记录。

正式固件中 AD9910 控制口为 PB12/PB13/PB15/PC6/PC7，Profile 由固件上电扫描确认。
时钟配置与输出幅度必须以实物测量为准。