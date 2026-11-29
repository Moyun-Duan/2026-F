#include "ec_control.h"
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); exit(1); } } while (0)
static unsigned checks;
static void passed(const char *name) { ++checks; printf("PASS %s\n",name); }

static ec_app all_features(void) {
    ec_app app;
    ec_capabilities caps={true,true,true};
    ec_app_init(&app,caps);
    return app;
}
static ec_inputs good_visual(ec_shape shape, uint32_t now, uint32_t frame) {
    ec_inputs in={0};
    in.actuator_ok=true; in.input_disconnected=true;
    in.visual.timestamp_ms=now; in.visual.frame_id=frame;
    in.visual.reference_millihz=37600000u;
    in.visual.frequency_valid=true; in.visual.geometry_valid=true;
    in.visual.shape=shape; in.visual.height_mdiv=8000;
    in.visual.confidence_permille=950;
    return in;
}

static void test_buttons(void) {
    ec_button key={0};
    CHECK(!ec_button_step(&key,true,0));
    CHECK(!ec_button_step(&key,false,5));
    CHECK(!ec_button_step(&key,true,12));
    CHECK(!ec_button_step(&key,true,36));
    CHECK(ec_button_step(&key,true,37));
    CHECK(!ec_button_step(&key,true,1000));
    CHECK(!ec_button_step(&key,false,1001));
    CHECK(!ec_button_step(&key,false,1026));
    CHECK(!ec_button_step(&key,true,1100));
    CHECK(ec_button_step(&key,true,1125));
    key=(ec_button){0};
    CHECK(!ec_button_step(&key,true,UINT32_MAX-10u));
    CHECK(ec_button_step(&key,true,15));
    passed("button debounce, hold suppression, release, millisecond wrap");
}

static void test_frequency(void) {
    uint32_t worst_error=0;
    for (uint32_t hz=1000; hz<=100000; hz+=100) {
        ec_frequency m;
        ec_frequency_init(&m,36000000u,64);
        for (unsigned n=0; n<=64; ++n) {
            uint64_t ticks=65000u+(uint64_t)n*36000000u/hz;
            (void)ec_frequency_capture(&m,(uint16_t)ticks,100);
        }
        CHECK(m.valid);
        uint32_t target=hz*1000u;
        uint32_t error=m.millihz>target ? m.millihz-target : target-m.millihz;
        uint32_t bound=(uint32_t)(((uint64_t)hz*hz*1000u)/(36000000ull*64u-hz))+2u;
        CHECK(error<=bound);
        if (error>worst_error) worst_error=error;
        CHECK(ec_frequency_fresh(&m,300));
        CHECK(!ec_frequency_fresh(&m,301));
    }
    printf("INFO 991 frequency points; max quantization error %lu mHz\n",(unsigned long)worst_error);
    ec_frequency m;
    ec_frequency_init(&m,36000000u,2);
    CHECK(!ec_frequency_capture(&m,42,0));
    CHECK(!ec_frequency_capture(&m,42,1));
    CHECK(!m.primed && !m.valid);
    (void)ec_frequency_capture(&m,100,2);
    (void)ec_frequency_capture(&m,200,300); /* restart after a long gap */
    CHECK(m.periods==0);
    passed("reciprocal measurement across 16-bit wrap, all 991 points, stale data and gap reset");
}

static void test_wired(void) {
    ec_app app=all_features();
    ec_inputs in={0};
    in.actuator_ok=true; in.wired_frequency_valid=true;
    in.wired_millihz=100000000u; in.wired_timestamp_ms=0;
    CHECK(ec_app_start(&app,EC_INFINITY,false,0));
    CHECK(!app.output.enabled);
    ec_app_tick(&app,&in,0);
    CHECK(app.state==EC_WIRED_WAIT && !app.output.enabled);
    in.pll_locked=true; ec_app_tick(&app,&in,1);
    CHECK(app.state==EC_WIRED_RUN && app.output.output_millihz==200000000u);
    for (uint8_t div=2; div<=8; div+=2) CHECK(ec_app_set_amplitude(&app,div));
    CHECK(!ec_app_set_amplitude(&app,3));
    ec_app_tick(&app,&in,201);
    CHECK(app.state==EC_WIRED_WAIT && !app.output.enabled);
    CHECK(ec_app_start(&app,EC_DIRECT,false,202));
    in.pll_locked=false; in.wired_timestamp_ms=202;
    ec_app_tick(&app,&in,202);
    CHECK(app.state==EC_WIRED_RUN && app.output.amplitude_div==8);
    CHECK(!ec_app_set_amplitude(&app,2)); /* physical unity bypass */
    passed("wired phase modes, PLL unlock, stale capture, four amplitude levels");
}

