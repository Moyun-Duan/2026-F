#ifndef EC_VISION_INPUT_H
#define EC_VISION_INPUT_H

#include "ec_control.h"

typedef struct {
    ec_visual_sample sample;
    uint32_t last_byte_ms;
    uint8_t length;
    bool collecting;
    bool discarded;
    bool has_sample;
    char frame[96];
} ec_vision_input;

/* False leaves a standalone UART byte available to the existing CLI. */
bool ec_vision_input_feed(ec_vision_input *input, uint8_t byte, uint32_t now_ms);
bool ec_vision_input_live(const ec_vision_input *input, uint32_t now_ms);

#endif
