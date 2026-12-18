# 4-Diamond Differential π-Flux LC Chain — Unified Open-Hardware Release Kit (v0.1)

A benchtop, two-core-value (`4.7 µH`, `1.0 nF` C0G) realization of a 1D π-flux Aharonov-Bohm diamond chain operating at **1.16–1.64 MHz**. Synthetic π-flux (`e^{iπ} = -1`) is encoded directly into copper geometry via **differential `(+, −)` pairs**: straight links implement `+J`, and one crossed link per diamond implements `−J` across all frequencies with zero ferrites and zero op-amps.

> **Status:** Simulation-verified and DRC/LVS-verified v0.1 release (no physical PCB soldered or measured yet). Ready for SPICE/Python verification, EM parasitic extraction, and first bench fabrication.

## Unified Kit Contents

```text
pi-flux-lc-chain/
├── README.md                              # Overview, build guide, bring-up & field pitfalls
├── BOM.csv                                # Complete BOM matched to the v0.1 PCB (~$25–$50 DIY)
├── SCHEMATIC_AND_WIRING.md                # Differential diagrams, 16-edge pin list & layout rules
├── USE_CASES.md                           # Synced eigenmodes, transient hops & applications
├── LICENSING.md                           # Which licence covers which files
├── LICENSE                                # MIT (software, simulation, netlist)
├── LICENSE-HARDWARE                       # CERN-OHL-P-2.0 (hardware design & docs)
├── spice/
│   └── pi_flux_diamond_chain.cir          # LTspice / ngspice differential AC netlist
├── firmware/
│   └── bucket_brigade.ino                 # RP2040 / Pico driver (4.0 us burst + 4.5 / 1.0 us hops)
├── sim/
│   ├── verify_pi_flux.py                  # Exact AC, Monte Carlo & ODE transient verifier (--plot redraws Slide 2)
│   ├── test_verify_pi_flux.py             # pytest regression: every number in this README
│   └── requirements.txt                   # numpy, scipy (matplotlib optional for --plot)
├── kicad/
│   ├── pi_flux_chain.kicad_pro            # KiCad 8/9 project file
│   ├── pi_flux_chain.kicad_pcb            # Routed 100x98 mm 2-layer PCB (0 DRC errors)
│   └── pi_flux_chain.kicad_sch            # Full 112-footprint netlist schematic
├── gerbers/
│   ├── pi_flux_chain_gerbers.zip          # Fab-ready RS-274X Gerbers + Excellon drills
│   └── (9 unpacked Gerber & drill files)  # Direct inspection / openEMS / Sonnet import
└── docs/
    ├── pcb_concept_render.png             # Slide 1: AI-generated concept render (not a built board)
    ├── slide2_simulation_verified.png     # Slide 2: Exact frequency & time-domain solver plots
    └── pcb_gerber_inspection.png          # Slide 3: Composite F.Cu/B.Cu & bottom copper plot
```

## Reproduce the Numbers in 2 Minutes

```bash
pip install -r sim/requirements.txt matplotlib pytest
python3 sim/verify_pi_flux.py                          # prints every table below
python3 sim/verify_pi_flux.py --plot slide2_reproduced.png   # redraws docs/slide2 panels
python3 -m pytest sim/                                 # asserts the README numbers still hold
```

For SPICE, open `spice/pi_flux_diamond_chain.cir` in LTspice. The `.step` line sweeps the intact cage against the voided RT1. In ngspice, comment out `.step` and run once with `Rvoid=1Meg` and once with `Rvoid=1`.

## PCB Manufacturing Summary (`kicad/` & `gerbers/pi_flux_chain_gerbers.zip`)

- **Size & stackup:** `100.0 × 98.0 mm`, 2-layer `1.6 mm` FR-4 (fits standard `<= 100×100 mm` promo fab tiers).
- **Automated DRC / LVS audit:** `0` clearance errors (minimum cross-net copper clearance `0.600 mm`), `0` board-edge or M3 mounting-hole violations, `0` opens (`37/37` nets fully connected), `0` courtyard overlaps, and `4/4` diamonds verified at `π`-flux (`−1` holonomy).
- **Stage 1 onboard:** All 13 tanks (`7.62 mm` THT inductor footprints suited to closed-flux `T50-6` / `T37-6` toroids), `55 × 1.0 nF` `0805` C0G caps, `26 × 100 kΩ` bias resistors, `VOID0–VOID3` jumper headers, `DARK_RB1` differential probe header, `BIAS/GND` select header, and 3 balanced RF ports (`H1`, `H2`, `H3`) with `68 pF` taps, `1:1` balun footprints, and edge-launch SMAs.
- **Stage 2 extension:** Wire external `5 V` CMOS analog switches (`R_on ~ 1–5 Ω`) across `VOID1` and `VOID2` headers, apply `+2.5 V` to `JP_BIAS`, and drive with a Raspberry Pi Pico running `firmware/bucket_brigade.ino`.

## Target Frequencies & Synced Verification Numbers

| Mode | Eigenvalue `λ` | Frequency | Nominal Behavior (`Rs = 0.6 Ω`, `1 mA` drive on `H1`) |
| :--- | :---: | :---: | :--- |
| Lower bulk flat band | `−2` | `1.1608 MHz` | Aharonov-Bohm caged on interior hubs |
| Lower edge / void defect | `−√2` | `1.2057 MHz` | Always on `H0/H4`; appears on `H1/H2` when `RT1` shorted |
| Dark rim flat band | `0` | `1.3403 MHz` | Rim-only (dark on hubs) |
| **Upper edge / void defect** | **`+√2`** | **`1.5331 MHz`** | **`H2 = −8.2 dBV`, `RB1 = −25.7 dBV` (`17.5 dB` dark dip below `H2`)** |
| **Upper bulk flat band** | **`+2`** | **`1.6416 MHz`** | **`H2 = −6.5 dBV`, `RB1 = −6.4 dBV` (`19.4 dB` RB1 contrast)** |

