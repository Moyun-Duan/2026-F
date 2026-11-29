#include "ec_vision_input.h"

#define FRAME_TIMEOUT_MS 100u
#define LINK_TIMEOUT_MS 300u

static uint16_t frame_crc(const char *data, size_t len) {
    uint16_t crc = 0xffffu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)(uint8_t)data[i] << 8;
        for (unsigned bit = 0; bit < 8; ++bit)
            crc = (uint16_t)((uint32_t)crc << 1) ^ (crc & 0x8000u ? 0x1021u : 0u);
    }
    return crc;
}

static bool hex_word(const char *p, uint16_t *out) {
    uint16_t value = 0;
    for (unsigned i = 0; i < 4; ++i) {
        unsigned digit;
        char c = p[i];
        if (c >= '0' && c <= '9') digit = (unsigned)(c - '0');
        else if (c >= 'A' && c <= 'F') digit = 10u + (unsigned)(c - 'A');
        else if (c >= 'a' && c <= 'f') digit = 10u + (unsigned)(c - 'a');
        else return false;
        value = (uint16_t)((value << 4) | digit);
    }
    *out = value;
    return true;
}

static bool number(const char **next, const char *end, uint32_t *out) {
    const char *p = *next;
    uint32_t value = 0;
    if (p == end || *p < '0' || *p > '9') return false;
    while (p < end && *p >= '0' && *p <= '9') {
        uint32_t digit = (uint32_t)(*p++ - '0');
        if (value > (UINT32_MAX - digit) / 10u) return false;
        value = value * 10u + digit;
    }
    *next = p;
    *out = value;
    return true;
}

static void accept_frame(ec_vision_input *input, uint32_t now_ms) {
    uint32_t fields[9];
    uint16_t crc;
    if (input->discarded || input->length < 8 || input->frame[0] != 'V') return;
    const char *end = input->frame + input->length - 5u;
    if (*end != '*' || !hex_word(end + 1, &crc) ||
        crc != frame_crc(input->frame, (size_t)(end - input->frame))) return;

    const char *p = input->frame + 1;
    bool negative = false;
    for (unsigned i = 0; i < 9u; ++i) {
        if (p >= end || *p++ != ',') return;
        if (i == 2u && p < end && *p == '-') { negative = true; ++p; }
        if (!number(&p, end, &fields[i])) return;
    }
    if (p != end || fields[2] > 180000u || fields[3] > UINT16_MAX ||
        fields[4] > UINT16_MAX || fields[5] > UINT16_MAX || fields[6] > 1000u ||
        fields[7] > EC_INFINITY || fields[8] > 7u) return;
    if ((fields[8] & 1u) && (fields[1] < 1000000u || fields[1] > 100000000u)) return;
    if (input->has_sample && (int32_t)(fields[0] - input->sample.frame_id) <= 0) return;

    input->sample = (ec_visual_sample){
        .frame_id = fields[0], .timestamp_ms = now_ms,
        .reference_millihz = fields[8] & 1u ? fields[1] : 0u,
        .phase_error_mdeg = negative && (fields[8] & 4u) ? -(int32_t)fields[2] : (int32_t)fields[2],
        .height_mdiv = (uint16_t)fields[3], .fit_error_mdiv = (uint16_t)fields[4],
        .drift_mdiv = (uint16_t)fields[5], .confidence_permille = (uint16_t)fields[6],
        .shape = (ec_shape)fields[7], .frequency_valid = (fields[8] & 1u) != 0,
        .geometry_valid = (fields[8] & 2u) != 0, .phase_sign_valid = (fields[8] & 4u) != 0
    };
    input->has_sample = true;
}

bool ec_vision_input_feed(ec_vision_input *input, uint8_t byte, uint32_t now_ms) {
    if (byte == '@') {
        input->collecting = true;
        input->discarded = false;
        input->length = 0;
    } else if (!input->collecting || (uint32_t)(now_ms - input->last_byte_ms) > FRAME_TIMEOUT_MS) {
        input->collecting = false;
        return false;
    } else if (byte == '\n') {
        accept_frame(input, now_ms);
        input->collecting = false;
    } else if (byte != '\r') {
        if (input->length < sizeof(input->frame)) input->frame[input->length++] = (char)byte;
        else input->discarded = true;
    }
    input->last_byte_ms = now_ms;
    return true;
}

bool ec_vision_input_live(const ec_vision_input *input, uint32_t now_ms) {
    return input->has_sample && (uint32_t)(now_ms - input->sample.timestamp_ms) <= LINK_TIMEOUT_MS;
}
