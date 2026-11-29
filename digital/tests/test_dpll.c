#include "dpll.h"
#include "ad9910.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#define TIM_HZ 24000000.0
#define DDS_HZ 800000000.0
#define DDS_SCALE 4294967296.0
#define UPDATE_DELAY_S 0.000035
#define IRQ_DELAY_S 0.00000015

/* Deterministic edge simulation for the production capture and PLL routines.
 * DDS frequency and offset words take effect after a fixed propagation time. */
static struct {
    double timer_hz, dds_hz, now_s, cycles, speed_scale;
    double last_y_s, previous_y_s;
    double pending_at_s;
    uint32_t y_count, observed_count, applied_ftw, pending_ftw;
    uint32_t writes, mute_writes;
    uint16_t applied_asf, applied_pow, pending_asf, pending_pow;
    bool pending, drop_feedback, fail_write;
} plant;

uint16_t ad9910_asf_for_div(uint32_t output_millihz, uint8_t div) {
    (void)output_millihz;
    return (uint16_t)(((uint32_t)AD9910_FULL_SCALE_ASF * div + 4u) / 8u);
}

bool ad9910_write_profile_fast(uint16_t asf, uint16_t pow, uint32_t ftw) {
    ++plant.writes;
    if (asf == 0) ++plant.mute_writes;
    if (plant.fail_write) return false;
    assert(!plant.pending);
    plant.pending = true;
    plant.pending_at_s = plant.now_s + UPDATE_DELAY_S;
    plant.pending_ftw = ftw;
    plant.pending_pow = pow;
    plant.pending_asf = asf;
    return true;
}

static void record_crossing(double seconds) {
    plant.previous_y_s = plant.last_y_s;
    plant.last_y_s = seconds;
    ++plant.y_count;
}

static void advance_without_update(double end_s) {
    const double frequency = plant.applied_ftw * plant.dds_hz / DDS_SCALE * plant.speed_scale;
    const double earlier = plant.cycles + plant.applied_pow / 65536.0;
    plant.cycles += (end_s - plant.now_s) * frequency;
    const double later = plant.cycles + plant.applied_pow / 65536.0;
    if (plant.applied_asf && !plant.drop_feedback && frequency > 0) {
        for (double edge = floor(earlier) + 1.0; edge <= later; ++edge)
            record_crossing(plant.now_s + (edge - earlier) / frequency);
    }
    plant.now_s = end_s;
}

static void advance(double end_s) {
    assert(end_s >= plant.now_s);
    if (plant.pending && end_s >= plant.pending_at_s) {
        advance_without_update(plant.pending_at_s);
        plant.applied_asf = plant.pending_asf;
        plant.applied_ftw = plant.pending_ftw;
        plant.applied_pow = plant.pending_pow;
        plant.pending = false;
    }
    advance_without_update(end_s);
}

static uint16_t timer_ticks(double seconds) {
    return (uint16_t)(uint32_t)(seconds * plant.timer_hz + 0.5);
}

static double reference_edge(double x_time_s, unsigned n) {
    advance(x_time_s);
    const double target = n == 1 ? -90.0 : 0.0;
    double error = remainder((plant.cycles + plant.applied_pow / 65536.0) * 360.0
                             - target, 360.0);

    /* CCR4 can include an edge just after X when the ISR snapshots DMA. */
    advance(x_time_s + IRQ_DELAY_S);
    uint16_t period = plant.y_count > 1 ?
        (uint16_t)(timer_ticks(plant.last_y_s) - timer_ticks(plant.previous_y_s)) : 0u;
    uint8_t feedback_edges = plant.y_count != plant.observed_count;
    plant.observed_count = plant.y_count;
    const uint32_t now_ms = (uint32_t)(x_time_s * 1000.0);
    dpll_on_capture(timer_ticks(x_time_s), timer_ticks(plant.last_y_s), period,
                    feedback_edges, now_ms);
    dpll_task(now_ms);
    return error;
}

static double run_reference(double frequency, unsigned n, double seconds, double *tail_error) {
    const unsigned edges = (unsigned)(seconds * frequency);
    const double start = plant.now_s;
    for (unsigned k = 1; k <= edges; ++k) {
        const double error = reference_edge(start + k / frequency, n);
        if (tail_error && k > 9u * edges / 10u && fabs(error) > *tail_error)
            *tail_error = fabs(error);
    }
    return plant.now_s;
}

static dpll_sample sample(void) {
    dpll_sample out;
    dpll_get_sample(&out);
    return out;
}

static void start(dpll_mode mode, double timer_ppm, double dds_ppm) {
    memset(&plant, 0, sizeof(plant));
    plant.timer_hz = TIM_HZ * (1.0 + timer_ppm * 1e-6);
    plant.dds_hz = DDS_HZ * (1.0 + dds_ppm * 1e-6);
    plant.speed_scale = 1.0;
    plant.cycles = 0.173;
    dpll_init((uint32_t)TIM_HZ, (uint32_t)DDS_HZ);
    dpll_set_mode(mode);
}

