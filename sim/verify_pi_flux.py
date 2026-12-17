#!/usr/bin/env python3
"""Verify the 4-Diamond Pi-Flux Differential LC Chain (v0.1 Unified Release).
Reproduces:
  1. Exact eigenmodes & 26-node AC Y-matrix sweep (cage vs void + RB1 dark-node dip)
  2. 100-board Monte Carlo tolerance & stray mutual inductance (k_m) sweep
  3. Exact piecewise ODE transient traveling-void hops:
     - 4.0 us Hann burst @ 1.642 MHz (all switches OFF during burst)
     - Tuned uniform 4.5 / 4.5 us hops (0.1 us dead time)
     - Fast mistimed 1.0 / 1.0 us hops (frozen wake)

Requires: numpy, scipy (optional: matplotlib if --plot is passed)
Run:
  python3 verify_pi_flux.py
  python3 verify_pi_flux.py --plot slide2_reproduced.png
"""
import sys
import numpy as np
from scipy.linalg import expm

L0 = 4.7e-6
CC = 1.0e-9
RS = 0.6
R_ON = 2.0
N = 13  # 0..4: H0..H4, 5..8: RT0..RT3, 9..12: RB0..RB3
EDGES = []
for k in range(4):
    EDGES.extend([(k, 5+k, +1), (5+k, k+1, +1), (k, 9+k, +1), (9+k, k+1, -1)])

DEG = np.zeros(N, dtype=int)
for u, v, _ in EDGES:
    DEG[u] += 1
    DEG[v] += 1
C_TANK = np.array([1.0e-9 if d == 4 else 2.0e-9 for d in DEG])
F0 = 1.0 / (2.0 * np.pi * np.sqrt(L0 * 3.0e-9))


def build_Y(w, L_vals, Rs_vals, C_vals, Cp, Cn, r_void=None, k_m=0.0):
    Y = np.zeros((2*N, 2*N), dtype=complex)
    if k_m == 0.0:
        for i in range(N):
            yt = 1.0 / (1j * w * L_vals[i] + Rs_vals[i]) + 1j * w * C_vals[i]
            p, n = 2*i, 2*i+1
            Y[p, p] += yt + 1e-5
            Y[n, n] += yt + 1e-5
            Y[p, n] -= yt
            Y[n, p] -= yt
    else:
        Z_L = np.diag(1j * w * L_vals + Rs_vals)
        for i in range(4):
            m = k_m * np.sqrt(L_vals[i] * L_vals[i+1])
            Z_L[i, i+1] += 1j * w * m
            Z_L[i+1, i] += 1j * w * m
            mr = k_m * np.sqrt(L_vals[5+i] * L_vals[9+i])
            Z_L[5+i, 9+i] += 1j * w * mr
            Z_L[9+i, 5+i] += 1j * w * mr
        Y_L = np.linalg.inv(Z_L)
        for i in range(N):
            for j in range(N):
                val = Y_L[i, j] + (1j * w * C_vals[i] if i == j else 0.0)
                if val:
                    Y[2*i, 2*j] += val
                    Y[2*i+1, 2*j+1] += val
                    Y[2*i, 2*j+1] -= val
                    Y[2*i+1, 2*j] -= val
        for i in range(N):
            Y[2*i, 2*i] += 1e-5
            Y[2*i+1, 2*i+1] += 1e-5
    if r_void:
        for idx, rv in r_void.items():
            yv = 1.0 / rv
            Y[2*idx, 2*idx] += yv
            Y[2*idx+1, 2*idx+1] += yv
            Y[2*idx, 2*idx+1] -= yv
            Y[2*idx+1, 2*idx] -= yv
    for e_i, (u, v, s) in enumerate(EDGES):
        up, un, vp, vn = 2*u, 2*u+1, 2*v, 2*v+1
        ycp, ycn = 1j * w * Cp[e_i], 1j * w * Cn[e_i]
        if s == +1:
            Y[up, up] += ycp; Y[vp, vp] += ycp; Y[up, vp] -= ycp; Y[vp, up] -= ycp
            Y[un, un] += ycn; Y[vn, vn] += ycn; Y[un, vn] -= ycn; Y[vn, un] -= ycn
        else:
            Y[up, up] += ycp; Y[vn, vn] += ycp; Y[up, vn] -= ycp; Y[vn, up] -= ycp
            Y[un, un] += ycn; Y[vp, vp] += ycn; Y[un, vp] -= ycn; Y[vp, un] -= ycn
    return Y


