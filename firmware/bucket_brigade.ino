// RP2040 / Raspberry Pi Pico (Arduino-Pico core) — Traveling Void Driver (v0.1)
// Wire active-HIGH CMOS analog switches across VOID1 (RT1P/N) and VOID2 (RT2P/N)
// headers (plus optional VOID3 for 3-hop end-reflection tests).
// Connect AWG burst trigger + Oscilloscope EXT trigger to TRIG_PIN.
// Set AWG to 1.642 MHz, 4.0 us Hann-windowed burst (<= +/-1 V diff) into Port 1 (H1).
//
// Synced with verify_pi_flux.py & slide2_simulation_verified.png:
//   - Burst runs for 4.0 us with ALL switches OFF (100% caged on H1)
//   - Tuned mode (HOP_NS = 4500): H2 hits 96.4% hub share (47.1% E retained),
//     then H3 hits 86.6% hub share (19.4% E retained)
//   - Fast wake mode (HOP_NS = 1000): 82.8% of hub energy stays stuck on H1
//     (67.4% E retained after RT2)

#include <Arduino.h>
#include "hardware/structs/systick.h"

constexpr uint8_t SW_RT1   = 2;
constexpr uint8_t SW_RT2   = 3;
constexpr uint8_t SW_RT3   = 4;
constexpr uint8_t TRIG_PIN = 5;

constexpr bool     FAST_WAKE_DEMO = false;
constexpr uint32_t BURST_NS = 4000;                          // 4.0 us burst (all switches OFF)
constexpr uint32_t HOP_NS   = FAST_WAKE_DEMO ? 1000 : 4500;  // Uniform tuned vs fast-wake hop
constexpr uint32_t DEAD_NS  = 100;                           // Break-before-make guard band
constexpr uint32_t REP_MS   = 5;                             // Full ring-down pause between shots

inline void delayCyclesNs(uint32_t ns) {
  uint32_t cycles = static_cast<uint32_t>((static_cast<uint64_t>(ns) * F_CPU) / 1000000000ULL);
  uint32_t t0 = systick_hw->cvr;
  while (((t0 - systick_hw->cvr) & 0x00FFFFFFu) < cycles) {
    __asm volatile("nop");
  }
}

void setup() {
  for (uint8_t p : {SW_RT1, SW_RT2, SW_RT3, TRIG_PIN}) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  systick_hw->csr = 0x5;        // Enable 24-bit SysTick at processor clock, no IRQ
  systick_hw->rvr = 0x00FFFFFFu;
}

void loop() {
  // 1. Trigger AWG 4.0 us Hann burst @ 1.642 MHz into H1 (all switches OFF -> caged)
  digitalWrite(TRIG_PIN, HIGH);
  delayCyclesNs(200);
  digitalWrite(TRIG_PIN, LOW);
  delayCyclesNs(BURST_NS - 200);

  // 2. Step void cleanly across interior diamonds 1 -> 2 (H1 -> H2 -> H3)
  digitalWrite(SW_RT1, HIGH);
  delayCyclesNs(HOP_NS);
  digitalWrite(SW_RT1, LOW);
  delayCyclesNs(DEAD_NS);

  digitalWrite(SW_RT2, HIGH);
  delayCyclesNs(HOP_NS);
  digitalWrite(SW_RT2, LOW);

  // 3. Leave all switches OFF so packet locks in H3 and rings down cleanly
  delay(REP_MS);
}
