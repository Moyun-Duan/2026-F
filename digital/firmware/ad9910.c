#include "ad9910.h"
#include "stm32f1xx_hal.h"
#include <stddef.h>
#include <string.h>

/* AD9910 Rev. E, pp. 22, 24–26, 47–50, 54–57. */
#define AD9910_CFR1 0x00u
#define AD9910_CFR2 0x01u
#define AD9910_CFR3 0x02u
#define AD9910_PROFILE0 0x0eu
#define AD9910_PROFILE_COUNT 8u
#define AD9910_READ 0x80u
#define AD9910_ASF_MAX 16383u

#define DDS_CS_PORT GPIOB
#define DDS_CS_PIN GPIO_PIN_12
#define DDS_SCLK_PORT GPIOB
#define DDS_SCLK_PIN GPIO_PIN_13
#define DDS_SDIO_PORT GPIOB
#define DDS_SDIO_PIN GPIO_PIN_15
#define DDS_SDIO_PIN_POS 15u
#define DDS_UPDATE_PORT GPIOC
#define DDS_UPDATE_PIN GPIO_PIN_6
#define DDS_RESET_PORT GPIOC
#define DDS_RESET_PIN GPIO_PIN_7

#if AD9910_FULL_SCALE_ASF > AD9910_ASF_MAX || AD9910_FULL_SCALE_ASF == 0
#error AD9910_FULL_SCALE_ASF must be in [1, 16383]
#endif

typedef struct {
    uint32_t tuning_word;
    uint16_t phase_word;
    uint16_t amplitude;
} ad9910_profile;

static struct {
    uint32_t sysclk_hz;
    ad9910_profile profile;
    ad9910_status status;
    uint8_t profile_register;
    bool profile_verified;
} dds;

/* Kept in RAM for SWD diagnostics when the external module does not answer. */
static volatile struct {
    uint32_t reset_cfr2_pull_down;
    uint32_t reset_cfr2_pull_up;
    uint32_t cfr1;
    uint32_t cfr2;
    uint32_t cfr3;
    uint32_t profile_msb[AD9910_PROFILE_COUNT];
    uint32_t profile_lsb[AD9910_PROFILE_COUNT];
    uint32_t profile_found_mask;
} dds_readback;

typedef enum { SDIO_FLOATING, SDIO_PULL_DOWN, SDIO_PULL_UP } sdio_bias;

static inline void spi_delay(void) {
    /* Eight cycles at 72 MHz are 111 ns before GPIO access overhead. */
    __NOP(); __NOP(); __NOP(); __NOP();
    __NOP(); __NOP(); __NOP(); __NOP();
}

static inline void sdio_set_output(bool output) {
    /* PB15: 2 MHz push-pull or floating input for the turn-around.
     * Release SDIO before the falling edge on which the DDS drives bit 7.
     */
    const uint32_t shift = (DDS_SDIO_PIN_POS - 8u) * 4u;
    const uint32_t mode = output ? 0x2u : 0x4u;
    DDS_SDIO_PORT->CRH =
        (DDS_SDIO_PORT->CRH & ~(0xfu << shift)) | (mode << shift);
}

static void gpio_init(void) {
    GPIO_InitTypeDef gpio = {0};
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOC_CLK_ENABLE();
    DDS_CS_PORT->BSRR = DDS_CS_PIN;
    DDS_SCLK_PORT->BRR = DDS_SCLK_PIN;
    DDS_UPDATE_PORT->BRR = DDS_UPDATE_PIN;
    DDS_RESET_PORT->BRR = DDS_RESET_PIN;
    DDS_SDIO_PORT->BRR = DDS_SDIO_PIN;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_HIGH;
    gpio.Pin = DDS_CS_PIN | DDS_SCLK_PIN;
    HAL_GPIO_Init(DDS_CS_PORT, &gpio);
    gpio.Pin = DDS_UPDATE_PIN | DDS_RESET_PIN;
    HAL_GPIO_Init(DDS_UPDATE_PORT, &gpio);
    sdio_set_output(true);
}

