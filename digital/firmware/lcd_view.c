#include "lcd_view.h"
#include "lcd_dashboard.h"
#include "lcd_panel.h"
#include "touch.h"
#include <stdio.h>
#include <string.h>

enum {
    COLOR_BACKGROUND = 0x0884, COLOR_CARD = 0x1128, COLOR_HEADER = 0x19ec,
    COLOR_GRID = 0x29ab, COLOR_AXIS = 0x448e, COLOR_WHITE = 0xffff,
    COLOR_MUTED = 0x9e37, COLOR_ACCENT = 0x67fb,
};

/* Each entry is a row of five visible pixels. The sixth column is spacing. */
static const uint8_t font[][7] = {
    {14,17,19,21,25,17,14}, {4,12,4,4,4,4,14}, {14,17,1,2,4,8,31},
    {30,1,1,14,1,1,30}, {2,6,10,18,31,2,2}, {31,16,16,30,1,1,30},
    {14,16,16,30,17,17,14}, {31,1,2,4,8,8,8}, {14,17,17,14,17,17,14},
    {14,17,17,15,1,1,14},
    {14,17,17,31,17,17,17}, {30,17,17,30,17,17,30}, {14,17,16,16,16,17,14},
    {30,17,17,17,17,17,30}, {31,16,16,30,16,16,31}, {31,16,16,30,16,16,16},
    {14,17,16,23,17,17,15}, {17,17,17,31,17,17,17}, {14,4,4,4,4,4,14},
    {7,2,2,2,18,18,12}, {17,18,20,24,20,18,17}, {16,16,16,16,16,16,31},
    {17,27,21,21,17,17,17}, {17,25,21,19,17,17,17}, {14,17,17,17,17,17,14},
    {30,17,17,30,16,16,16}, {14,17,17,17,21,18,13}, {30,17,17,30,20,18,17},
    {15,16,16,14,1,1,30}, {31,4,4,4,4,4,4}, {17,17,17,17,17,17,14},
    {17,17,17,17,17,10,4}, {17,17,17,21,21,21,10}, {17,17,10,4,10,17,17},
    {17,17,10,4,4,4,4}, {31,1,2,4,8,16,31},
    {0,0,0,31,0,0,0}, {1,1,2,4,8,16,16}, {0,0,0,0,0,12,12}
};

static const char *const shape_names[] = {"LINE", "CIRCLE", "INFINITY"};
static const char *const shape_rules[] = {"1X / IN PHASE", "1X / 90 DEG", "2X / SYMMETRIC"};
static const uint16_t band_ends[] = {65, 148, 224, 268, LCD_PANEL_HEIGHT};
enum { BAND_COUNT = sizeof(band_ends) / sizeof(band_ends[0]) };

typedef struct {
    unsigned x, y, width, height;
    const char *label;
    lcd_action action;
} lcd_button;

static const lcd_button page_buttons[] = {
    {8, 40, 72, 23, "WIRED", LCD_ACTION_WIRED},
    {84, 40, 72, 23, "AUTO", LCD_ACTION_AUTO},
    {160, 40, 72, 23, "DDS", LCD_ACTION_DDS},
};
static const lcd_button control_buttons[] = {
    {8, 231, 72, 34, "LINE", LCD_ACTION_LINE},
    {84, 231, 72, 34, "CIRCLE", LCD_ACTION_CIRCLE},
    {160, 231, 72, 34, "INF", LCD_ACTION_INFINITY},
    {8, 273, 35, 42, "2", LCD_ACTION_AMP_2},
    {47, 273, 35, 42, "4", LCD_ACTION_AMP_4},
    {86, 273, 35, 42, "6", LCD_ACTION_AMP_6},
    {125, 273, 35, 42, "8", LCD_ACTION_AMP_8},
    {164, 273, 68, 42, "STOP", LCD_ACTION_STOP},
};
static const lcd_button dds_buttons[] = {
    {8, 178, 108, 40, "10 KHZ", LCD_ACTION_DDS_10},
    {124, 178, 108, 40, "20 KHZ", LCD_ACTION_DDS_20},
    {8, 232, 108, 40, "MUTE", LCD_ACTION_STOP},
    {124, 232, 108, 40, "CAL TOUCH", LCD_ACTION_CAL},
};

static lcd_dashboard current;
static lcd_controls current_controls;
static uint16_t row_pixels[LCD_PANEL_WIDTH];
static uint32_t last_refresh_ms;
static unsigned row = LCD_PANEL_HEIGHT;
static unsigned band;
static unsigned dirty;
static uint16_t panel_id;
static bool ready;
static bool first_frame = true;

static uint8_t glyph_row(char ch, unsigned index)
{
    if (ch >= '0' && ch <= '9') return font[ch - '0'][index];
    if (ch >= 'A' && ch <= 'Z') return font[10 + ch - 'A'][index];
    if (ch == '-') return font[36][index];
    if (ch == '/') return font[37][index];
    if (ch == '.') return font[38][index];
    return 0;
}

