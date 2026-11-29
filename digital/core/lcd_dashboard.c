#include "lcd_dashboard.h"
#include <stdio.h>
#include <string.h>

static void frequency(char *out, size_t size, const char *label, uint32_t millihz)
{
    if (millihz == 0) {
        (void)snprintf(out, size, "%s -- KHZ", label);
        return;
    }
    /* Report to 1 Hz on-screen; the UART retains the value in mHz. */
    uint32_t hz = (millihz + 500u) / 1000u;
    (void)snprintf(out, size, "%s %lu.%03lu KHZ", label,
                   (unsigned long)(hz / 1000u), (unsigned long)(hz % 1000u));
}

void lcd_dashboard_build(lcd_dashboard *dashboard, const ec_app *app,
                         const ec_inputs *input, uint32_t now_ms, uint32_t dropped_blocks)
{
    static const char *const states[] = {
        "IDLE", "WIRED WAIT", "WIRED RUN", "AUTO ACQUIRE",
        "AUTO VERIFY", "AUTO HOLD", "FAULT"
    };
    static const char *const faults[] = {
        "", "HW NOT READY", "INPUT STILL CONNECTED", "ACQUIRE TIMEOUT", "OUTPUT DRIVER ERROR"
    };
    uint32_t fx = 0;
    bool output_active = app->output.enabled;
    memset(dashboard, 0, sizeof(*dashboard));
    dashboard->shape = app->output.shape;
    strcpy(dashboard->mode, app->state == EC_OFF ? "STANDBY" : (app->automatic ? "AUTO" : "WIRED"));
    strcpy(dashboard->state, states[app->state]);
    dashboard->status_color = 0x7dff;
    (void)snprintf(dashboard->amplitude, sizeof(dashboard->amplitude), "Y SET %u DIV",
                   (unsigned)app->output.amplitude_div);

    if (app->automatic) {
        if (output_active && app->output.route == EC_OUTPUT_INDEPENDENT) {
            fx = app->output.reference_millihz;
        }
    } else if (input->wired_frequency_valid) {
        fx = input->wired_millihz;
    }
    frequency(dashboard->fx, sizeof(dashboard->fx), "FX", fx);
    frequency(dashboard->fy, sizeof(dashboard->fy), "FY SET",
              output_active ? app->output.output_millihz : 0u);

    switch (app->state) {
    case EC_OFF:
        strcpy(dashboard->detail, fx ? "WIRED INPUT DETECTED" : "WAITING FOR INPUT");
        break;
    case EC_WIRED_WAIT:
        strcpy(dashboard->detail, fx ? "WAITING FOR DPLL LOCK" : "WAITING FOR INPUT");
        dashboard->status_color = 0xff26;
        break;
    case EC_WIRED_RUN:
        strcpy(dashboard->detail, app->output.shape == EC_DIRECT ? "DIRECT OUTPUT" : "DPLL LOCKED");
        dashboard->status_color = 0x67f0;
        break;
    case EC_AUTO_ACQUIRE:
    case EC_AUTO_VERIFY: {
        uint32_t tenths = (now_ms - app->acquisition_start_ms) / 100u;
        if (tenths > 100u) tenths = 100u;
        strcpy(dashboard->detail, app->state == EC_AUTO_ACQUIRE ? "SEARCHING SCREEN" : "CHECKING SHAPE");
        (void)snprintf(dashboard->timing, sizeof(dashboard->timing), "ACQ %lu.%lu/10 S",
                       (unsigned long)(tenths / 10u), (unsigned long)(tenths % 10u));
        dashboard->status_color = 0xff26;
        break;
    }
    case EC_AUTO_HOLD: {
        uint32_t tenths = (now_ms - app->hold_start_ms) / 100u;
        if (tenths > 50u) tenths = 50u;
        strcpy(dashboard->detail, "GRAPH IN TOLERANCE");
        if (app->hold_qualified) {
            strcpy(dashboard->timing, "HOLD 5 S OK");
        } else {
            (void)snprintf(dashboard->timing, sizeof(dashboard->timing), "HOLD %lu.%lu/5 S",
                           (unsigned long)(tenths / 10u), (unsigned long)(tenths % 10u));
        }
        dashboard->status_color = 0x67f0;
        break;
    }
    case EC_FAULT:
        strcpy(dashboard->detail, faults[app->fault]);
        dashboard->status_color = 0xfcf0;
        break;
    }
    if (dashboard->timing[0] == '\0') {
        strcpy(dashboard->timing, app->automatic ? "AUTO LIMITS 10 S / 5 S" : "X INPUT 1-100 KHZ");
    }
    (void)snprintf(dashboard->telemetry, sizeof(dashboard->telemetry), "UP %lu S / DMA DROP %lu",
                   (unsigned long)(now_ms / 1000u), (unsigned long)dropped_blocks);
}