static void spi_write_byte(uint8_t byte, bool release_after) {
    for (uint8_t bit = 0x80u; bit; bit >>= 1) {
        if (byte & bit) DDS_SDIO_PORT->BSRR = DDS_SDIO_PIN;
        else DDS_SDIO_PORT->BRR = DDS_SDIO_PIN;
        spi_delay();
        DDS_SCLK_PORT->BSRR = DDS_SCLK_PIN;
        spi_delay();
        if (release_after && bit == 1u) sdio_set_output(false);
        DDS_SCLK_PORT->BRR = DDS_SCLK_PIN;
        spi_delay();
    }
}

static uint8_t spi_read_byte(void) {
    uint8_t byte = 0;
    for (unsigned bit = 0; bit < 8; ++bit) {
        DDS_SCLK_PORT->BSRR = DDS_SCLK_PIN;
        spi_delay();
        byte = (uint8_t)((byte << 1) |
                         ((DDS_SDIO_PORT->IDR & DDS_SDIO_PIN) != 0));
        DDS_SCLK_PORT->BRR = DDS_SCLK_PIN;
        spi_delay();
    }
    return byte;
}

static void register_write(uint8_t reg, const uint8_t *data, size_t count) {
    DDS_CS_PORT->BRR = DDS_CS_PIN;
    spi_delay();
    spi_write_byte(reg, false);
    for (size_t i = 0; i < count; ++i) spi_write_byte(data[i], false);
    DDS_CS_PORT->BSRR = DDS_CS_PIN;
}

static void register_read(uint8_t reg, uint8_t *data, size_t count, sdio_bias bias) {
    const uint32_t shift = (DDS_SDIO_PIN_POS - 8u) * 4u;
    DDS_CS_PORT->BRR = DDS_CS_PIN;
    spi_delay();
    spi_write_byte((uint8_t)(reg | AD9910_READ), true);
    if (bias != SDIO_FLOATING) {
        if (bias == SDIO_PULL_UP) DDS_SDIO_PORT->BSRR = DDS_SDIO_PIN;
        else DDS_SDIO_PORT->BRR = DDS_SDIO_PIN;
        DDS_SDIO_PORT->CRH =
            (DDS_SDIO_PORT->CRH & ~(0xfu << shift)) | (0x8u << shift);
        /* Let the weak pull settle any capacitance on an undriven jumper. */
        for (unsigned i = 0; i < 32; ++i) spi_delay();
    }
    for (size_t i = 0; i < count; ++i) data[i] = spi_read_byte();
    DDS_CS_PORT->BSRR = DDS_CS_PIN;
    spi_delay();
    sdio_set_output(true);
}

static void update(void) {
    /* More than one SYNC_CLK period even before the PLL switches in. */
    DDS_UPDATE_PORT->BSRR = DDS_UPDATE_PIN;
    for (unsigned i = 0; i < 32; ++i) spi_delay();
    DDS_UPDATE_PORT->BRR = DDS_UPDATE_PIN;
    for (unsigned i = 0; i < 32; ++i) spi_delay();
}

static void encode_u32(uint8_t data[4], uint32_t value) {
    data[0] = (uint8_t)(value >> 24);
    data[1] = (uint8_t)(value >> 16);
    data[2] = (uint8_t)(value >> 8);
    data[3] = (uint8_t)value;
}

static uint32_t decode_u32(const uint8_t data[4]) {
    return ((uint32_t)data[0] << 24) | ((uint32_t)data[1] << 16) |
           ((uint32_t)data[2] << 8) | data[3];
}

static uint32_t register_read32(uint8_t reg, sdio_bias bias) {
    uint8_t data[4];
    register_read(reg, data, sizeof(data), bias);
    return decode_u32(data);
}