static void span(unsigned from, unsigned to, uint16_t color)
{
    for (unsigned x = from; x < to; ++x) row_pixels[x] = color;
}

static void text_at(unsigned x, unsigned top, unsigned scale, uint16_t color, const char *label)
{
    if (row < top || row - top >= 7u * scale) return;
    const unsigned glyph_y = (row - top) / scale;
    for (; *label && x + 5u * scale <= LCD_PANEL_WIDTH; ++label, x += 6u * scale) {
        const uint8_t bits = glyph_row(*label, glyph_y);
        for (unsigned col = 0; col < 5; ++col) {
            if (bits & (16u >> col)) span(x + col * scale, x + (col + 1u) * scale, color);
        }
    }
}

static void render_buttons(const lcd_button *buttons, unsigned count, lcd_action active)
{
    for (unsigned i = 0; i < count; ++i) {
        const lcd_button *button = &buttons[i];
        if (row < button->y || row >= button->y + button->height) continue;
        bool selected = button->action == active;
        span(button->x, button->x + button->width, selected ? COLOR_ACCENT : COLOR_HEADER);
        unsigned len = (unsigned)strlen(button->label);
        unsigned scale = button->height >= 34 && len * 12u < button->width ? 2u : 1u;
        text_at(button->x + (button->width - len * 6u * scale) / 2u,
                button->y + (button->height - 7u * scale) / 2u, scale,
                selected ? COLOR_BACKGROUND : COLOR_WHITE, button->label);
    }
}

static lcd_action button_hit(const lcd_button *buttons, unsigned count, unsigned x, unsigned y)
{
    for (unsigned i = 0; i < count; ++i) {
        const lcd_button *b = &buttons[i];
        if (x >= b->x && x < b->x + b->width && y >= b->y && y < b->y + b->height)
            return b->action;
    }
    return LCD_ACTION_NONE;
}

#define BUTTON_COUNT(array) (sizeof(array) / sizeof((array)[0]))

lcd_action lcd_view_action(lcd_page page, unsigned x, unsigned y)
{
    if (page == LCD_CAL) return LCD_ACTION_NONE;
    lcd_action tab = button_hit(page_buttons, BUTTON_COUNT(page_buttons), x, y);
    if (tab != LCD_ACTION_NONE) return tab;
    if (page == LCD_DDS) {
        lcd_action dds = button_hit(dds_buttons, BUTTON_COUNT(dds_buttons), x, y);
        if (dds != LCD_ACTION_NONE) return dds;
        return button_hit(control_buttons + 3, 4, x, y);
    }
    return button_hit(control_buttons, BUTTON_COUNT(control_buttons), x, y);
}

static int magnitude(int x)
{
    return x < 0 ? -x : x;
}

static bool target_trace(ec_shape shape, int x, int y)
{
    enum { R = 32, R2 = R * R };
    if (magnitude(x) > R + 1 || magnitude(y) > R + 1) return false;
    if (shape == EC_DIRECT) return magnitude(y - x) <= 1;
    if (shape == EC_CIRCLE) return magnitude(x * x + y * y - R2) <= R;

    /* y² = 4 x² (1 - x²/R²), with a one-pixel tolerance near the curve. */
    const int x2 = x * x;
    const int value = y * y * R2 - 4 * x2 * (R2 - x2);
    const int slope = magnitude(2 * y * R2) + magnitude(8 * x * (2 * x2 - R2));
    return magnitude(value) <= slope / 2 + 900;
}

static void render_target(void)
{
    if (row >= 68u && row < 146u) {
        const int y = 107 - (int)row;
        for (int x = -40; x <= 40; ++x) {
            uint16_t color = COLOR_BACKGROUND;
            if (x % 10 == 0 || y % 10 == 0) color = COLOR_GRID;
            if (x == 0 || y == 0) color = COLOR_AXIS;
            if (target_trace(current.shape, x, y)) color = COLOR_ACCENT;
            row_pixels[52 + x] = color;
        }
    }
    text_at(107, 66, 1, COLOR_MUTED, "TARGET");
    text_at(107, 82, 2, COLOR_WHITE, shape_names[current.shape]);
    text_at(107, 106, 1, COLOR_MUTED, shape_rules[current.shape]);
    text_at(107, 125, 1, COLOR_ACCENT, current.mode);
}

static void render_calibration(void)
{
    unsigned x = current_controls.calibration_step == 1u ? TOUCH_CAL_RIGHT : TOUCH_CAL_LEFT;
    unsigned y = current_controls.calibration_step == 2u ? TOUCH_CAL_BOTTOM : TOUCH_CAL_TOP;
    if (row == y) span(x - 10u, x + 11u, COLOR_ACCENT);
    else if (row >= y - 10u && row <= y + 10u) span(x, x + 1u, COLOR_ACCENT);
    text_at(12, 14, 2, COLOR_WHITE, "TOUCH CALIBRATION");
    text_at(12, 41, 1, COLOR_MUTED, "TAP CROSS AND RELEASE");
    text_at(12, 304, 1, COLOR_MUTED, "SERIAL S TO CANCEL");
}

