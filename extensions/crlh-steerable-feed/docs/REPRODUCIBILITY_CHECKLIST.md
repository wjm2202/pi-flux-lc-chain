# Contributor Reproducibility Checklist

Run one command from the archive root (or inside your `pi-flux-lc-chain` clone):

```bash
pip install -r extensions/crlh-steerable-feed/sim/requirements.txt
python3 extensions/crlh-steerable-feed/sim/run_all_tests.py
```

Expected passing checks:
- [x] `bench_1p533MHz_e12`: `f0` within 2.5% of `1.533 MHz`, `|S21| > -3 dB` at `f0`
- [x] `drone_60p5GHz_8el`: `f0 = 60.51 GHz` (`< 0.1%` error), `DeltaC* = 60.9 fF`, continuous backward-to-forward beam scan
- [x] `auto_79p0GHz_8el`: `f0 = 79.01 GHz` (`< 0.1%` error), `DeltaC* = 46.7 fF`, continuous backward-to-forward beam scan
- [x] All 10 RS-274X Gerber & Excellon drill layers verified inside `100.0 x 98.0 mm`
- [x] `BOM_JLCPCB.csv`, `CPL_JLCPCB.csv`, and `pi_flux_crlh_v01_bench.kicad_pcb` match 1:1 on all 48 designators
- [x] All 3 ngspice/LTspice netlists present and syntactically valid
- [x] MicroPython & Pico SDK C firmware verified on RP2040 `GPIO 2, 3, 4, 5`
