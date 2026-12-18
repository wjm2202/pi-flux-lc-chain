# Hardware Build, Fabrication & Bench Verification Guide

**Copyright (c) 2026 Glen Osborne (New Zealand)**

## 1. Board Specifications (v0.1 E12 Bench Hardware)
| Parameter | Value |
| :--- | :--- |
| Board Dimensions | `100.0 mm x 98.0 mm` |
| Stackup | 2-layer FR-4, 1.6 mm thickness, 1 oz copper (`F.Cu` signal, `B.Cu` ground plane) |
| Minimum Trace Width | `0.35 mm` |
| Stitching & Return Vias | `0.80 mm` drill / `1.40 mm` annular ring |
| Passive Footprints | `0805` SMD (C0G/NP0 dielectric recommended for low drift) |
| Shunt Inductors | `T50-2` hand-wound toroids or Bourns SMD (`4.7 uH` interior, `9.4 uH` ends) |
| Control Header (`J3`) | 6-pin 2.54 mm header wired to Raspberry Pi Pico / RP2040 `GPIO 2, 3, 4, 5`, `GND`, `3V3` |

## 2. Direct JLCPCB Fabrication & SMT Assembly
1. Upload `extensions/crlh-steerable-feed/gerbers/jlcpcb_gerbers_v01_bench.zip` directly to JLCPCB.
2. Confirm `2 Layers`, `100.0 x 98.0 mm`, `1.6 mm FR-4`, `ENIG` (preferred for RF) or `LeadFree HASL`.
3. Enable SMT Assembly (Top Side) and upload:
   - `extensions/crlh-steerable-feed/fab_jlcpcb/BOM_JLCPCB.csv`
   - `extensions/crlh-steerable-feed/fab_jlcpcb/CPL_JLCPCB.csv`
4. Verify orientation of `J1`/`J2` SMA edge connectors and inductors `L1`–`L8` in the JLCPCB 3D preview.

## 3. Zero-Respin E12 Bench Mod Values (`f0 = 1.533 MHz`)
- **Coupling Capacitors (`CC1`–`CC9`):** `1.0 nF` (0805 C0G)
- **Interior Hub Caps (`CH2`–`CH7`):** `1.0 nF` | **End Hub Caps (`CH1`, `CH8`):** `0.51 nF`
- **Top Rim Caps (`CT1`–`CT8`):** `2.7 nF` | **Bottom Rim Caps (`CB1`–`CB8`):** `1.33 nF` (`1.0 nF || 330 pF`)
- **Interior Inductors (`L2`–`L7`):** `4.7 uH` | **End Inductors (`L1`, `L8`):** `9.4 uH` (two `4.7 uH` in series or custom `T50-2` wind)
- **Balanced Condition Check:** `DeltaC* = Cc / sqrt(2) = 0.707 nF`; rim half-difference `(2.7 - 1.33)/2 = 0.685 nF` (within 3.1% using off-the-shelf E12/E24 parts).

## 4. Bench Measurement Procedure (NanoVNA / Oscilloscope)
1. Perform SOLT calibration from `400 kHz` to `4.0 MHz` on Port 1 (`J1`) and Port 2 (`J2`).
2. Record `|S21|`, `|S11|`, and unwrapped phase `angle(S21)` across `0.4–4.0 MHz`.
3. Confirm the balanced Dirac zero-phase crossing near `1.533 MHz` with continuous transition from backward-wave (`f < 1.533 MHz`) to forward-wave (`f > 1.533 MHz`) without a stopband dip.
4. Connect Raspberry Pi Pico running `firmware/crlh_beam_controller.py` to `J3` (`GPIO 2–5`) to step through all 16 bias states.

## 5. Millimeter-Wave SIW Scaling Parameters
| Target | `f0` | `L_int` / `L_end` | `C_hub_total` | `Cc` | `DeltaC* = Cc/sqrt(2)` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Drone Radar (8-el SIW) | `60.5 GHz` | `14.5 pH` / `29.0 pH` | `538.0 fF` (366 fF int / 183 fF end) | `86.1 fF` | `60.9 fF` |
| Automotive Radar (8-el SIW) | `79.0 GHz` | `6.61 pH` / `13.2 pH` | `660.6 fF` | `66.1 fF` | `46.7 fF` |
