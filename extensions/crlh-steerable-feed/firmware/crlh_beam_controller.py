"""
pi-flux-lc-chain CRLH Steerable Radar Feed — RP2040 / Raspberry Pi Pico Controller
Copyright (c) 2026 Glen Osborne (New Zealand)

Drives 4-bit phase/bias state lines on GPIO pins 2, 3, 4, 5 (header J3).
Supports interactive USB serial commands or continuous beam-sweep demo.
"""

from machine import Pin
import time
import sys

GPIO_PINS = (2, 3, 4, 5)
pins = [Pin(p, Pin.OUT, value=0) for p in GPIO_PINS]

# 16 discrete phase/bias states mapped linearly across CRLH scan aperture (-45..+45 deg)
STATE_TO_ANGLE_DEG = [round(-45.0 + i * (90.0 / 15.0), 1) for i in range(16)]


def set_beam_state(state: int) -> None:
    state &= 0x0F
    for bit, pin in enumerate(pins):
        pin.value((state >> bit) & 1)


def sweep_beam(dwell_ms: int = 100, cycles: int = 3) -> None:
    for _ in range(cycles):
        for s in range(16):
            set_beam_state(s)
            print(f"STATE={s:02d} BIN={s:04b} EST_ANGLE={STATE_TO_ANGLE_DEG[s]:+5.1f} deg")
            time.sleep_ms(dwell_ms)
        for s in range(14, 0, -1):
            set_beam_state(s)
            print(f"STATE={s:02d} BIN={s:04b} EST_ANGLE={STATE_TO_ANGLE_DEG[s]:+5.1f} deg")
            time.sleep_ms(dwell_ms)


def main() -> None:
    print("pi-flux-lc-chain RP2040 CRLH Controller ready on GPIO 2, 3, 4, 5")
    print("Commands: 0..15 (set state), 'sweep' (run scan), 'q' (quit)")
    set_beam_state(8)  # Broadside / Dirac point default
    while True:
        try:
            line = sys.stdin.readline().strip().lower()
            if not line:
                continue
            if line == "sweep":
                sweep_beam()
            elif line == "q":
                set_beam_state(0)
                break
            else:
                val = int(line)
                set_beam_state(val)
                print(f"Set state {val & 0x0F} -> est {STATE_TO_ANGLE_DEG[val & 0x0F]:+5.1f} deg")
        except Exception as exc:
            print("Invalid command:", exc)


if __name__ == "__main__":
    main()