static void test_missing_hardware(void) {
    ec_app app;
    ec_capabilities caps={true,false,false};
    ec_app_init(&app,caps);
    CHECK(!ec_app_start(&app,EC_CIRCLE,true,0));
    CHECK(app.state==EC_FAULT && app.fault==EC_UNSUPPORTED && !app.output.enabled);
    passed("unsupported vision/independent actuator never reports success");
}

static void test_isolation_and_timeout(void) {
    ec_app app=all_features();
    ec_inputs in=good_visual(EC_DIRECT,0,1);
    CHECK(ec_app_start(&app,EC_DIRECT,true,0));
    in.input_disconnected=false;
    ec_app_tick(&app,&in,0);
    CHECK(app.fault==EC_INPUT_CONNECTED);
    app=all_features(); CHECK(ec_app_start(&app,EC_INFINITY,true,0));
    in=(ec_inputs){0}; in.actuator_ok=true; in.input_disconnected=true;
    in.wired_frequency_valid=true; in.wired_millihz=10000000u; in.pll_locked=true;
    ec_app_tick(&app,&in,9999);
    CHECK(app.state==EC_AUTO_ACQUIRE && app.output.reference_millihz==0);
    ec_app_tick(&app,&in,10000);
    CHECK(app.state==EC_FAULT && app.fault==EC_TIMEOUT && !app.output.enabled);
    passed("automatic mode rejects connected input, ignores wired measurement, times out");
}

static void test_false_success(void) {
    ec_app app=all_features();
    CHECK(ec_app_start(&app,EC_CIRCLE,true,0));
    for (uint32_t t=0; t<1000; t+=50) {
        ec_inputs in=good_visual(EC_INFINITY,t,t+1);
        ec_app_tick(&app,&in,t);
        CHECK(app.state!=EC_AUTO_HOLD && !app.success_pulse);
    }
    app=all_features(); CHECK(ec_app_start(&app,EC_CIRCLE,true,0));
    for (uint32_t t=0; t<1000; t+=50) {
        ec_inputs in=good_visual(EC_CIRCLE,t,1); /* same ID cannot count as new frames */
        ec_app_tick(&app,&in,t);
        CHECK(app.state!=EC_AUTO_HOLD);
    }
    passed("wrong shape and replayed frame IDs cannot satisfy verification");
    app=all_features(); CHECK(ec_app_start(&app,EC_CIRCLE,true,0));
    ec_inputs initial=good_visual(EC_CIRCLE,0,1);
    ec_app_tick(&app,&initial,0);
    CHECK(app.state==EC_AUTO_VERIFY && app.output.route==EC_OUTPUT_INDEPENDENT);
    ec_app_tick(&app,&initial,151);
    CHECK(app.state==EC_AUTO_ACQUIRE && app.output.route==EC_OUTPUT_PROBE);
    ec_app_tick(&app,&initial,10000);
    CHECK(app.fault==EC_TIMEOUT);
    passed("stale verification returns to probe without extending the acquisition deadline");
}