def run_nominal_ac():
    freqs = np.linspace(1.05e6, 1.76e6, 711)
    Lv = np.full(N, L0)
    Rv = np.full(N, RS)
    Cp = np.full(len(EDGES), CC)
    I_vec = np.zeros(2*N, dtype=complex)
    I_vec[2] = 0.5e-3
    I_vec[3] = -0.5e-3
    h2_int, h2_vd, rb1_vd = np.zeros(len(freqs)), np.zeros(len(freqs)), np.zeros(len(freqs))
    for i, f in enumerate(freqs):
        w = 2 * np.pi * f
        vi = np.linalg.solve(build_Y(w, Lv, Rv, C_TANK, Cp, Cp, {6: 1e6}), I_vec)
        vv = np.linalg.solve(build_Y(w, Lv, Rv, C_TANK, Cp, Cp, {6: 1.0}), I_vec)
        h2_int[i] = abs(vi[4] - vi[5])
        h2_vd[i] = abs(vv[4] - vv[5])
        rb1_vd[i] = abs(vv[20] - vv[21])
    db = lambda x: 20 * np.log10(np.maximum(x, 1e-18))
    return freqs, db(h2_int), db(h2_vd), db(rb1_vd)


def run_mc(trials=100, ltol=0.01, ctol=0.01, rs=0.6, k_m=0.0, seed=42):
    rng = np.random.default_rng(seed)
    freqs = np.linspace(1.10e6, 1.75e6, 131)
    I_vec = np.zeros(2*N, dtype=complex)
    I_vec[2] = 0.5e-3
    I_vec[3] = -0.5e-3
    contrasts = []
    for _ in range(trials):
        Lv = L0 * (1 + rng.uniform(-ltol, ltol, N))
        Cv = C_TANK * (1 + rng.uniform(-ctol, ctol, N))
        Cp = CC * (1 + rng.uniform(-ctol, ctol, len(EDGES)))
        Cn = CC * (1 + rng.uniform(-ctol, ctol, len(EDGES)))
        Rv = np.full(N, rs)
        hi, hv = [], []
        for f in freqs:
            w = 2 * np.pi * f
            vi = np.linalg.solve(build_Y(w, Lv, Rv, Cv, Cp, Cn, {6: 1e6}, k_m), I_vec)
            vv = np.linalg.solve(build_Y(w, Lv, Rv, Cv, Cp, Cn, {6: 1.0}, k_m), I_vec)
            hi.append(abs(vi[4] - vi[5]))
            hv.append(abs(vv[4] - vv[5]))
        contrasts.append(20 * np.log10(max(hv) / max(hi)))
    return float(np.median(contrasts)), float(np.percentile(contrasts, 10)), float(np.percentile(contrasts, 90))


def run_transient(hops_us=(4.5, 4.5), dead_us=0.1, burst_us=4.0, f_drv=1.642e6,
                  t_end_us=15.5, rs=RS, r_on=R_ON, dt=10e-9):
    C_mat = np.zeros((N, N))
    for u, v, s in EDGES:
        C_mat[u, v] -= 0.5 * CC * s
        C_mat[v, u] -= 0.5 * CC * s
    for i in range(N):
        C_mat[i, i] = C_TANK[i] + 0.5 * DEG[i] * CC
    C_inv = np.linalg.inv(C_mat)

    def M_for(vn):
        G = np.full(N, 1.0 / 200e3)
        if vn is not None:
            G[vn] += 1.0 / r_on
        M = np.zeros((2*N, 2*N))
        M[:N, :N] = -C_inv @ np.diag(G)
        M[:N, N:] = -C_inv
        M[N:, :N] = (1.0 / L0) * np.eye(N)
        M[N:, N:] = -(rs / L0) * np.eye(N)
        return M

    t_b = burst_us * 1e-6
    h1, h2 = hops_us[0] * 1e-6, hops_us[1] * 1e-6
    d = dead_us * 1e-6
    s_off = expm(M_for(None) * dt)
    s_1 = expm(M_for(6) * dt)
    s_2 = expm(M_for(7) * dt)

    def steady_share(y_init, E0, win_us=2.5):
        ys = y_init.copy()
        eh_sum = np.zeros(5)
        for _ in range(int(round(win_us * 1e-6 / dt))):
            for h in range(5):
                eh_sum[h] += 0.5 * C_mat[h, h] * ys[h]**2 + 0.5 * L0 * ys[N+h]**2
            ys = s_off @ ys
        et = 0.5 * (y_init[:N] @ C_mat @ y_init[:N]) + 0.5 * L0 * np.sum(y_init[N:]**2)
        return eh_sum / eh_sum.sum() * 100.0, et / E0 * 100.0

    # Integrate full trajectory
    n_tot = int(round(t_end_us * 1e-6 / dt))
    ts = np.arange(n_tot + 1) * dt * 1e6
    v_h = np.zeros((n_tot + 1, 5))
    y = np.zeros(2*N)

    k_burst = int(round(t_b / dt))
    k_rt1 = int(round((t_b + h1) / dt))
    k_rt2 = int(round((t_b + h1 + d + h2) / dt))
    y_burst = y_rt1 = y_rt2 = None

    for k in range(n_tot + 1):
        v_h[k] = y[:5]
        if k == k_burst: y_burst = y.copy()
        if k == k_rt1:   y_rt1 = y.copy()
        if k == k_rt2:   y_rt2 = y.copy()
        if k == n_tot:
            break
        t = (k + 0.5) * dt
        if t < t_b:
            win = 0.5 * (1 - np.cos(2 * np.pi * t / t_b))
            u = np.zeros(2*N)
            u[:N] = C_inv[:, 1] * 1e-3 * win * np.sin(2 * np.pi * f_drv * t)
            y = s_off @ y + 0.5 * dt * (s_off @ u + u)
        elif t < t_b + h1:
            y = s_1 @ y
        elif t < t_b + h1 + d:
            y = s_off @ y
        elif t < t_b + h1 + d + h2:
            y = s_2 @ y
        else:
            y = s_off @ y

    E0 = 0.5 * (y_burst[:N] @ C_mat @ y_burst[:N]) + 0.5 * L0 * np.sum(y_burst[N:]**2)
    sh1, er1 = steady_share(y_rt1, E0)
    sh2, er2 = steady_share(y_rt2, E0)
    return ts, v_h, (sh1, er1), (sh2, er2)