static uint32_t tuning_word(uint32_t sysclk_hz, uint32_t frequency_millihz) {
    uint64_t clock_millihz = (uint64_t)sysclk_hz * 1000u;
    uint64_t scaled_frequency = (uint64_t)frequency_millihz << 32;
    return (uint32_t)((scaled_frequency + clock_millihz / 2u) / clock_millihz);
}

static uint16_t phase_word(int32_t phase_mdeg) {
    int32_t wrapped = phase_mdeg % 360000;
    if (wrapped < 0) wrapped += 360000;
    return (uint16_t)(((uint64_t)wrapped * 65536u + 180000u) / 360000u);
}

static void encode_profile(uint8_t data[8], const ad9910_profile *profile) {
    data[0] = (uint8_t)(profile->amplitude >> 8);
    data[1] = (uint8_t)profile->amplitude;
    data[2] = (uint8_t)(profile->phase_word >> 8);
    data[3] = (uint8_t)profile->phase_word;
    encode_u32(&data[4], profile->tuning_word);
}

static bool register_matches(uint8_t reg, const uint8_t *expected, size_t count) {
    uint8_t actual[8];
    register_read(reg, actual, count, SDIO_FLOATING);
    return memcmp(actual, expected, count) == 0;
}

static bool apply_profile(ad9910_profile request) {
    uint8_t payload[8];
    if (!ad9910_ready()) return false;
    if (dds.profile_verified && request.tuning_word == dds.profile.tuning_word &&
        request.phase_word == dds.profile.phase_word &&
        request.amplitude == dds.profile.amplitude) return true;

    encode_profile(payload, &request);
    register_write(dds.profile_register, payload, sizeof(payload));
    update();
    if (!register_matches(dds.profile_register, payload, sizeof(payload))) {
        /* Best effort only when the communication path itself has failed. */
        request.amplitude = 0;
        encode_profile(payload, &request);
        register_write(dds.profile_register, payload, sizeof(payload));
        update();
        DDS_RESET_PORT->BSRR = DDS_RESET_PIN;
        dds.profile_verified = false;
        dds.status = AD9910_READBACK_FAILED;
        return false;
    }
    dds.profile = request;
    dds.profile_verified = true;
    return true;
}

static bool identify_profile(uint32_t base_tuning_word) {
    /* A muted marker lets us detect whether the board selected Profile 0 or a
     * different profile. The AD9910 only reads back the selected profile. */
    for (uint8_t i = 0; i < AD9910_PROFILE_COUNT; ++i) {
        const ad9910_profile marker = {base_tuning_word + i, 0, 0};
        uint8_t packed[8];
        encode_profile(packed, &marker);
        register_write((uint8_t)(AD9910_PROFILE0 + i), packed, sizeof(packed));
    }
    update();

    uint32_t found = 0;
    uint8_t selected = 0;
    for (uint8_t i = 0; i < AD9910_PROFILE_COUNT; ++i) {
        uint8_t actual[8];
        register_read((uint8_t)(AD9910_PROFILE0 + i), actual, sizeof(actual), SDIO_PULL_DOWN);
        dds_readback.profile_msb[i] = decode_u32(actual);
        dds_readback.profile_lsb[i] = decode_u32(actual + 4);
        if (dds_readback.profile_msb[i] == 0 &&
            dds_readback.profile_lsb[i] == base_tuning_word + i) {
            found |= 1u << i;
            selected = i;
        }
    }
    dds_readback.profile_found_mask = found;
    if (found == 0 || (found & (found - 1u)) != 0) return false;

    const uint8_t reg = (uint8_t)(AD9910_PROFILE0 + selected);
    const ad9910_profile marker = {base_tuning_word + selected, 0, 0};
    uint8_t expected[8];
    encode_profile(expected, &marker);
    if (!register_matches(reg, expected, sizeof(expected))) return false;
    dds.profile_register = reg;
    dds.profile = marker;
    dds.profile_verified = true;
    return true;
}

