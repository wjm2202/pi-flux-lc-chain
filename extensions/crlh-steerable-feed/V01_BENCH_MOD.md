# Zero-Respin Bench Mod: Turning the v0.1 PCB Into a `1.533 MHz` CRLH Phase Scanner

Before investing in `60 / 79 GHz` Rogers/SIW fabrication, you can verify the exact balanced CRLH transition (`ΔC* = Cc / √2`), seamless `0°` broadside crossing, and electronic mute directly on an existing v0.1 PCB using **standard off-the-shelf E12/E24 parts** (~`$5` delta).

## 1. Component Swaps on the Existing v0.1 Board

| Reference(s) | v0.1 Cage Value | CRLH Mod Value | Why |
| :--- | :--- | :--- | :--- |
| `C_RT0A/B` – `C_RT3A/B` | `2 × 1.0 nF` (`2.0 nF`) | **`2.7 nF`** total (single `2.7 nF` `0805` C0G on `A`, leave `B` open) | Realizes `+ΔC* ≈ +0.707 nF` (`+35.4%`) on top rims |
| `C_RB0A/B` – `C_RB3A/B` | `2 × 1.0 nF` (`2.0 nF`) | **`1.3 nF`** total (`1.0 nF` on `A` + `300 pF` E24 C0G on `B`) | Realizes `−ΔC* ≈ −0.707 nF` (`−35.4%`) on bottom rims |
| `L_H0`, `L_H4` | `4.7 µH` | **`9.4 µH`** (`2 × 4.7 µH` toroids in series, or single `9.4 µH` hand-wound) | Half-cell periodic Bloch termination (`2 × L0`) |
| `C_H0A/B`, `C_H4A/B` | `2 × 1.0 nF` (`2.0 nF`) | **`500 pF`** (`2 × 1.0 nF` in series, or single `510 pF` C0G on `A`, leave `B` open) | Half-cell total capacitance (`0.5 × 3.0 nF − 1.0 nF = 0.5 nF`) |
| `R_TERM_H0`, `R_TERM_H4` | *(open)* | **`180 Ω`** (`1%` metal film, or `169 Ω` E96) across `H0P/N` & `H4P/N` | Matches the `170 Ω` Bloch impedance so traveling waves don't reflect |
| `JP_RT0` – `JP_RT3` | Shunted for voids | **Leave ALL open** | Push-pull rim detuning replaces static void shorts |

*(Optional varactor upgrade: replace the fixed `±700 pF` delta with matched back-to-back HF varactor pairs across `RT0–RT3` and `RB0–RB3` fed via `100 kΩ` bias pots `V_RT` and `V_RB` so you can sweep continuously from electronic mute `u = 0` to balanced CRLH scan `u* = 35.4%`.)*

## 2. NanoVNA Verification Procedure (`1.30–1.78 MHz`)

1. **Drive `H0`, load `H4`:** Connect NanoVNA Port 1 (via a `1:1` balun + `130 Ω` series pad, or a `~1.8:1` impedance transformer for direct `50 → 170 Ω` match) across `H0P/N`, and terminate `H4P/N` in `180 Ω` (or connect Port 2 via matching transformer).
2. **Verify flat broadside passband (`S11` & `S21`):**
   - Expect `S11` better than **`−20 dB`** from `1.30` to `1.65 MHz`, dipping to **`−29.5 dB`** near `1.533 MHz`.
   - Expect end-to-end `S21(H0 → H4)` flat near **`−2.6 dB`** straight across `1.533 MHz` with **zero broadside notch**.
3. **Verify progressive phase shift (the antenna beam scan):**
   - Measure `S21` phase via the onboard `68 pF` taps at `J1 (H1)`, `J2 (H2)`, and `J3 (H3)` (or matched `10×` differential scope probes). Subtract `∠H2 − ∠H1` and `∠H3 − ∠H2`:

| Bench Frequency | Expected `Δφ` per Cell | Equivalent Scaled Beam (`d = λ/2`) | Expected `S21(H0→H4)` |
| :---: | :---: | :---: | :---: |
| `1.350 MHz` | **`+85°`** *(backward wave)* | `−28°` | `−3.3 dB` |
| `1.450 MHz` | **`+36°`** | `−12°` | `−2.8 dB` |
| **`1.533 MHz`** | **`0°` (`−0.7°` E12)** | **`0°` (broadside)** | **`−2.6 dB`** |
| `1.620 MHz` | **`−36°`** | `+12°` | `−2.6 dB` |
| `1.720 MHz` | **`−78°`** *(forward wave)* | `+26°` | `−3.0 dB` |

4. **Verify electronic mute:** Restore `C_RT = C_RB = 2.0 nF` (or set `V_RT = V_RB` on a varactor build) and re-sweep: transmission collapses into the Aharonov-Bohm stopband (`17–25+ dB` real drop on `±1%` hardware).
