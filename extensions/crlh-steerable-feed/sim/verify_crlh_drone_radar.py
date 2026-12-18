#!/usr/bin/env python3
"""
pi-flux-lc-chain: Reproducible CRLH Steerable Radar Feed Verification Suite
Copyright (c) 2026 Glen Osborne (New Zealand)

Verifies all three hardware/simulation targets:
  1. 1.533 MHz E12 Bench Mod (v0.1 2-layer FR-4 hardware, 8-cell ladder)
  2. 60.5 GHz 8-Element Drone Radar SIW CRLH Feed
  3. 79.0 GHz 8-Element Automotive Radar SIW CRLH Feed

Uses exact ABCD cascade transfer-matrix network analysis (no external SPICE binary required)
plus analytical balanced CRLH Dirac condition verification: DeltaC* = Cc / sqrt(2).
"""

import argparse
import json
import math
from pathlib import Path
import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MPL = True
except ImportError:
    HAS_MPL = False


MODELS = {
    "bench_1p533MHz_e12": {
        "label": "1.533 MHz E12 Bench Mod (v0.1 FR-4)",
        "n_cells": 8,
        "L_int": 4.7e-6,
        "L_end": 9.4e-6,
        "C_hub_int": 1.0e-9,
        "C_hub_end": 0.51e-9,
        "C_top_rim": 2.7e-9,
        "C_bot_rim": 1.33e-9,
        "Cc": 1.0e-9,
        "target_f0_Hz": 1.533e6,
        "f_sweep_Hz": (0.4e6, 4.0e6),
        "pitch_m": 0.010,  # 10 mm PCB cell pitch on 100x98mm board
        "R_loss": 0.15,
        "Z0": 50.0,
        "mode": "bench_e12",
    },
    "drone_60p5GHz_8el": {
        "label": "60.5 GHz Drone Radar (8-Element SIW)",
        "n_cells": 8,
        "L_int": 14.5e-12,
        "L_end": 29.0e-12,
        "C_hub_int": 366.0e-15,
        "C_hub_end": 183.0e-15,
        "C_hub_total": 538.0e-15,
        "Cc": 86.1e-15,
        "target_f0_Hz": 60.5e9,
        "f_sweep_Hz": (45.0e9, 78.0e9),
        "pitch_m": 2.48e-3,  # ~lambda_0 / 2 at 60.5 GHz
        "R_loss": 0.05,
        "Z0": 50.0,
        "mode": "mmwave_siw",
    },
    "auto_79p0GHz_8el": {
        "label": "79.0 GHz Automotive Radar (8-Element SIW)",
        "n_cells": 8,
        "L_int": 6.61e-12,
        "L_end": 13.2e-12,
        "C_hub_total": 660.6e-15,
        "Cc": 66.1e-15,
        "target_f0_Hz": 79.0e9,
        "f_sweep_Hz": (62.0e9, 98.0e9),
        "pitch_m": 1.90e-3,  # ~lambda_0 / 2 at 79.0 GHz
        "R_loss": 0.05,
        "Z0": 50.0,
        "mode": "mmwave_siw",
    },
}


def compute_balanced_parameters(cfg: dict) -> dict:
    """Compute exact balanced CRLH transition frequency and DeltaC* = Cc / sqrt(2)."""
    Cc = cfg["Cc"]
    delta_c_star = Cc / math.sqrt(2.0)
    L_int = cfg["L_int"]

    if cfg["mode"] == "bench_e12":
        # Rim asymmetry: (C_top - C_bot) / 2 approximates DeltaC*
        rim_delta = 0.5 * (cfg["C_top_rim"] - cfg["C_bot_rim"])
        # Effective shunt resonance capacitance for the E12 pi-flux unit cell
        # Equivalent parallel rim mean + hub baseline minus balanced offset
        c_mean_rim = 0.5 * (cfg["C_top_rim"] + cfg["C_bot_rim"])
        c_eff = (cfg["C_hub_int"] + c_mean_rim) - delta_c_star
        f0 = 1.0 / (2.0 * math.pi * math.sqrt(L_int * c_eff))
        rim_err_pct = 100.0 * abs(rim_delta - delta_c_star) / delta_c_star
        return {
            "delta_c_star_F": delta_c_star,
            "rim_delta_F": rim_delta,
            "rim_balance_error_pct": rim_err_pct,
            "C_eff_F": c_eff,
            "f0_computed_Hz": f0,
            "f0_error_pct": 100.0 * abs(f0 - cfg["target_f0_Hz"]) / cfg["target_f0_Hz"],
        }
    else:
        c_eff = cfg["C_hub_total"] - delta_c_star
        f0 = 1.0 / (2.0 * math.pi * math.sqrt(L_int * c_eff))
        return {
            "delta_c_star_F": delta_c_star,
            "C_eff_F": c_eff,
            "f0_computed_Hz": f0,
            "f0_error_pct": 100.0 * abs(f0 - cfg["target_f0_Hz"]) / cfg["target_f0_Hz"],
        }


def abcd_series(Z: complex) -> np.ndarray:
    return np.array([[1.0 + 0j, Z], [0j, 1.0 + 0j]], dtype=np.complex128)


