#ifndef EC_TOUCH_H
#define EC_TOUCH_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint16_t x, y;
    uint16_t raw_x, raw_y;
} touch_point;

/* ADC values at the indicated logical screen edges. Decreasing values
 * reverse an axis. With swap_axes, X uses raw_y and Y uses raw_x. */
typedef struct {
    uint16_t x_at_left, x_at_right;
    uint16_t y_at_top, y_at_bottom;
    bool swap_axes;
} touch_calibration;

enum {
    TOUCH_CAL_LEFT = 25,
    TOUCH_CAL_RIGHT = 215,
    TOUCH_CAL_TOP = 80,
    TOUCH_CAL_BOTTOM = 270,
    TOUCH_CAL_POINTS = 3
};

void touch_init(void);
/* Call from the main loop. Emits one event per stable press. */
bool touch_poll(uint32_t now_ms, touch_point *point);
/* Updates the runtime mapping. On reset the compiled defaults are restored. */
bool touch_set_calibration(const touch_calibration *calibration);
/* The three raw samples are the displayed targets in this order:
 * (LEFT, TOP), (RIGHT, TOP), (LEFT, BOTTOM). */
bool touch_calibrate(const touch_point samples[TOUCH_CAL_POINTS]);

#endif
