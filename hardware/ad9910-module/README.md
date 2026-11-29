# AD9910 模块资料

- `AD9910_NWDZ.asy`：到货板符号，针名按丝印。
- `AD9910_MODULE.asy`：P2 2×13 普通版的模型符号。
- `wiring_nwdz_stm32.asc` / `.png`：早期 NWDZ 接线示意，接到实物前以丝印和正式接口表核对。
- `req2_dds.lib`：模块行为模型。
- `AD9910普通版.pdf`：模块资料。
- `AD9910_datasheet.pdf`：AD9910 数据手册。
- `05_AD9910模块Bringup_STM32例程与触摸UI.md`：到货与 bring-up 记录。

正式固件中 AD9910 控制口为 PB12/PB13/PB15/PC6/PC7，Profile 由固件上电扫描确认。
时钟配置与输出幅度必须以实物测量为准。
## 已到货的 NWDZ V1.1

实物底部 J2 为 2×8，和三板仿真中的 P2 2×13 普通版属于不同板型。使用底部 `CSB/SCLK/SDIO/UPD/RST/GND` 和 SMA `OUT+`，独立 `DC5V` 电源与指南者共地。固件读取活动 Profile，已测模块为 Profile 7。其余引脚按模块丝印与同版资料确认。 [正式接线](../../digital/接口映射.md)