### Transient Traveling-Void Benchmarks (`4.0 µs` Hann burst @ `1.642 MHz`, all switches OFF during burst)

- **Tuned uniform hops (`4.5 µs` `RT1` → `0.1 µs` dead → `4.5 µs` `RT2`):**
  - End `RT1` (`8.5 µs`): **`96.4%`** steady hub share on **`H2`** (`47.1%` total energy retained)
  - End `RT2` (`13.1 µs`): **`86.6%`** steady hub share on **`H3`** (`19.4%` total energy retained)
- **Fast mistimed hops (`1.0 µs` `RT1` → `0.1 µs` dead → `1.0 µs` `RT2`):**
  - End `RT2` (`6.1 µs`): **`82.8%`** steady hub share stays stranded on **`H1`** (`67.4%` total energy retained)

### Monte Carlo Tolerance & Stray Coupling Audit (`n = 100`, `1.10–1.75 MHz`, `5 kHz` step)

| Build Quality (`L`, `C`, `Q` @ `1.59 MHz`, `k_m`) | Band-Wide Contrast med `(p10–p90)` |
| :--- | :---: |
| Binned `±1% L`, `±1% C0G`, `Q ≈ 78`, `k_m = 0.00` | **`17.2 dB`** `(8.4–26.6)` |
| Binned `±1% L`, `±1% C0G`, `Q ≈ 40`, `k_m = 0.00` | **`22.5 dB`** `(13.8–32.5)` |
| Typical `±2% L`, `±1% C0G`, `Q ≈ 78`, `k_m = 0.00` | **`15.2 dB`** `(5.1–27.6)` |
| Unbinned `±5% L`, `±1% C0G`, `Q ≈ 78`, `k_m = 0.00` | **`10.5 dB`** `(3.1–23.4)` |
| Binned `±1% L`, `±1% C0G`, `Q ≈ 78`, **`k_m = 0.01`** | **`3.7 dB`** `(2.2–7.2)` |
| Binned `±1% L`, `±1% C0G`, `Q ≈ 78`, **`k_m = 0.03`** | **`0.8 dB`** `(0.0–1.5)` |

## Quick-Start Build & Bring-Up Checklist

1. **Bin your inductors to `±1%`** before soldering (measure ~20 units at `1 MHz` on an LCR meter or single-cap NanoVNA jig and pick 13 matched cores). Use closed-flux toroids (`T50-6` / `T37-6`) or shielded RF inductors to hold `k_m << 0.01`.
2. **Stage 1 passives & ports:** Populate all `55 × 1.0 nF` C0G caps, `26 × 100 kΩ` resistors, `6 × 68 pF` taps, 13 inductors, `VOID0–3`, `DARK_RB1`, `JP_BIAS` (shunted to `GND`), and `T1/T2` + `J1/J2`.
3. **Stage 1 NanoVNA sweep (`1.05–1.76 MHz`):** Connect Port 1 to `J1 (H1)` and Port 2 to `J2 (H2)`. With all `VOID` jumpers open, `S21` stays down in the cage floor; shunt `VOID1` and watch twin upper peaks jump out at `~1.53 MHz` and `~1.64 MHz`. Probe `DARK_RB1` differentially (`CH1 − CH2` math, never clip ground to `N`) to verify the `1.533 MHz` null.
4. **Stage 2 dynamic hops (optional):** Remove `JP_BIAS` ground shunt and feed `+2.5 V` mid-rail bias. Wire CMOS analog switches across `VOID1`/`VOID2`, cap RF drive at `≤ ±1 V` differential, run `firmware/bucket_brigade.ino` on a Pico, and compare `HOP_NS = 4500` vs `1000`.

## Contributing

The most useful contribution right now is a real NanoVNA `S21` plot or scope capture from a built board. Open an issue and include your inductor binning tolerance and core type. Corrections to the solver, netlist or layout are welcome as pull requests. Run `python3 -m pytest sim/` before you submit.

## License

Hardware (`kicad/`, `gerbers/`, `docs/`, BOM and wiring docs) is under [CERN-OHL-P-2.0](LICENSE-HARDWARE). Software (`sim/`, `firmware/`, `spice/`) is under [MIT](LICENSE). [LICENSING.md](LICENSING.md) maps each file to its licence.

---

## Extensions & Application Modules

The core v0.1 board, KiCad project, and Gerbers above remain frozen. Self-contained extensions live under [`extensions/`](./extensions/):

| Extension | Description | Start Here |
| :--- | :--- | :--- |
| **Drone & Autonomy CRLH Steerable Radar Feed** | Push-pull rim balance (`ΔC* = Cc / √2`) closes the `0°` broadside stopband: `60.5 GHz` 8-element drone SIW radar (`67.3°` FOV, `9.7 cm` ΔR, `19.8 mm` wide), `79.0 GHz` automotive/corridor scaling (`45.2°` FOV, `15.2 mm` wide), **+** zero-respin `1.533 MHz` v0.1 E12 bench mod | [`extensions/crlh-steerable-feed/README.md`](./extensions/crlh-steerable-feed/README.md) |
