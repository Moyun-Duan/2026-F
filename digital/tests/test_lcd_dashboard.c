#include "lcd_dashboard.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    ec_app app;
    ec_inputs inputs = {0};
    lcd_dashboard model;
    ec_app_init(&app, (ec_capabilities){0});
    lcd_dashboard_build(&model, &app, &inputs, 1000, 0);
    assert(strcmp(model.state, "IDLE") == 0);
    assert(strcmp(model.amplitude, "Y SET 8 DIV") == 0);
    assert(strcmp(model.fx, "FX -- KHZ") == 0);
    assert(strcmp(model.fy, "FY SET -- KHZ") == 0);

    inputs.wired_frequency_valid = true;
    inputs.wired_millihz = 37600000;
    lcd_dashboard_build(&model, &app, &inputs, 1000, 0);
    assert(strcmp(model.fx, "FX 37.600 KHZ") == 0);
    assert(ec_app_set_amplitude(&app, 4));
    lcd_dashboard_build(&model, &app, &inputs, 1000, 0);
    assert(strcmp(model.amplitude, "Y SET 4 DIV") == 0);

    assert(!ec_app_start(&app, EC_INFINITY, true, 1100));
    lcd_dashboard_build(&model, &app, &inputs, 1100, 0);
    assert(model.shape == EC_INFINITY);
    assert(strcmp(model.mode, "AUTO") == 0);
    assert(strcmp(model.state, "FAULT") == 0);
    assert(strcmp(model.detail, "HW NOT READY") == 0);
    assert(strcmp(model.fx, "FX -- KHZ") == 0);
    assert(strcmp(model.fy, "FY SET -- KHZ") == 0);

    ec_app_init(&app, (ec_capabilities){true, true, true});
    assert(ec_app_start(&app, EC_CIRCLE, true, 2000));
    inputs.input_disconnected = true;
    inputs.actuator_ok = true;
    inputs.visual = (ec_visual_sample){
        .frame_id = 1, .timestamp_ms = 2100, .reference_millihz = 10000000,
        .frequency_valid = true, .geometry_valid = true, .shape = EC_CIRCLE,
        .height_mdiv = 8000, .confidence_permille = 900
    };
    ec_app_tick(&app, &inputs, 2100);
    lcd_dashboard_build(&model, &app, &inputs, 2100, 0);
    assert(strcmp(model.fx, "FX 10.000 KHZ") == 0);
    assert(strcmp(model.fy, "FY SET 10.000 KHZ") == 0);
    assert(strcmp(model.state, "AUTO VERIFY") == 0);
    assert(strcmp(model.timing, "ACQ 0.1/10 S") == 0);
    ec_app_tick(&app, &inputs, 2400);
    lcd_dashboard_build(&model, &app, &inputs, 2400, 0);
    assert(strcmp(model.fx, "FX -- KHZ") == 0);
    puts("PASS LCD dashboard frequency provenance and fault labels");
    return 0;
}
