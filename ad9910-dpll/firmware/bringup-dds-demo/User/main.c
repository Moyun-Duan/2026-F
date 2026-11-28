#include "stm32f10x.h"
#include "lcd.h"
#include "app.h"

int main(void)
{
    lcd_init();       /* 先把屏点亮，DDS 出问题也能看到界面 */
    app_hw_init();
    app_init();
    for (;;) {
        app_task();
    }
}