def abcd_shunt(Y: complex) -> np.ndarray:
    return np.array([[1.0 + 0j, 0j], [Y, 1.0 + 0j]], dtype=np.complex128)


def simulate_network(cfg: dict, params: dict, n_pts: int = 401) -> dict:
    """Exact ABCD cascade simulation of the 8-cell CRLH ladder + Bloch phase & beam scan."""
    f_lo, f_hi = cfg["f_sweep_Hz"]
    freqs = np.linspace(f_lo, f_hi, n_pts)
    n_cells = cfg["n_cells"]
    Z0 = cfg["Z0"]
    Cc = cfg["Cc"]
    L_int = cfg["L_int"]
    L_end = cfg["L_end"]
    C_eff = params["C_eff_F"]
    R_loss = cfg["R_loss"]
    c0 = 299792458.0

    # Right-handed series inductance from balanced CRLH condition:
    # omega_se = 1 / sqrt(L_R * C_L) == omega_sh = 1 / sqrt(L_L * C_R)
    # => L_R = L_L * C_R / C_L = L_int * C_eff / Cc
    L_R = L_int * C_eff / Cc

    s21_db = np.zeros(n_pts)
    s11_db = np.zeros(n_pts)
    phase_deg = np.zeros(n_pts)
    beta_p = np.zeros(n_pts)
    scan_deg = np.zeros(n_pts)

    for idx, f in enumerate(freqs):
        w = 2.0 * math.pi * f
        Z_ser = R_loss + 1j * (w * L_R - 1.0 / (w * Cc))
        Y_sh_int = 1j * (w * C_eff - 1.0 / (w * L_int)) + 1.0 / 5000.0
        Y_sh_end = 1j * (w * (0.5 * C_eff) - 1.0 / (w * L_end)) + 1.0 / 10000.0

        # Unit-cell Bloch dispersion (symmetric T-cell)
        M_unit = abcd_series(0.5 * Z_ser) @ abcd_shunt(Y_sh_int) @ abcd_series(0.5 * Z_ser)
        cos_bp = np.real(0.5 * (M_unit[0, 0] + M_unit[1, 1]))
        cos_bp_clamped = float(np.clip(cos_bp, -1.0, 1.0))
        # Sign flips from negative (LH, f < f0) to positive (RH, f > f0) across Dirac point
        sign = -1.0 if f < params["f0_computed_Hz"] else 1.0
        bp = sign * math.acos(cos_bp_clamped)
        beta_p[idx] = bp

        # Leaky-wave beam scan angle theta = arcsin(beta / k0)
        k0 = w / c0
        sin_theta = (bp / cfg["pitch_m"]) / k0 if k0 > 0 else 0.0
        if abs(sin_theta) <= 1.0:
            scan_deg[idx] = math.degrees(math.asin(sin_theta))
        else:
            scan_deg[idx] = np.nan

        # Full 8-cell finite chain ABCD cascade
        M = np.eye(2, dtype=np.complex128)
        for cell in range(n_cells):
            Y_cell = Y_sh_end if (cell == 0 or cell == n_cells - 1) else Y_sh_int
            M = M @ abcd_series(0.5 * Z_ser) @ abcd_shunt(Y_cell) @ abcd_series(0.5 * Z_ser)

        A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
        denom = A + B / Z0 + C * Z0 + D
        S21 = 2.0 / denom
        S11 = (A + B / Z0 - C * Z0 - D) / denom

        s21_db[idx] = 20.0 * math.log10(max(abs(S21), 1e-12))
        s11_db[idx] = 20.0 * math.log10(max(abs(S11), 1e-12))
        phase_deg[idx] = math.degrees(np.angle(S21))

    # Sample metrics at f0
    i0 = int(np.argmin(np.abs(freqs - params["f0_computed_Hz"])))
    valid_scans = scan_deg[~np.isnan(scan_deg)]
    scan_min = float(np.min(valid_scans)) if len(valid_scans) else 0.0
    scan_max = float(np.max(valid_scans)) if len(valid_scans) else 0.0

    return {
        "freqs_Hz": freqs,
        "s21_db": s21_db,
        "s11_db": s11_db,
        "phase_deg": phase_deg,
        "beta_p_rad": beta_p,
        "scan_deg": scan_deg,
        "L_R_balanced_H": L_R,
        "S21_at_f0_dB": float(s21_db[i0]),
        "S11_at_f0_dB": float(s11_db[i0]),
        "beta_p_at_f0_rad": float(beta_p[i0]),
        "beam_scan_min_deg": scan_min,
        "beam_scan_max_deg": scan_max,
    }


