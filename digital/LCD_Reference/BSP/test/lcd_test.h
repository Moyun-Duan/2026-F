#ifndef __LCD_TEST_H
#define __LCD_TEST_H

/* 在 main() 里初始化后调用 LCD_Test() 即可完成整屏测试：
 *   1) 依次纯色刷屏（验证像素与颜色顺序）
 *   2) 画图形（矩形/线/圆，验证坐标）
 *   3) 进入触摸循环：手指按到哪就在哪画点（验证触摸与映射）
 * 该函数内部是死循环，不会返回。 */
void LCD_Test(void);

#endif /* __LCD_TEST_H */