static void test_hold_and_loss(uint32_t start) {
    ec_app app=all_features();
    unsigned pulses=0;
    CHECK(ec_app_start(&app,EC_INFINITY,true,start));
    CHECK(!ec_app_set_amplitude(&app,4));
    CHECK(!ec_app_start(&app,EC_CIRCLE,false,start));
    for (uint32_t dt=0; dt<=5400; dt+=50) {
        ec_inputs in=good_visual(EC_INFINITY,start+dt,dt+1);
        ec_app_tick(&app,&in,start+dt);
        if (app.success_pulse) ++pulses;
        if (dt<300) CHECK(app.state==EC_AUTO_VERIFY);
        else CHECK(app.state==EC_AUTO_HOLD);
        if (dt<5300) CHECK(!app.hold_qualified);
    }
    CHECK(app.hold_qualified && pulses==1);
    CHECK(app.output.output_millihz==75200000u);
    ec_inputs stale=good_visual(EC_INFINITY,start+5400,5401);
    ec_app_tick(&app,&stale,start+5551);
    CHECK(app.state==EC_AUTO_ACQUIRE && !app.hold_qualified && !app.success_pulse);
    CHECK(app.output.route==EC_OUTPUT_PROBE);
    passed(start ? "automatic hold and loss recovery across tick wrap" :
                   "multi-frame verify, one success pulse, five-second hold, stale-image recovery");
}

static void test_error_limits(void) {
    for (unsigned kind=0; kind<4; ++kind) {
        ec_app app=all_features(); CHECK(ec_app_start(&app,EC_DIRECT,true,0));
        for (uint32_t t=0; t<500; t+=50) {
            ec_inputs in=good_visual(EC_DIRECT,t,t+1);
            if (kind==0) in.visual.height_mdiv=8201;
            if (kind==1) in.visual.drift_mdiv=1000;
            if (kind==2) in.visual.phase_error_mdeg=2001;
            if (kind==3) in.visual.confidence_permille=799;
            ec_app_tick(&app,&in,t);
            CHECK(app.state!=EC_AUTO_HOLD);
        }
    }
    ec_app app=all_features(); CHECK(ec_app_start(&app,EC_DIRECT,true,0));
    ec_inputs in=good_visual(EC_DIRECT,0,1); in.actuator_ok=false;
    ec_app_tick(&app,&in,0);
    CHECK(app.fault==EC_ACTUATOR_FAILED && !app.output.enabled);
    passed("amplitude, strict drift, phase, confidence and actuator failure boundaries");
}

static void test_visual_feedback(void) {
    ec_app app=all_features();
    CHECK(ec_app_start(&app,EC_CIRCLE,true,100));
    ec_inputs in=good_visual(EC_CIRCLE,99,100);
    ec_app_tick(&app,&in,100);
    CHECK(app.output.route==EC_OUTPUT_PROBE && !app.output.enabled);

    in=good_visual(EC_CIRCLE,120,101);
    in.visual.phase_error_mdeg=3000;
    in.visual.height_mdiv=7600;
    ec_app_tick(&app,&in,120);
    CHECK(app.output.enabled && app.output.route==EC_OUTPUT_INDEPENDENT);
    CHECK(app.output.phase_mdeg==90000 && app.output.output_millihz==37600000u);
    CHECK(app.output.amplitude_gain_permille==1025);

    in.visual.frame_id=102;
    in.visual.timestamp_ms=150;
    in.visual.phase_sign_valid=true;
    ec_app_tick(&app,&in,150);
    CHECK(app.output.phase_mdeg==88500 && app.output.output_millihz==37599994u);
    CHECK(app.output.amplitude_gain_permille==1050);

    in.visual.timestamp_ms=400; /* replay with a forged fresh timestamp */
    ec_app_tick(&app,&in,400);
    CHECK(!app.output.enabled && app.output.route==EC_OUTPUT_PROBE);
    CHECK(app.output.phase_mdeg==90000 && app.output.amplitude_gain_permille==1000);
    passed("pre-run/replayed frames rejected, optical amplitude and signed frequency/phase correction");
}

int main(void) {
    test_buttons(); test_frequency(); test_wired(); test_missing_hardware();
    test_isolation_and_timeout(); test_false_success();
    test_hold_and_loss(0); test_hold_and_loss(UINT32_MAX-100u); test_error_limits();
    test_visual_feedback();
    printf("ALL %u TEST GROUPS PASSED; simulated inputs only, not hardware validation.\n",checks);
    return 0;
}