static bool make_clock_config(uint32_t refclk_hz, uint8_t multiplier,
                              uint32_t *sysclk_hz, uint32_t *config) {
    /* Rev. E Fig. 33 covers process skew; its gaps have only typical
     * coverage. Reject such plans until calibrated for a specific module.
     */
    static const struct { uint16_t low_mhz, high_mhz; } band[] = {
        {420u, 460u}, {455u, 530u}, {530u, 615u},
        {650u, 790u}, {760u, 875u}, {920u, 1000u}
    };
    const uint32_t cfr3_defaults = 0x1f3fc000u; /* input divider bypassed */

    if (multiplier == 0) {
        if (refclk_hz < 60000000u || refclk_hz > 1000000000u) return false;
        *sysclk_hz = refclk_hz;
        *config = cfr3_defaults;
        return true;
    }
    if (multiplier < 12u || multiplier > 127u ||
        refclk_hz < 3200000u || refclk_hz > 60000000u)
        return false;

    uint64_t sysclk = (uint64_t)refclk_hz * multiplier;
    for (size_t i = 0; i < sizeof(band) / sizeof(band[0]); ++i) {
        if (sysclk >= band[i].low_mhz * 1000000u &&
            sysclk <= band[i].high_mhz * 1000000u) {
            *sysclk_hz = (uint32_t)sysclk;
            *config = (cfr3_defaults & ~(7u << 24)) |
                      ((uint32_t)i << 24) | (1u << 8) | ((uint32_t)multiplier << 1);
            return true;
        }
    }
    return false;
}

bool ad9910_init(uint32_t refclk_hz, uint8_t multiplier) {
    uint32_t clock_config;
    uint8_t cfr3[4];
    /* CFR1[16] selects sine. CFR1[1:0] remain 00: shared SDIO, MSB first. */
    static const uint8_t cfr1[] = {0x00, 0x01, 0x00, 0x00};
    /* CFR2[24] enables profile ASF. Remaining bits match their reset values. */
    static const uint8_t cfr2[] = {0x01, 0x40, 0x08, 0x20};

    if (!make_clock_config(refclk_hz, multiplier, &dds.sysclk_hz, &clock_config)) {
        (void)ad9910_mute();
        dds.status = AD9910_BAD_CLOCK_CONFIG;
        dds.sysclk_hz = 0;
        return false;
    }
    dds.status = AD9910_NOT_INITIALIZED;
    dds.profile_verified = false;
    gpio_init();
    DDS_RESET_PORT->BSRR = DDS_RESET_PIN;
    HAL_Delay(2);
    DDS_RESET_PORT->BRR = DDS_RESET_PIN;
    HAL_Delay(2);

    dds_readback.reset_cfr2_pull_down = register_read32(AD9910_CFR2, SDIO_PULL_DOWN);
    dds_readback.reset_cfr2_pull_up = register_read32(AD9910_CFR2, SDIO_PULL_UP);

    dds_readback.profile_found_mask = 0;
    encode_u32(cfr3, clock_config);
    register_write(AD9910_CFR3, cfr3, sizeof(cfr3));
    register_write(AD9910_CFR1, cfr1, sizeof(cfr1));
    register_write(AD9910_CFR2, cfr2, sizeof(cfr2));
    update();
    HAL_Delay(20);

    dds_readback.cfr1 = register_read32(AD9910_CFR1, SDIO_PULL_DOWN);
    dds_readback.cfr2 = register_read32(AD9910_CFR2, SDIO_PULL_DOWN);
    dds_readback.cfr3 = register_read32(AD9910_CFR3, SDIO_PULL_DOWN);
    if (dds_readback.cfr1 != decode_u32(cfr1) || dds_readback.cfr2 != decode_u32(cfr2) ||
        dds_readback.cfr3 != clock_config ||
        !identify_profile(tuning_word(dds.sysclk_hz, 10000000u))) {
        dds.status = AD9910_READBACK_FAILED;
        return false;
    }
    dds.status = AD9910_VERIFIED;
    return true;
}

