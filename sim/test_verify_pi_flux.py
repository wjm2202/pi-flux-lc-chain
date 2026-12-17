"""Regression tests: the solver must keep reproducing the numbers published in README.md.

Run from the repo root:  python3 -m pytest sim/
"""
import os
import subprocess
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import verify_pi_flux as v  # noqa: E402

SCRIPT = os.path.join(os.path.dirname(__file__), "verify_pi_flux.py")


def test_eigenfrequencies_match_readme_table():
    A = np.zeros((v.N, v.N))
    for a, b, s in v.EDGES:
        A[a, b] += s
        A[b, a] += s
    freqs = np.unique(np.round(v.F0 / np.sqrt(1 - np.linalg.eigvalsh(A) / 6.0) / 1e6, 4))
    assert freqs.tolist() == [1.1608, 1.2057, 1.3403, 1.5331, 1.6416]


def test_nominal_ac_defect_and_dark_dip():
    freqs, h2_int, h2_vd, rb1_vd = v.run_nominal_ac()
    i_def = int(np.argmin(np.abs(freqs - 1.533e6)))
    i_blk = int(np.argmin(np.abs(freqs - 1.642e6)))
    assert round(h2_vd[i_def], 1) == -8.2
    assert round(rb1_vd[i_def], 1) == -25.7
    assert round(h2_vd[i_def] - rb1_vd[i_def], 1) == 17.5
    assert round(h2_vd[i_blk], 1) == -6.5
    assert round(rb1_vd[i_blk] - rb1_vd[i_def], 1) == 19.4


def test_tuned_and_fast_hops():
    _, _, (sh1, er1), (sh2, er2) = v.run_transient((4.5, 4.5))
    assert round(sh1[2], 1) == 96.4 and round(er1, 1) == 47.1
    assert round(sh2[3], 1) == 86.6 and round(er2, 1) == 19.4
    _, _, _, (shf, erf) = v.run_transient((1.0, 1.0))
    assert round(shf[1], 1) == 82.8 and round(erf, 1) == 67.4


def test_monte_carlo_binned_baseline():
    med, p10, p90 = v.run_mc(100, 0.01, 0.01, 0.60, 0.0)
    assert (round(med, 1), round(p10, 1), round(p90, 1)) == (17.2, 8.4, 26.6)


def test_hub_envelope_is_normalised_to_h1_at_burst_end():
    ts, v_h, _, _ = v.run_transient((4.5, 4.5))
    ts_us = ts
    env = v.hub_envelope(ts_us, v_h)
    k_ref = int(np.argmin(np.abs(ts_us - 4.0)))
    assert env[k_ref, 1] == pytest.approx(100.0)
    assert np.all(env >= 0)


def test_plot_flag_writes_png(tmp_path):
    pytest.importorskip("matplotlib")
    out = tmp_path / "slide2_reproduced.png"
    res = subprocess.run([sys.executable, SCRIPT, "--plot", str(out)],
                         capture_output=True, text=True, timeout=600)
    assert res.returncode == 0, res.stderr
    assert "Plot written to" in res.stdout
    with open(out, "rb") as fh:
        assert fh.read(8) == b"\x89PNG\r\n\x1a\n"
    assert out.stat().st_size > 20_000


def test_plot_flag_without_path_fails_cleanly():
    res = subprocess.run([sys.executable, SCRIPT, "--plot"],
                         capture_output=True, text=True, timeout=60)
    assert res.returncode != 0
    assert "usage" in res.stderr
