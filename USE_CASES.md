# Physics Summary, Synced Benchmarks & Practical Use Cases (v0.1)

## Core Mathematical Mapping

Each differential node has identical effective capacitance:

`C_tot = C_i + (z_i / 2) * C_c = 3.0 nF`

- Interior hubs (`H1, H2, H3`, `z = 4`): `C_i = 1.0 nF`, `C_tot = 3.0 nF`
- End hubs & all rims (`H0, H4, RT0–RT3, RB0–RB3`, `z = 2`): `C_i = 2.0 nF`, `C_tot = 3.0 nF`
- Base frequency (`L0 = 4.7 µH`): `f0 = 1 / (2π √(L0 * C_tot)) = 1.3403 MHz`
- Characteristic impedance: `Z0 = √(L0 / C_tot) = 39.58 Ω`

Eigenvalues `λ` of the signed adjacency matrix `A` map to resonant peaks via `f(λ) = f0 / √(1 − λ / 6)`:
- `λ = −2`: `1.1608 MHz` (lower bulk flat band)
- `λ = −√2`: `1.2057 MHz` (lower edge / void defect)
- `λ = 0`: `1.3403 MHz` (dark rim flat band)
- `λ = +√2`: `1.5331 MHz` (upper edge / void defect — `RB1` drops `17.5 dB` below `H2` and `19.4 dB` below its own `1.642 MHz` peak)
- `λ = +2`: `1.6416 MHz` (upper bulk flat band — `108.5 kHz` above upper defect, theoretical half-beat `T_hop = 4.61 µs`)

With `68 pF` taps per leg (`34 pF` series equivalent across a balanced `100 Ω` port), ideal 2-port `S21(H1 → H2)` at `1.533 MHz` measures `−36.4 dB` when `RT1` is shorted (`1 Ω`) versus `−132.0 dB` intact (swap to `220 pF` taps for `−20.0 dB` peaks if needed above a noisy NanoVNA floor).

## Synced Time-Domain Benchmarks (`sim/verify_pi_flux.py` & `docs/slide2_simulation_verified.png`)

Drive: `4.0 µs` Hann-windowed burst at `1.642 MHz` into `H1` with all switches OFF (`100%` of hub energy caged on `H1`). Circuit parameters: `Rs = 0.6 Ω` (`Q ≈ 78` at `1.59 MHz`), switch `R_on = 2.0 Ω`, `100 ns` dead time.

- **Tuned uniform hops (`4.5 µs` on `RT1`, `4.5 µs` on `RT2`):**
  - After `RT1` (`t = 8.5 µs`): `H0..H4` steady 2.5 µs average hub share = `[0.0, 3.6, 96.4, 0.0, 0.0]%` (`47.1%` total post-burst energy retained)
  - After `RT2` (`t = 13.1 µs`): `H0..H4` steady 2.5 µs average hub share = `[0.0, 5.3, 8.1, 86.6, 0.0]%` (`19.4%` total post-burst energy retained)
- **Fast mistimed hops (`1.0 µs` on `RT1`, `1.0 µs` on `RT2` — frozen wake):**
  - After `RT2` (`t = 6.1 µs`): `H0..H4` steady 2.5 µs average hub share = `[0.0, 82.8, 11.3, 5.9, 0.0]%` (`67.4%` total post-burst energy retained)

## Practical Applications & Honest Limits

1. **Default-Dark RF Routing Fabrics:** Destructive interference isolates neighboring cells without heavy metal shielding until a control switch opens a void pathway.
2. **Differential Null & Proximity/Fault Sensors:** Because `RB1` drops `17.5 dB` below `H2` at `1.533 MHz` and intact `H2` cancels sharply, minute inductance drift, magnetic coupling, or capacitive loading raises a large differential error signal out of the null.
3. **Compact Switchable Analog Pulse Buffers:** Stepping voids at the half-beat time marches short RF packets hub-to-hub on a single PCB.
4. **Post-Layout EM & Gauge-Theory Lab Platform:** Use `gerbers/` and `kicad/` to import exact 2-layer copper into openEMS, Sonnet, or FastHenry/FastCap and compare real coil/crossover parasitics against `spice/pi_flux_diamond_chain.cir`.

**Scope limits:** This passive board is linear and reciprocal (it does not replace a ferrite isolator without active time-varying phase modulation), and discrete 2-layer parasitics cap practical bandwidth compared to integrated photonic or cryogenic superconducting lattices.
