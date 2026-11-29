#include "ec_vision_input.h"
#include <assert.h>
#include <stdio.h>

static void feed(ec_vision_input *input, const char *frame, uint32_t when) {
    for (const char *p = frame; *p; ++p) assert(ec_vision_input_feed(input, (uint8_t)*p, when));
}

int main(void) {
    ec_vision_input input = {0};
    assert(!ec_vision_input_live(&input, 0));
    assert(!ec_vision_input_feed(&input, 's', 0));

    const char *valid = "@V,4294967294,37600000,-1500,8020,120,250,950,2,7*6E79\r\n";
    feed(&input, valid, 4);
    assert(ec_vision_input_live(&input, 4));
    assert(input.sample.reference_millihz == 37600000u);
    assert(input.sample.phase_error_mdeg == -1500 && input.sample.phase_sign_valid);
    assert(input.sample.height_mdiv == 8020 && input.sample.fit_error_mdiv == 120);
    assert(input.sample.shape == EC_INFINITY && input.sample.frequency_valid && input.sample.geometry_valid);
    feed(&input, valid, 120);
    assert(input.sample.timestamp_ms == 4);

    feed(&input, "@V,2,10000000,-960,8000,110,300,900,0,3*58B6\n", 140);
    assert(input.sample.frame_id == 2 && input.sample.phase_error_mdeg == 960 && !input.sample.phase_sign_valid);
    feed(&input, "@V,1,10000000,0,8000,110,300,900,0,3*39E1\n", 250);
    feed(&input, "@V,3,100000001,0,8000,110,300,900,0,3*6E67\n", 251);
    feed(&input, "@V,3,0,0,8000,110,300,900,0,2*56C0\n", 252);
    assert(input.sample.frame_id == 2 && input.sample.timestamp_ms == 140);
    assert(ec_vision_input_live(&input, 440) && !ec_vision_input_live(&input, 441));

    feed(&input, "@V,partial", 500);
    assert(!ec_vision_input_feed(&input, '?', 601));
    feed(&input, "@V,overflow", 700);
    for (unsigned i = 0; i < 120; ++i) assert(ec_vision_input_feed(&input, '8', 700));
    feed(&input, "@V,3,0,0,8000,110,300,900,0,2*56C8\n", 701);
    assert(input.sample.frame_id == 3 && !input.sample.frequency_valid && input.sample.geometry_valid);
    feed(&input, "@V,4,0,0,8000,110,300,1001,0,2*F701\n", 702);
    assert(input.sample.frame_id == 3);
    assert(!ec_vision_input_feed(&input, '8', 703));
    puts("PASS UART vision framing, CRC, sequence rollover, fresh data and malformed inputs");
    return 0;
}
