#ifndef AD9910_H
#define AD9910_H

#include <stdbool.h>
#include <stdint.h>

/* Reference profile for a board with a confirmed 40 MHz driven REFCLK.
 * For the ADI 25 MHz crystal configuration, use 25 MHz × 32 instead.
 * Check the module before treating the configured clock as a measurement.
 */
#ifndef AD9910_DEFAULT_REFCLK_HZ
#define AD9910_DEFAULT_REFCLK_HZ 40000000u
#endif
#ifndef AD9910_DEFAULT_MULTIPLIER
#define AD9910_DEFAULT_MULTIPLIER 20u
#endif
#ifndef AD9910_FULL_SCALE_ASF
#define AD9910_FULL_SCALE_ASF 16383u
#endif

typedef enum {
    AD9910_NOT_INITIALIZED,
    AD9910_VERIFIED,
    AD9910_BAD_CLOCK_CONFIG,
    AD9910_READBACK_FAILED
} ad9910_status;

/* STM32 board wiring: PB12=nCS, PB13=SCLK, PB15=bidirectional SDIO,
 * PC6=I/O_UPDATE, PC7=MASTER_RESET. Use 3.3 V logic and common GND.
 * Startup detects the selected RF profile. Keep the PROFILE inputs stable
 * and leave I/O_RESET and EXT_PWR_DWN inactive.
 * multiplier=0 uses a driven REFCLK in bypass (60 MHz to 1 GHz).
 * Boot/explicit setup operation; waits for reset and clock settling.
 */
bool ad9910_init(uint32_t refclk_hz, uint8_t multiplier);

/* Sine, within the project output range (1–200 kHz). Frequency in mHz,
 * phase offset in millidegrees (wrapped modulo 360 degrees), ASF 0..16383.
 * Updates preserve the phase accumulator. A successful result means the
 * programmed register matched on readback; it does not prove PLL lock or
 * that the analog output can meet the amplitude specification.
 */
bool ad9910_set_output(uint32_t frequency_millihz, int32_t phase_mdeg,
                       uint16_t amplitude_14bit);
/* Calibrated Y-path amplitude word, shared by the DPLL and independent output. */
uint16_t ad9910_asf_for_div(uint32_t output_millihz, uint8_t div);
bool ad9910_set_div(uint32_t frequency_millihz, int32_t phase_mdeg,
                    uint8_t div);
/* No readback: intended for the closed-loop profile updates. */
bool ad9910_write_profile_fast(uint16_t asf, uint16_t pow, uint32_t ftw);
bool ad9910_mute(void);

/* Cached last successful communications result, not a live hardware check. */
bool ad9910_ready(void);
ad9910_status ad9910_get_status(void);
uint32_t ad9910_sysclk_hz(void);

#endif