def save_plots(name: str, cfg: dict, params: dict, sim: dict, out_dir: Path) -> str:
    if not HAS_MPL:
        return ""
    f_unit = 1e6 if cfg["target_f0_Hz"] < 1e9 else 1e9
    f_label = "MHz" if f_unit == 1e6 else "GHz"
    fx = sim["freqs_Hz"] / f_unit
    f0x = params["f0_computed_Hz"] / f_unit

    fig, axes = plt.subplots(3, 1, figsize=(8.5, 9.5), sharex=True)
    fig.suptitle(f"pi-flux-lc-chain | {cfg['label']}\nDirac Transition f0 = {f0x:.3f} {f_label} | DeltaC* = {params['delta_c_star_F']*1e15 if f_unit==1e9 else params['delta_c_star_F']*1e9:.2f} {'fF' if f_unit==1e9 else 'nF'}", fontsize=11, fontweight="bold")

    axes[0].plot(fx, sim["s21_db"], label="|S21| (dB)", color="#1f77b4", lw=1.8)
    axes[0].plot(fx, sim["s11_db"], label="|S11| (dB)", color="#d62728", lw=1.4, ls="--")
    axes[0].axvline(f0x, color="#2ca02c", ls=":", lw=1.4, label=f"f0 = {f0x:.3f} {f_label}")
    axes[0].set_ylabel("Magnitude (dB)")
    axes[0].set_ylim(-40, 2)
    axes[0].grid(True, alpha=0.35)
    axes[0].legend(loc="lower right", fontsize=8)

    axes[1].plot(fx, np.degrees(sim["beta_p_rad"]), color="#9467bd", lw=1.8, label="Bloch Phase beta*p (deg/cell)")
    axes[1].axhline(0, color="black", lw=0.8, alpha=0.6)
    axes[1].axvline(f0x, color="#2ca02c", ls=":", lw=1.4)
    axes[1].set_ylabel("beta * p (deg/cell)")
    axes[1].grid(True, alpha=0.35)
    axes[1].legend(loc="upper left", fontsize=8)

    axes[2].plot(fx, sim["scan_deg"], color="#ff7f0e", lw=1.8, label="Beam Scan Angle theta(f)")
    axes[2].axhline(0, color="black", lw=0.8, alpha=0.6)
    axes[2].axvline(f0x, color="#2ca02c", ls=":", lw=1.4)
    axes[2].set_ylabel("Beam Angle (deg)")
    axes[2].set_xlabel(f"Frequency ({f_label})")
    axes[2].grid(True, alpha=0.35)
    axes[2].legend(loc="upper left", fontsize=8)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = out_dir / f"{name}_verification.png"
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    return str(out_png.name)


def main():
    parser = argparse.ArgumentParser(description="Verify pi-flux-lc-chain CRLH steerable radar models.")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).parent / "expected_outputs")
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary = {}
    all_passed = True

    print("=" * 78)
    print("pi-flux-lc-chain CRLH Steerable Radar Feed — Reproducible Verification Suite")
    print("Copyright (c) 2026 Glen Osborne (New Zealand)")
    print("=" * 78)

    for key, cfg in MODELS.items():
        params = compute_balanced_parameters(cfg)
        sim = simulate_network(cfg, params)
        plot_file = "" if args.no_plots else save_plots(key, cfg, params, sim, args.out_dir)

        # Pass criteria: f0 within 2.5% of target, passband transmission > -3 dB at f0
        passed = (params["f0_error_pct"] < 2.5) and (sim["S21_at_f0_dB"] > -3.0)
        all_passed = all_passed and passed

        scale = 1e6 if cfg["target_f0_Hz"] < 1e9 else 1e9
        unit = "MHz" if scale == 1e6 else "GHz"
        print(f"\n[{key}] {cfg['label']}")
        print(f"  Target f0       : {cfg['target_f0_Hz']/scale:.3f} {unit}")
        print(f"  Computed f0     : {params['f0_computed_Hz']/scale:.3f} {unit} (err {params['f0_error_pct']:.3f}%)")
        print(f"  Balanced dC*    : {params['delta_c_star_F']:.4e} F  (Cc / sqrt(2))")
        print(f"  S21 @ f0        : {sim['S21_at_f0_dB']:.2f} dB | S11 @ f0 : {sim['S11_at_f0_dB']:.2f} dB")
        print(f"  Beam Scan Range : {sim['beam_scan_min_deg']:+.1f} deg -> {sim['beam_scan_max_deg']:+.1f} deg")
        print(f"  Status          : {'PASS' if passed else 'FAIL'}")

        summary[key] = {
            "label": cfg["label"],
            "target_f0_Hz": cfg["target_f0_Hz"],
            "computed_f0_Hz": params["f0_computed_Hz"],
            "f0_error_pct": round(params["f0_error_pct"], 4),
            "delta_c_star_F": params["delta_c_star_F"],
            "C_eff_F": params["C_eff_F"],
            "L_R_balanced_H": sim["L_R_balanced_H"],
            "S21_at_f0_dB": round(sim["S21_at_f0_dB"], 3),
            "S11_at_f0_dB": round(sim["S11_at_f0_dB"], 3),
            "beam_scan_min_deg": round(sim["beam_scan_min_deg"], 2),
            "beam_scan_max_deg": round(sim["beam_scan_max_deg"], 2),
            "plot_file": plot_file,
            "passed": passed,
        }

    report_path = args.out_dir / "simulation_metrics.json"
    report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved verification metrics to: {report_path}")
    print("=" * 78)
    raise SystemExit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
