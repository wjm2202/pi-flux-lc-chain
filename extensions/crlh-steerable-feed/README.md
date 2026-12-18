# Drone & Autonomy π-Flux CRLH Steerable Radar Feed (`extensions/crlh-steerable-feed`)

> **Status:** Simulation-verified v0.1 extension (no `60 / 79 GHz` SIW hardware fabricated yet). Includes a **zero-respin E12 bench mod** for the existing `1.533 MHz` v0.1 PCB so anyone can verify the exact `0°` broadside phase sweep on a cheap NanoVNA before scaling to mmWave SIW/Rogers copper.

![Drone & Autonomy Pi-Flux CRLH Radar Verification](./docs/crlh_drone_radar_verified.png)

---

## 1. First-Principles Breakthrough: Deleting Phase Shifters With Copper Geometry

In the core v0.1 board, identical top and bottom rims (`C_RT = C_RB`) lock every bulk band flat (`v_g = 0`) by Aharonov-Bohm destructive interference. Applying **push-pull capacitive detuning** (`C_RT = C_nom + ΔC`, `C_RB = C_nom − ΔC`) turns the lattice into a periodic transmission line whose exact half-hub admittance matrix is:

- `Y11 = Y22 = 0.5 * Y_H − y_c² * (1/Y_RT + 1/Y_RB)`
- `Y12 = Y21 = −y_c² * (1/Y_RT − 1/Y_RB)`

Classic periodic leaky-wave antennas suffer an **open stopband at `0°` broadside** (`β = 0`), collapsing gain straight ahead. Solving for the exact coincidence of the series pole (`Y_RB = 0`) and shunt zero (`Y11 + Y12 = 0`) closes the broadside stopband analytically for **any coupling ratio `κ = Cc / C_tot`** at:

```text
ΔC* = Cc / √2
```

- At `ΔC = 0` (`u = 0`): Aharonov-Bohm flat-band cage — **switchless electronic mute** (`S21 = −240 dB` ideal; ~`17–25+ dB` real `±1%` suppression) with zero RF switches in the main path.
- At `ΔC = ΔC*`: **Exact balanced CRLH line** — scans continuously from backward-wave (`θ < 0°`) straight through **`0°` broadside** (`S11 = −54.4 dB` at `60.5 GHz`; `−46.5 dB` at `79.0 GHz`) to forward-wave (`θ > 0°`) using a single FMCW chirp and **zero phase-shifter ICs**.

---

## 2. Drone (`60.5 GHz`) vs. Automotive (`79.0 GHz`) Optimization Matrix

| Parameter | `60.5 GHz` Drone Obstacle Radar (`57–64 GHz` V-Band) | `79.0 GHz` Automotive / Corridor Radar (`77–81 GHz` W-Band) | `1.533 MHz` v0.1 Bench Mod (Zero-Respin E12) |
| :--- | :---: | :---: | :---: |
| **Coupling Ratio `κ` / `Q0`** | `κ = 0.16`, `Q0 = 300` (SIW) | `κ = 0.10`, `Q0 = 300` (SIW) | `κ = 1/3`, `Q0 ≈ 75` (toroids) |
| **Array Size & Pitch (`λ/2`)** | 8 elements (`7` cells), `d = 2.48 mm` → **`19.8 mm` wide** | 8 elements (`7` cells), `d = 1.90 mm` → **`15.2 mm` wide** | 5 elements (`4` cells) on v0.1 PCB |
| **Continuous Scan FOV** | **`67.3°`** (`−29.7° → 0.0° → +37.6°`) | **`45.2°`** (`−20.6° → 0.0° → +24.6°`) | `+85° → −0.7° → −78°/cell` (`1.35–1.72 MHz`) |
| **Broadside Match (`0°`)** | **`S11 = −54.4 dB`** (`50 Ω`) | **`S11 = −46.5 dB`** (`50 Ω`) | **`S11 = −29.5 dB`** (`180 Ω`) |
| **End-to-End Feed `S21`** | `−2.6 dB` (`~1.3 dB` mid-tap) | `−4.4 dB` (`~2.2 dB` mid-tap) | `−2.6 dB` |
| **3-dB Beamwidth & `ΔR`** | `12.8°` HPBW, **`9.7 cm`** range res | `12.8°` HPBW, **`13.4 cm`** range res | Phase-feed bench emulator |
| **Switchless Mute (`u → 0`)** | `S21 = −240 dB`, `S11 = −0.6 dB` *(reflective)* | `S21 = −240 dB`, `S11 = −1.0 dB` *(reflective)* | `S21 = −240 dB` ideal |

### Why `60.5 GHz` Wins for Small UAVs & Robotics
1. **Postage-stamp SWaP:** 8 elements span just **`19.8 mm`** wide (`< 5 g` on `0.127–0.254 mm` Rogers RO3003/RT5880 SIW).
2. **All-weather power-line & branch detection:** Sees through fog, dust, smoke, and direct sun glare where vision cameras saturate.
3. **Built-in swarm deconfliction:** Atmospheric `O₂` loss (`~15 dB/km` at `60 GHz`) costs `< 1.1 dB` inside `75 m` braking range while strongly attenuating mutual radar interference from distant drones beyond `~300 m`.
4. **Far more tolerant than the static cage (`±1%` L/C Monte Carlo, `n = 100` @ `62 GHz`):**
   - `k_m = 0.00`: **`0.40°`** median pointing error (`p90 = 0.90°`)
   - `k_m = 0.01`: **`1.00°`** median pointing error (`p90 = 1.61°`)
   - `k_m = 0.02`: **`1.60°`** median pointing error (`p90 = 2.41°`)