static void test_frequency_range(void) {
    for (unsigned hz = 1000; hz <= 100000; hz += 100) {
        start(DPLL_DIRECT, 0.0, 0.0);
        run_reference(hz, 1, 0.100, NULL);
        const dpll_sample s = sample();
        assert(s.signal_ok && !s.driving && plant.writes == 0);
        if (fabs(s.reference_millihz / 1000.0 - hz) >= 3.0)
            fprintf(stderr, "Frequency estimate %lu mHz for %u Hz\n",
                    (unsigned long)s.reference_millihz, hz);
        assert(fabs(s.reference_millihz / 1000.0 - hz) < 3.0);
    }
    start(DPLL_DIRECT, 40.0, 0.0);
    run_reference(1000.0, 1, 0.050, NULL);
    assert(sample().signal_ok && sample().reference_millihz == 1000000u);
    start(DPLL_DIRECT, -40.0, 0.0);
    run_reference(100000.0, 1, 0.050, NULL);
    assert(sample().signal_ok && sample().reference_millihz == 100000000u);
    start(DPLL_DIRECT, 0.0, 0.0);
    run_reference(800.0, 1, 0.050, NULL);
    assert(!sample().signal_ok);
    start(DPLL_DIRECT, 0.0, 0.0);
    run_reference(110000.0, 1, 0.050, NULL);
    assert(!sample().signal_ok);
    puts("PASS DPLL reference frequency across 991 points, endpoint clock error and range");
}

static void test_feedback_loop(void) {
    const double frequencies[] = {1000.0, 10000.0, 37600.0, 50000.0, 99900.0, 100000.0};
    double worst = 0.0;
    for (unsigned n = 1; n <= 2; ++n) {
        for (unsigned i = 0; i < sizeof(frequencies) / sizeof(frequencies[0]); ++i) {
            start(n == 1 ? DPLL_CIRCLE : DPLL_INFINITY, -40.0, 65.0);
            double tail = 0.0;
            run_reference(frequencies[i], n, 1.2, &tail);
            const dpll_sample s = sample();
            printf("INFO f=%.0f N=%u locked=%u feedback=%u filtered=%ld mdeg true peak=%.3f deg writes=%lu\n",
                   frequencies[i], n, s.locked, s.feedback_ok, (long)s.phase_error_mdeg, tail,
                   (unsigned long)plant.writes);
            fflush(stdout);
            assert(s.signal_ok && s.feedback_ok && s.locked && s.drive_ok);
            assert(tail < 5.0);
            if (tail > worst) worst = tail;
        }
    }
    printf("PASS DPLL N=1/2 with 35 us update delay and 105 ppm clock difference (max sample error %.3f deg)\n", worst);
}

static void test_recovery(void) {
    start(DPLL_INFINITY, 0.0, 50.0);
    run_reference(10000.0, 2, 0.55, NULL);
    assert(sample().locked);
    dpll_set_amplitude(2);
    run_reference(10000.0, 2, 0.02, NULL);
    assert(sample().asf == ad9910_asf_for_div(20000000u, 2u));

    const uint32_t muted = plant.mute_writes;
    run_reference(47000.0, 2, 0.002, NULL);
    assert(!sample().locked && plant.mute_writes > muted);
    run_reference(47000.0, 2, 0.65, NULL);
    assert(sample().locked && sample().n == 2);

    plant.speed_scale = 0.5;
    run_reference(47000.0, 2, 0.05, NULL);
    assert(!sample().locked && !sample().feedback_ok && !sample().driving);
    plant.speed_scale = 1.0;
    run_reference(47000.0, 2, 0.70, NULL);
    assert(sample().locked);

    plant.speed_scale = 1.5;
    run_reference(47000.0, 2, 0.05, NULL);
    assert(!sample().locked && !sample().feedback_ok && !sample().driving);
    plant.speed_scale = 1.0;
    run_reference(47000.0, 2, 0.70, NULL);
    assert(sample().locked);

    plant.drop_feedback = true;
    run_reference(47000.0, 2, 0.05, NULL);
    assert(!sample().locked && !sample().feedback_ok && !sample().driving);
    plant.drop_feedback = false;
    run_reference(47000.0, 2, 0.70, NULL);
    assert(sample().locked);

    advance(plant.now_s + 0.015);
    dpll_task((uint32_t)(plant.now_s * 1000.0));
    assert(!sample().locked && !sample().signal_ok && !sample().driving);
    run_reference(47000.0, 2, 0.65, NULL);
    assert(sample().locked);

    advance(plant.now_s + 0.00005);
    dpll_reset_capture();
    dpll_task((uint32_t)(plant.now_s * 1000.0));
    assert(!sample().locked && !sample().signal_ok && !sample().driving);
    run_reference(47000.0, 2, 0.65, NULL);
    assert(sample().locked);

    advance(plant.now_s + 0.00005);
    dpll_set_mode(DPLL_OFF);
    const uint32_t writes = plant.writes;
    run_reference(47000.0, 2, 0.03, NULL);
    assert(!sample().locked && !sample().driving && plant.writes == writes);

    start(DPLL_CIRCLE, 0.0, 0.0);
    plant.fail_write = true;
    run_reference(10000.0, 1, 0.05, NULL);
    assert(!sample().drive_ok && !sample().driving && !sample().locked);
    puts("PASS DPLL mode/dimension changes, retune, missing/wrong harmonic, overcapture and mute");
}

int main(void) {
    test_frequency_range();
    test_feedback_loop();
    test_recovery();
    return 0;
}