static void render_dds(void)
{
    uint32_t frequency = current_controls.dds_frequency_millihz;
    text_at(12, 79, 2, COLOR_WHITE, "AD9910 BENCH");
    text_at(12, 105, 1, COLOR_MUTED, current_controls.dds_ready ? "SPI READBACK OK" : "CHECK DDS / CLOCK");
    if (row >= 123u && row < 137u) {
        char label[18];
        if (frequency) {
            (void)snprintf(label, sizeof(label), "SET %lu KHZ", (unsigned long)(frequency / 1000000u));
            text_at(12, 123, 2, COLOR_ACCENT, label);
        } else {
            text_at(12, 123, 2, COLOR_ACCENT, current_controls.dds_ready ? "MUTED" : "UNVERIFIED");
        }
    }
    text_at(12, 149, 1, COLOR_WHITE, current.fx);
    text_at(145, 149, 1, COLOR_MUTED, current.amplitude);
    lcd_action active = frequency == 10000000u ? LCD_ACTION_DDS_10 :
                        frequency == 20000000u ? LCD_ACTION_DDS_20 : LCD_ACTION_NONE;
    render_buttons(dds_buttons, BUTTON_COUNT(dds_buttons), active);
    render_buttons(control_buttons + 3, 4, LCD_ACTION_NONE);
    if (current_controls.calibration_status)
        text_at(12, 165, 1, COLOR_MUTED, current_controls.calibration_status);
}

static void render_row(void)
{
    span(0, LCD_PANEL_WIDTH, COLOR_BACKGROUND);
    if (current_controls.page == LCD_CAL) {
        render_calibration();
    } else if (band == 0) {
        text_at(12, 9, 3, COLOR_WHITE, "LISSAJOUS");
        text_at(12, 30, 1, COLOR_MUTED, current.telemetry);
        render_buttons(page_buttons, BUTTON_COUNT(page_buttons),
                       (lcd_action)(LCD_ACTION_WIRED + current_controls.page));
    } else if (current_controls.page == LCD_DDS) {
        render_dds();
    } else if (band == 1) {
        span(7, 233, COLOR_CARD);
        render_target();
    } else if (band == 2) {
        text_at(10, 154, 2, COLOR_WHITE, current.fx);
        text_at(10, 172, 2, COLOR_WHITE, current.fy);
        text_at(10, 192, 1, COLOR_WHITE, current.amplitude);
        text_at(98, 192, 1, current.status_color, current.state);
        text_at(10, 204, 1, COLOR_MUTED, current.detail);
        text_at(10, 215, 1, COLOR_MUTED, current.timing);
    } else {
        render_buttons(control_buttons, BUTTON_COUNT(control_buttons),
                       (lcd_action)(LCD_ACTION_LINE + current.shape));
    }
}

static unsigned changed_bands(const lcd_dashboard *next)
{
    unsigned mask = 0;
    if (next->shape != current.shape) mask |= (1u << 1) | (1u << 3);
    if (strcmp(next->mode, current.mode)) mask |= 1u << 1;
    if (strcmp(next->amplitude, current.amplitude) || strcmp(next->fx, current.fx) ||
        strcmp(next->fy, current.fy) || strcmp(next->state, current.state) ||
        strcmp(next->detail, current.detail) || strcmp(next->timing, current.timing)) mask |= 1u << 2;
    if (strcmp(next->telemetry, current.telemetry)) mask |= 1u;
    return mask;
}

void lcd_view_init(void)
{
    ready = lcd_panel_init();
    if (ready) panel_id = lcd_panel_read_id();
}

uint16_t lcd_view_panel_id(void)
{
    return panel_id;
}

void lcd_view_poll(const ec_app *app, const ec_inputs *input,
                   const lcd_controls *controls, uint32_t now_ms,
                   uint32_t dropped_blocks)
{
    if (!ready) return;
    if (row == LCD_PANEL_HEIGHT) {
        bool controls_changed = controls->page != current_controls.page ||
            controls->dds_frequency_millihz != current_controls.dds_frequency_millihz ||
            controls->dds_ready != current_controls.dds_ready ||
            controls->calibration_step != current_controls.calibration_step ||
            controls->calibration_status != current_controls.calibration_status;
        if (!first_frame && !controls_changed && (uint32_t)(now_ms - last_refresh_ms) < 250u) return;
        lcd_dashboard next;
        lcd_dashboard_build(&next, app, input, now_ms, dropped_blocks);
        dirty = first_frame || controls_changed ? (1u << BAND_COUNT) - 1u : changed_bands(&next);
        current = next;
        current_controls = *controls;
        last_refresh_ms = now_ms;
        first_frame = false;
        row = 0;
        band = 0;
    }
    while (band < BAND_COUNT) {
        if (row == band_ends[band] || !(dirty & (1u << band))) {
            row = band_ends[band++];
            continue;
        }
        /* Yield after one scanline so PA6 capture processing keeps running. */
        render_row();
        lcd_panel_write_row((uint16_t)row++, row_pixels);
        break;
    }
}
