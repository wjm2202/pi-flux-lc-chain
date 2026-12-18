#!/usr/bin/env python3
"""
End-to-end reproducibility & hardware integrity test suite for pi-flux-lc-chain CRLH extension.
Validates:
  1. Physics & RF verification suite (1.533 MHz, 60.5 GHz, 79.0 GHz)
  2. Gerber RS-274X headers/footers & 100.0 x 98.0 mm board bounds
  3. BOM / CPL / KiCad PCB 1:1 designator consistency
  4. SPICE netlist presence & syntax checks
  5. RP2040/Pico firmware GPIO 2-5 pin mapping verification
"""

import csv
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

EXT_DIR = Path(__file__).resolve().parent.parent


def test_simulation():
    script = EXT_DIR / "sim" / "verify_crlh_drone_radar.py"
    res = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert res.returncode == 0, f"Simulation failed:\n{res.stdout}\n{res.stderr}"
    metrics = json.loads((EXT_DIR / "sim" / "expected_outputs" / "simulation_metrics.json").read_text())
    for k in ("bench_1p533MHz_e12", "drone_60p5GHz_8el", "auto_79p0GHz_8el"):
        assert metrics[k]["passed"], f"Model {k} failed verification"
    return {"status": "PASS", "models_verified": list(metrics.keys()), "metrics": metrics}


def test_gerbers():
    gdir = EXT_DIR / "gerbers"
    required = [
        "pi_flux_crlh_v01-F_Cu.gtl",
        "pi_flux_crlh_v01-B_Cu.gbl",
        "pi_flux_crlh_v01-F_Mask.gts",
        "pi_flux_crlh_v01-B_Mask.gbs",
        "pi_flux_crlh_v01-F_Silkscreen.gto",
        "pi_flux_crlh_v01-B_Silkscreen.gbo",
        "pi_flux_crlh_v01-Edge_Cuts.gm1",
        "pi_flux_crlh_v01-PTH.drl",
        "pi_flux_crlh_v01-NPTH.drl",
        "pi_flux_crlh_v01-job.gbrjob",
        "jlcpcb_gerbers_v01_bench.zip",
    ]
    for fn in required:
        p = gdir / fn
        assert p.exists() and p.stat().st_size > 0, f"Missing or empty Gerber artifact: {fn}"

    # Verify RS-274X format & coordinates within 100x98 mm
    coord_re = re.compile(r"X(-?\d+)Y(-?\d+)")
    for fn in required[:7]:
        txt = (gdir / fn).read_text()
        assert "%FSLAX46Y46*%" in txt and "%MOMM*%" in txt and "M02*" in txt, f"Invalid RS-274X in {fn}"
        for mx, my in coord_re.findall(txt):
            x_mm, y_mm = int(mx) / 1e6, int(my) / 1e6
            assert -0.1 <= x_mm <= 100.1 and -0.1 <= y_mm <= 98.1, f"Out-of-bounds coord ({x_mm},{y_mm}) in {fn}"

    with zipfile.ZipFile(gdir / "jlcpcb_gerbers_v01_bench.zip", "r") as zf:
        names = set(zf.namelist())
        assert set(required[:10]).issubset(names), "JLCPCB Gerber ZIP missing layers"

    return {"status": "PASS", "gerber_files": len(required), "board_mm": [100.0, 98.0]}


def test_bom_cpl_kicad():
    bom_path = EXT_DIR / "fab_jlcpcb" / "BOM_JLCPCB.csv"
    cpl_path = EXT_DIR / "fab_jlcpcb" / "CPL_JLCPCB.csv"
    pcb_path = EXT_DIR / "kicad" / "pi_flux_crlh_v01_bench.kicad_pcb"

    bom_refs = set()
    with bom_path.open() as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split():
                bom_refs.add(r.strip())

    cpl_refs = set()
    with cpl_path.open() as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    pcb_txt = pcb_path.read_text()
    pcb_refs = set(re.findall(r'\(property "Reference" "([^"]+)"', pcb_txt))

    assert bom_refs == cpl_refs == pcb_refs, (
        f"Designator mismatch! BOM={len(bom_refs)}, CPL={len(cpl_refs)}, PCB={len(pcb_refs)}"
    )
    return {"status": "PASS", "component_count": len(bom_refs)}


def test_spice_and_firmware():
    spice_files = [
        "crlh_bench_1p533MHz_e12.cir",
        "crlh_drone_60p5GHz_8el.cir",
        "crlh_auto_79p0GHz_8el.cir",
    ]
    for sf in spice_files:
        txt = (EXT_DIR / "spice" / sf).read_text()
        assert ".ac " in txt and ".end" in txt, f"Invalid SPICE deck: {sf}"

    py_fw = (EXT_DIR / "firmware" / "crlh_beam_controller.py").read_text()
    c_fw = (EXT_DIR / "firmware" / "crlh_beam_controller.c").read_text()
    assert "2, 3, 4, 5" in py_fw and "2, 3, 4, 5" in c_fw, "RP2040 GPIO 2-5 mapping missing"
    return {"status": "PASS", "spice_decks": len(spice_files), "firmware_targets": ["MicroPython", "Pico-SDK-C"]}


def main():
    report = {
        "simulation": test_simulation(),
        "gerbers": test_gerbers(),
        "bom_cpl_kicad": test_bom_cpl_kicad(),
        "spice_and_firmware": test_spice_and_firmware(),
    }
    out_file = EXT_DIR / "sim" / "expected_outputs" / "VERIFICATION_REPORT.json"
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("ALL REPRODUCIBILITY CHECKS PASSED:")
    for k, v in report.items():
        print(f"  - {k}: {v['status']}")
    print(f"Report written to {out_file}")


if __name__ == "__main__":
    main()