def hub_envelope(ts_us, v_h, f_drv=1.642e6, burst_us=4.0):
    """Running RMS of each hub voltage over one drive period, as % of H1's RMS at burst end."""
    dt_us = ts_us[1] - ts_us[0]
    n_win = max(1, int(round(1e6 / f_drv / dt_us)))
    kernel = np.ones(n_win) / n_win
    env = np.sqrt(np.column_stack([np.convolve(v_h[:, h]**2, kernel, mode="same")
                                   for h in range(v_h.shape[1])]))
    k_ref = int(np.argmin(np.abs(ts_us - burst_us)))
    return env / env[k_ref, 1] * 100.0


def make_plot(path, ac, tuned, fast):
    """Redraw the two panels of docs/slide2_simulation_verified.png from solver output."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    freqs, h2_int, h2_vd, rb1_vd = ac
    fig, (ax_f, ax_t) = plt.subplots(1, 2, figsize=(16, 7))
    fig.suptitle("Pi-flux LC diamond chain: simulation verification (v0.1)\n"
                 f"L0 = {L0*1e6:.1f} uH, Cc = {CC*1e9:.1f} nF, Rs = {RS} Ohm "
                 "| plotted by sim/verify_pi_flux.py --plot")

    f_mhz = freqs / 1e6
    ax_f.plot(f_mhz, h2_vd, label="H2, RT1 voided (1 Ohm short)")
    ax_f.plot(f_mhz, rb1_vd, "--", label="RB1, opposite rim (RT1 voided)")
    ax_f.plot(f_mhz, h2_int, color="grey", label="H2, intact cage (RT1 open)")
    for f_mark in (1.533, 1.642):
        ax_f.axvline(f_mark, color="k", lw=0.5, ls=":")
    ax_f.set(title="Frequency domain: cage vs void (AC Y-matrix)", xlabel="Frequency (MHz)",
             ylabel="Differential node voltage (dBV @ 1 mA drive)", ylim=(-95, 5))
    ax_f.legend(loc="lower left")
    ax_f.grid(alpha=0.3)

    (ts_t, vh_t), (ts_f, vh_f) = tuned, fast
    env_t = hub_envelope(ts_t, vh_t)
    env_f = hub_envelope(ts_f, vh_f)
    ax_t.axvspan(0.0, 4.0, alpha=0.08, color="tab:blue", label="burst (all off)")
    ax_t.axvspan(4.0, 8.5, alpha=0.08, color="tab:green", label="RT1 void (4.5 us)")
    ax_t.axvspan(8.6, 13.1, alpha=0.08, color="tab:orange", label="RT2 void (4.5 us)")
    for h, colour in ((1, "tab:cyan"), (2, "tab:green"), (3, "gold")):
        ax_t.plot(ts_t, env_t[:, h], color=colour, label=f"H{h}, tuned (4.5 / 4.5 us)")
    ax_t.plot(ts_f, env_f[:, 1], "--", color="tab:red", label="H1, fast mistimed (1.0 / 1.0 us)")
    ax_t.set(title="Time domain: traveling void (4.0 us burst @ 1.642 MHz)", xlabel="Time (us)",
             ylabel="Hub RMS voltage envelope (% of post-burst H1)", xlim=(0, ts_t[-1]), ylim=(0, 115))
    ax_t.legend(loc="upper right", fontsize=8)
    ax_t.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def parse_args(argv):
    plot_path = None
    if "--plot" in argv:
        i = argv.index("--plot")
        if i + 1 >= len(argv):
            sys.exit("usage: verify_pi_flux.py [--plot OUTPUT.png]")
        plot_path = argv[i + 1]
    return plot_path


if __name__ == "__main__":
    plot_path = parse_args(sys.argv[1:])
    A = np.zeros((N, N))
    for u, v, s in EDGES:
        A[u, v] += s
        A[v, u] += s
    print(f"Base f0 = {F0/1e6:.4f} MHz | Z0 = {np.sqrt(L0/3e-9):.2f} Ohm")
    print("Intact freqs (MHz):", np.round(F0 / np.sqrt(1 - np.linalg.eigvalsh(A)/6.0) / 1e6, 4))

    freqs, h2_int, h2_vd, rb1_vd = run_nominal_ac()
    i_def = int(np.argmin(np.abs(freqs - 1.533e6)))
    i_blk = int(np.argmin(np.abs(freqs - 1.642e6)))
    print(f"\nNominal AC (Rs={RS} Ohm, 1 mA diff drive on H1):")
    print(f"  1.533 MHz defect: H2_void={h2_vd[i_def]:.1f} dBV, RB1_void={rb1_vd[i_def]:.1f} dBV "
          f"(dip={h2_vd[i_def]-rb1_vd[i_def]:.1f} dB below H2), H2_intact={h2_int[i_def]:.1f} dBV")
    print(f"  1.642 MHz bulk:   H2_void={h2_vd[i_blk]:.1f} dBV, RB1_void={rb1_vd[i_blk]:.1f} dBV "
          f"(RB1 peak-to-dip={rb1_vd[i_blk]-rb1_vd[i_def]:.1f} dB), H2_intact_max={h2_int.max():.1f} dBV")

    print("\nMonte Carlo Void-vs-Intact band contrast (n=100, 1.10-1.75 MHz):")
    for label, lt, ct, rs, km in [
        ("Binned ±1%, Q~78, km=0.00",   0.01, 0.01, 0.60, 0.00),
        ("Binned ±1%, Q~40, km=0.00",   0.01, 0.01, 1.18, 0.00),
        ("Typical ±2%, Q~78, km=0.00",  0.02, 0.01, 0.60, 0.00),
        ("Unbinned ±5%, Q~78, km=0.00", 0.05, 0.01, 0.60, 0.00),
        ("Binned ±1%, Q~78, km=0.01",   0.01, 0.01, 0.60, 0.01),
        ("Binned ±1%, Q~78, km=0.03",   0.01, 0.01, 0.60, 0.03),
    ]:
        med, p10, p90 = run_mc(100, lt, ct, rs, km)
        print(f"  {label:28s}: med {med:5.1f} dB (p10 {p10:5.1f}, p90 {p90:5.1f})")

    print("\nTransient Traveling-Void (4.0 us Hann burst @ 1.642 MHz, all switches OFF during burst):")
    ts_t, vh_t, (sh1_t, er1_t), (sh2_t, er2_t) = run_transient((4.5, 4.5))
    print(f"  Tuned (4.5 / 4.5 us) End RT1 (8.5 us):  H0..H4 % = {np.round(sh1_t, 1).tolist()} | E/E0 = {er1_t:.1f}%")
    print(f"  Tuned (4.5 / 4.5 us) End RT2 (13.1 us): H0..H4 % = {np.round(sh2_t, 1).tolist()} | E/E0 = {er2_t:.1f}%")
    ts_f, vh_f, (sh1_f, er1_f), (sh2_f, er2_f) = run_transient((1.0, 1.0))
    print(f"  Fast  (1.0 / 1.0 us) End RT1 (5.0 us):  H0..H4 % = {np.round(sh1_f, 1).tolist()} | E/E0 = {er1_f:.1f}%")
    print(f"  Fast  (1.0 / 1.0 us) End RT2 (6.1 us):  H0..H4 % = {np.round(sh2_f, 1).tolist()} | E/E0 = {er2_f:.1f}%")

    if plot_path:
        make_plot(plot_path, (freqs, h2_int, h2_vd, rb1_vd), (ts_t, vh_t), (ts_f, vh_f))
        print(f"\nPlot written to {plot_path}")