bool ad9910_set_output(uint32_t frequency_millihz, int32_t phase_mdeg,
                       uint16_t amplitude_14bit) {
    if (!ad9910_ready() || frequency_millihz < 1000000u ||
        frequency_millihz > 200000000u || amplitude_14bit > AD9910_ASF_MAX) return false;
    ad9910_profile request = {
        tuning_word(dds.sysclk_hz, frequency_millihz), phase_word(phase_mdeg), amplitude_14bit
    };
    return apply_profile(request);
}

bool ad9910_write_profile_fast(uint16_t asf, uint16_t pow, uint32_t ftw) {
    ad9910_profile request;
    uint8_t payload[8];
    if (!ad9910_ready()) return false;
    request.tuning_word = ftw;
    request.phase_word = pow;
    request.amplitude = asf > AD9910_ASF_MAX ? AD9910_ASF_MAX : asf;
    if (request.tuning_word == dds.profile.tuning_word &&
        request.phase_word == dds.profile.phase_word && request.amplitude == dds.profile.amplitude)
        return true;
    encode_profile(payload, &request);
    register_write(dds.profile_register, payload, sizeof(payload));
    update();
    dds.profile = request;
    dds.profile_verified = false;
    return true;
}

typedef struct {
    uint32_t output_millihz;
    uint16_t asf[4];
} y_gain_point;

/* Nominal starting values only. Set each column with measured Y Vpp at the
 * final scope load. Insert additional ascending frequency points as needed. */
#define NOMINAL_GAIN_WORDS { (AD9910_FULL_SCALE_ASF + 2u) / 4u, (AD9910_FULL_SCALE_ASF + 1u) / 2u, \
                             (3u * AD9910_FULL_SCALE_ASF + 2u) / 4u, AD9910_FULL_SCALE_ASF }
static const y_gain_point y_gain[] = {
    { 1000000u, NOMINAL_GAIN_WORDS },
    { 200000000u, NOMINAL_GAIN_WORDS },
};

uint16_t ad9910_asf_for_div(uint32_t output_millihz, uint8_t div) {
    if (div < 2u || div > 8u || div % 2u) return 0;
    const size_t index = div / 2u - 1u;
    if (output_millihz <= y_gain[0].output_millihz) return y_gain[0].asf[index];
    for (size_t i = 1; i < sizeof(y_gain) / sizeof(y_gain[0]); ++i) {
        const y_gain_point *lo = &y_gain[i - 1u];
        const y_gain_point *hi = &y_gain[i];
        if (output_millihz <= hi->output_millihz) {
            int32_t change = (int32_t)hi->asf[index] - lo->asf[index];
            if (!change) return lo->asf[index];
            uint32_t span = hi->output_millihz - lo->output_millihz;
            int64_t correction = (int64_t)change * (output_millihz - lo->output_millihz);
            correction += correction < 0 ? -(int64_t)(span / 2u) : (int64_t)(span / 2u);
            return (uint16_t)((int32_t)lo->asf[index] + correction / span);
        }
    }
    return y_gain[sizeof(y_gain) / sizeof(y_gain[0]) - 1u].asf[index];
}

bool ad9910_set_div(uint32_t frequency_millihz, int32_t phase_mdeg, uint8_t div) {
    if (div != 2 && div != 4 && div != 6 && div != 8) return false;
    return ad9910_set_output(frequency_millihz, phase_mdeg,
                             ad9910_asf_for_div(frequency_millihz, div));
}

bool ad9910_mute(void) {
    ad9910_profile request = dds.profile;
    request.amplitude = 0;
    return apply_profile(request);
}

bool ad9910_ready(void) {
    return dds.status == AD9910_VERIFIED;
}

ad9910_status ad9910_get_status(void) {
    return dds.status;
}

uint32_t ad9910_sysclk_hz(void) {
    return dds.sysclk_hz;
}