---

## 3. Verified `60.5 GHz` Drone Scan & Link Budget (`sim/verify_crlh_drone_radar.py`)

| Frequency | `S11` (`50 Ω`) | `S21` (7 cells) | Beam Angle `θ` | `3 dB` Beamwidth | Sidelobe Level |
| :---: | :---: | :---: | :---: | :---: | :---: |
| `57.0 GHz` | `−23.6 dB` | `−2.7 dB` | **`−29.7°`** | `14.7°` | `−12.7 dB` |
| `58.0 GHz` | `−23.0 dB` | `−2.6 dB` | **`−20.6°`** | `13.6°` | `−12.7 dB` |
| `59.0 GHz` | `−24.8 dB` | `−2.6 dB` | **`−12.2°`** | `13.0°` | `−12.6 dB` |
| **`60.5 GHz`** | **`−54.4 dB`** | **`−2.6 dB`** | **`0.0°` (broadside)** | **`12.8°`** | **`−12.7 dB`** |
| `62.0 GHz` | `−19.1 dB` | `−2.9 dB` | **`+12.9°`** | `13.1°` | `−12.2 dB` |
| `63.0 GHz` | `−14.8 dB` | `−3.6 dB` | **`+23.0°`** | `14.0°` | `−12.1 dB` |
| `64.0 GHz` | `−8.9 dB` | `−5.9 dB` | **`+37.6°`** | `16.8°` | `−11.8 dB` |

### Obstacle-Avoidance Link Budget (`+12 dBm` / `16 mW` Tx, `NF = 12 dB`, `G = 12.7 dBi`, `2.0 ms` Coherent Dwell @ 10 Hz, `13 dB` SNR, incl. `15 dB/km` `O₂` Loss)

| Target | Assumed RCS | Max Range `R_max` | Range Resolution `ΔR` |
| :--- | :---: | :---: | :---: |
| Thin power line / tree branch | `0.01 m²` | **`25.9 m`** | `9.7 cm` |
| Small drone / tree trunk | `0.10 m²` | **`44.6 m`** | `9.7 cm` |
| Human / utility pole | `1.00 m²` | **`75.2 m`** | `9.7 cm` |
| Building wall / vehicle | `10.0 m²` | **`123.2 m`** | `9.7 cm` |

---

## 4. Honest Hardware Caveats (Zero Vaporware)

1. **Electronic mute is reflective, not absorptive (`S11 = −0.6 dB` to `−1.0 dB` when `u = 0`):** Isolates downstream hubs (`S21 = −240 dB` ideal) but reflects power back to the feed port. Put a `90°` hybrid with dump load or isolator ahead of a live Tx port, or use switchless muting primarily on **Receive (Rx) subarrays**.
2. **Lumped components scale into SIW cavities at `60 / 79 GHz`:** The `pH`/`fF` SPICE netlists (`spice/pi_flux_drone_60ghz_8elem.cir` and `spice/pi_flux_auto_79ghz_8elem.cir`) are equivalent-circuit blueprints. Physical mmWave hardware uses **Substrate Integrated Waveguide (SIW) cavities** or coupled differential microstrip/CPW resonators on `0.127–0.254 mm` Rogers RO3003/RT5880 with slot/iris phase inversions realizing the `−J` (`e^{iπ}`) edge.
3. **Resonator `Q` sets max array length:** `Q ≥ 300` (SIW/cavity) keeps 8-element mid-tap loss at `~1.3 dB` (`60.5 GHz`). Lossy microstrip (`Q ≈ 100–150`) roughly doubles feed loss.
4. **Reciprocity & varactor linearity:** Passive feeds remain reciprocal (`S21 = S12`, requiring standard bistatic Tx/Rx separation in FMCW radar), and mmWave varactor-tuned variants belong on milliwatt-class Tx or Rx apertures (`< +10 to +20 dBm`).

---

## 5. Run Tonight or Mod Your v0.1 Board

```bash
# 1. Verify all 60.5 GHz drone, 79.0 GHz automotive & 1.533 MHz bench numbers:
python3 extensions/crlh-steerable-feed/sim/verify_crlh_drone_radar.py   --plot extensions/crlh-steerable-feed/docs/crlh_drone_radar_verified.png

# 2. Simulate in LTspice / ngspice:
#    extensions/crlh-steerable-feed/spice/pi_flux_crlh_feed.cir          (1.533 MHz E12 bench mod)
#    extensions/crlh-steerable-feed/spice/pi_flux_drone_60ghz_8elem.cir  (60.5 GHz 8-elem drone radar)
#    extensions/crlh-steerable-feed/spice/pi_flux_auto_79ghz_8elem.cir   (79.0 GHz 8-elem automotive radar)
```

See **[`V01_BENCH_MOD.md`](./V01_BENCH_MOD.md)** for the zero-respin E12 bench mod on the existing v0.1 PCB.
