/*
 * pi-flux-lc-chain CRLH Steerable Radar Feed — Pico SDK C Firmware
 * Copyright (c) 2026 Glen Osborne (New Zealand)
 *
 * Deterministic atomic 4-bit phase/bias switching on RP2040 GPIO 2, 3, 4, 5.
 */

#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/gpio.h"

static const uint CTRL_PINS[4] = {2, 3, 4, 5};
static const uint32_t CTRL_MASK = (1u << 2) | (1u << 3) | (1u << 4) | (1u << 5);

static inline void set_beam_state(uint8_t state) {
    uint32_t value_mask = ((uint32_t)(state & 0x0F)) << 2;
    gpio_put_masked(CTRL_MASK, value_mask);
}

int main(void) {
    stdio_init_all();
    gpio_init_mask(CTRL_MASK);
    gpio_set_dir_out_masked(CTRL_MASK);
    set_beam_state(8); // Broadside default

    while (true) {
        for (uint8_t s = 0; s < 16; ++s) {
            set_beam_state(s);
            sleep_ms(50);
        }
        for (uint8_t s = 14; s > 0; --s) {
            set_beam_state(s);
            sleep_ms(50);
        }
    }
    return 0;
}
