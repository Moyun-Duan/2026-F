#ifndef __BSP_XPT2046_H
#define __BSP_XPT2046_H

/* 触摸用"软件 SPI"驱动，只需要 5 个普通 GPIO，标签在 CubeMX 里设置：
 *   T_CS   -> 推挽输出   (片选)
 *   T_SCK  -> 推挽输出   (时钟)
 *   T_MOSI -> 推挽输出   (数据输出 DIN)
 *   T_MISO -> 输入       (数据输入 DOUT)
 *   T_PEN  -> 输入       (触摸中断 PENIRQ，按下时为低电平)
 * 具体引脚请对照《野火指南者原理图》，在 CubeMX 里把 User Label 取成上面这些名字。 */
#include "main.h"

typedef struct {
    uint16_t x;   /* 映射后的屏幕坐标 X (0~239) */
    uint16_t y;   /* 映射后的屏幕坐标 Y (0~319) */
} TouchPoint;

void     XPT2046_Init(void);
uint8_t  XPT2046_IsPressed(void);              /* 1=有触摸, 0=无 */
uint16_t XPT2046_ReadRawX(void);               /* 原始 AD 值(0~4095)，用于标定 */
uint16_t XPT2046_ReadRawY(void);
uint8_t  XPT2046_GetPoint(TouchPoint *p);      /* 读取并映射成屏幕坐标, 返回是否有效 */
void     XPT2046_Calibrate(void);              /* 现场精确标定：依次点两个白色十字 */
void     XPT2046_LoadOrCalibrate(void);        /* 开机调用：有存档直接用，无则标定并存 Flash */

#endif /* __BSP_XPT2046_H */
