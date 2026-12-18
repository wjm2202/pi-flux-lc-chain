#!/usr/bin/env python3
"""Verify the Drone & Autonomy Pi-Flux CRLH Steerable Radar Feed (v0.1 Extension).

Reproduces:
  1. Exact balanced CRLH condition: dC* = Cc / sqrt(2) (zero broadside open stopband)
  2. 60.5 GHz 8-element (7-diamond) 50-Ohm SIW drone radar (57-64 GHz, kappa=0.16, Q=300)
  3. 79.0 GHz 8-element (7-diamond) 50-Ohm SIW automotive radar (77-81 GHz, kappa=0.10, Q=300)
  4. 100-board Monte Carlo pointing-error robustness (+/-1% L/C, k_m = 0..0.02)
  5. 60.5 GHz drone obstacle-avoidance link budget (incl. 15 dB/km O2 absorption)
  6. 1.533 MHz zero-respin E12/E24 bench mod for the v0.1 PCB (2.7 nF / 1.3 nF / 9.4 uH / 180 Ohm)
  7. Optional 4-panel verification graphic (--plot crlh_drone_radar_verified.png)

Requires: numpy (optional: matplotlib when --plot is passed)
Run:
  python3 verify_crlh_drone_radar.py
  python3 verify_crlh_drone_radar.py --plot crlh_drone_radar_verified.png
"""
import sys
import numpy as np


def bloch_zb_broadside(f_b, C_tot, kappa):
    """Exact lossless Bloch impedance Z_B at the balanced broadside transition f_b."""
    f0 = f_b * np.sqrt(1.0 - kappa / np.sqrt(2.0))
    w0 = 2.0 * np.pi * f0
    L0 = 1.0 / (w0**2 * C_tot)
    Cc = kappa * C_tot
    dC = Cc / np.sqrt(2.0)
    w = 2.0 * np.pi * (f_b * 1.0005)
    Y_h  = 1j * w * C_tot + 1.0 / (1j * w * L0)
    Y_rt = 1j * w * (C_tot + dC) + 1.0 / (1j * w * L0)
    Y_rb = 1j * w * (C_tot - dC) + 1.0 / (1j * w * L0)
    yc2 = (1j * w * Cc / 2.0)**2
    Y11_n = 0.5 * Y_h * Y_rt * Y_rb - yc2 * (Y_rb + Y_rt)
    Y12_n = -yc2 * (Y_rb - Y_rt)
    A = -Y11_n / Y12_n
    B = -(Y_rt * Y_rb) / Y12_n
    disc = np.sqrt(A**2 - 1.0 + 0j)
    Z_B = B / disc
    if Z_B.real < 0:
        Z_B = -Z_B
    return float(Z_B.real)


def solve_chain_explicit(freqs, n_diamonds, L_arr, Rs_arr, C_arr, Cc, R_load, k_m=0.0):
    """Exact differential nodal admittance solve for an n_diamonds half-cell-matched chain."""
    n_hub = n_diamonds + 1
    N = n_hub + 2 * n_diamonds
    edges = []
    for k in range(n_diamonds):
        rt, rb = n_hub + k, n_hub + n_diamonds + k
        edges.extend([(k, rt, +1), (rt, k + 1, +1), (k, rb, +1), (rb, k + 1, -1)])
    C_mat = np.zeros((N, N))
    for u, v, s in edges:
        C_mat[u, v] -= 0.5 * Cc * s
        C_mat[v, u] -= 0.5 * Cc * s
        C_mat[u, u] += 0.5 * Cc
        C_mat[v, v] += 0.5 * Cc
    for i in range(N):
        C_mat[i, i] += C_arr[i]

    freqs = np.atleast_1d(freqs)
    V_hubs = np.zeros((len(freqs), n_hub), dtype=complex)
    S11_db = np.zeros(len(freqs))
    S21_db = np.zeros(len(freqs))
    for fi, f in enumerate(freqs):
        w = 2.0 * np.pi * f
        if k_m == 0.0:
            Y_L = np.diag(1.0 / (Rs_arr + 1j * w * L_arr))
        else:
            Z_L = np.diag(Rs_arr + 1j * w * L_arr)
            for k in range(n_diamonds):
                m = k_m * np.sqrt(L_arr[k] * L_arr[k + 1])
                Z_L[k, k + 1] += 1j * w * m
                Z_L[k + 1, k] += 1j * w * m
                rt, rb = n_hub + k, n_hub + n_diamonds + k
                mr = k_m * np.sqrt(L_arr[rt] * L_arr[rb])
                Z_L[rt, rb] += 1j * w * mr
                Z_L[rb, rt] += 1j * w * mr
            Y_L = np.linalg.inv(Z_L)
        Y = 1j * w * C_mat + Y_L
        Y[0, 0] += 1.0 / R_load
        Y[n_hub - 1, n_hub - 1] += 1.0 / R_load
        I = np.zeros(N, dtype=complex)
        I[0] = 1.0 / R_load
        V = np.linalg.solve(Y, I)
        V_hubs[fi] = V[:n_hub]
        S11_db[fi] = 20.0 * np.log10(max(abs(2.0 * V[0] - 1.0), 1e-12))
        S21_db[fi] = 20.0 * np.log10(max(abs(2.0 * V[n_hub - 1]), 1e-12))
    return V_hubs, S11_db, S21_db


def scaled_8elem_params(f_b, kappa, Q0=300.0, Z_target=50.0):
    zb_u = bloch_zb_broadside(f_b, 1.0, kappa)
    C_tot = zb_u / Z_target
    f0 = f_b * np.sqrt(1.0 - kappa / np.sqrt(2.0))
    w0 = 2.0 * np.pi * f0
    L0 = 1.0 / (w0**2 * C_tot)
    Cc = kappa * C_tot
    dC = Cc / np.sqrt(2.0)
    Rs = (w0 * L0) / Q0
    L_arr = np.array([2.0 * L0 if i in (0, 7) else L0 for i in range(22)])
    Rs_arr = np.array([2.0 * Rs if i in (0, 7) else Rs for i in range(22)])
    C_act = np.array([
        0.5 * C_tot - Cc if i in (0, 7)
        else (C_tot - 2.0 * Cc if i < 8 else ((C_tot - Cc) + dC if i < 15 else (C_tot - Cc) - dC))
        for i in range(22)
    ])
    C_mute = np.array([
        0.5 * C_tot - Cc if i in (0, 7)
        else (C_tot - 2.0 * Cc if i < 8 else (C_tot - Cc))
        for i in range(22)
    ])
    return dict(f_b=f_b, f0=f0, L0=L0, C_tot=C_tot, Cc=Cc, dC=dC, Rs=Rs,
                L_arr=L_arr, Rs_arr=Rs_arr, C_act=C_act, C_mute=C_mute)


def v01_bench_e12_params():
    L_e12 = np.array([9.4e-6 if i in (0, 4) else 4.7e-6 for i in range(13)])
    Rs_e12 = np.array([1.2 if i in (0, 4) else 0.6 for i in range(13)])
    C_e12 = np.array([
        0.5e-9 if i in (0, 4)
        else (1.0e-9 if i in (1, 2, 3) else (2.7e-9 if i in (5, 6, 7, 8) else 1.3e-9))
        for i in range(13)
    ])
    C_mute = np.array([
        0.5e-9 if i in (0, 4) else (1.0e-9 if i in (1, 2, 3) else 2.0e-9)
        for i in range(13)
    ])
    return dict(L_arr=L_e12, Rs_arr=Rs_e12, C_act=C_e12, C_mute=C_mute, Cc=1.0e-9, R_load=180.0)


def radar_rmax(rcs_m2, pt_dbm=12.0, g_dbi=12.7, nf_db=12.0, t_dwell=2.0e-3,
               snr_db=13.0, l_sys_db=3.0, f_hz=60.5e9, o2_db_per_m_2way=0.030):
    lam = 3e8 / f_hz
    pt = 10.0**((pt_dbm - 30.0) / 10.0)
    g = 10.0**(g_dbi / 10.0)
    f_l = 10.0**(nf_db / 10.0)
    l_s = 10.0**(l_sys_db / 10.0)
    sn = 10.0**(snr_db / 10.0)
    kB, T0 = 1.380649e-23, 290.0
    R = ((pt * g**2 * lam**2 * rcs_m2 * t_dwell) / (((4.0 * np.pi)**3) * kB * T0 * f_l * l_s * sn))**0.25
    for _ in range(6):
        l_atm = 10.0**(o2_db_per_m_2way * R / 10.0)
        R = ((pt * g**2 * lam**2 * rcs_m2 * t_dwell) / (((4.0 * np.pi)**3) * kB * T0 * f_l * l_s * l_atm * sn))**0.25
    return float(R)


def make_plot(out_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.gridspec as gridspec

    dp = scaled_8elem_params(60.5e9, 0.16, Q0=300.0, Z_target=50.0)
    bp = v01_bench_e12_params()

    fs_60 = np.linspace(56.5e9, 64.5e9, 401)
    Vh_60, s11_60, s21_60 = solve_chain_explicit(fs_60, 7, dp["L_arr"], dp["Rs_arr"], dp["C_act"], dp["Cc"], 50.0)
    _, _, s21_60m = solve_chain_explicit(fs_60, 7, dp["L_arr"], dp["Rs_arr"], dp["C_mute"], dp["Cc"], 50.0)
    dphi_60 = np.array([np.mean([np.degrees(np.angle(Vh_60[fi, k + 1] / Vh_60[fi, k])) for k in range(7)])
                        for fi in range(len(fs_60))])

    fs_b = np.linspace(1.30e6, 1.78e6, 481)
    Vh_b, s11_b, s21_b = solve_chain_explicit(fs_b, 4, bp["L_arr"], bp["Rs_arr"], bp["C_act"], bp["Cc"], bp["R_load"])
    _, _, s21_bm = solve_chain_explicit(fs_b, 4, bp["L_arr"], bp["Rs_arr"], bp["C_mute"], bp["Cc"], bp["R_load"])
    dphi_b = np.array([np.mean([np.degrees(np.angle(Vh_b[fi, k + 1] / Vh_b[fi, k])) for k in range(4)])
                       for fi in range(len(fs_b))])

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#334155", "axes.linewidth": 1.1})
    fig = plt.figure(figsize=(16, 10.5), dpi=150, facecolor="#0b101b")
    gs = gridspec.GridSpec(2, 2, left=0.06, right=0.955, top=0.875, bottom=0.085, wspace=0.22, hspace=0.31)
    ax1 = fig.add_subplot(gs[0, 0], facecolor="#111827")
    ax2 = fig.add_subplot(gs[0, 1], facecolor="#111827")
    ax3 = fig.add_subplot(gs[1, 0], facecolor="#111827")
    ax4 = fig.add_subplot(gs[1, 1], facecolor="#111827")

    fig.text(0.5, 0.955, "DRONE & AUTONOMY π-FLUX CRLH RADAR FEED — SIMULATION VERIFICATION (v0.1 EXT)",
             ha="center", va="center", color="#f8fafc", fontsize=17.0, fontweight="bold")
    fig.text(0.5, 0.918, "Exact Balance ΔC* = Cc / √2  |  60.5 GHz 8-Element SIW Drone Radar (κ = 0.16, Q = 300, 50 Ω) + 1.533 MHz v0.1 Bench Mod",
             ha="center", va="center", color="#94a3b8", fontsize=10.6)

    # Panel A: 60.5 GHz Far-Field Patterns
    thetas = np.linspace(-70, 70, 1401)
    k_idx = np.arange(8)[:, None]
    i_605 = int(np.argmin(np.abs(fs_60 - 60.5e9)))
    af_ref = np.max(np.abs(np.sum(Vh_60[i_605][:, None] * np.exp(1j * k_idx * np.pi * np.sin(np.radians(thetas))[None, :]), axis=0)))

    ax1.grid(True, color="#1e293b", ls="--", lw=0.75)
    ax1.set_axisbelow(True)
    ax1.axvline(0.0, color="#475569", lw=1.0, ls=":")
    for f_g, col, lbl in [
        (57.0, "#38bdf8", "57.0 GHz (-29.7°)"),
        (59.0, "#22d3ee", "59.0 GHz (-12.2°)"),
        (60.5, "#00e676", "60.5 GHz (0.0° Broadside)"),
        (62.0, "#fbbf24", "62.0 GHz (+12.9°)"),
        (64.0, "#fb7185", "64.0 GHz (+37.6°)"),
    ]:
        ii = int(np.argmin(np.abs(fs_60 - f_g * 1e9)))
        af = np.abs(np.sum(Vh_60[ii][:, None] * np.exp(1j * k_idx * np.pi * np.sin(np.radians(thetas))[None, :]), axis=0))
        af_db = 20.0 * np.log10(af / af_ref + 1e-18)
        ax1.plot(thetas, af_db, color=col, lw=2.3 if f_g == 60.5 else 1.9, label=lbl, zorder=5 if f_g == 60.5 else 4)

    ax1.set_xlim(-65, 65)
    ax1.set_ylim(-30, 5.2)
    ax1.set_xlabel("Azimuth Angle θ (degrees, d = λ/2 = 2.48 mm)", color="#cbd5e1", fontsize=10.2)
    ax1.set_ylabel("Normalized Array Factor (dB rel. 60.5 GHz)", color="#cbd5e1", fontsize=10.2)
    ax1.set_title("A. 60.5 GHz DRONE SCAN: 67.3° FOV THROUGH 0° BROADSIDE", color="#e2e8f0", fontsize=11.2, fontweight="bold", pad=8)
    ax1.tick_params(colors="#94a3b8", labelsize=9)
    ax1.legend(loc="lower left", frameon=True, facecolor="#0f172a", edgecolor="#334155", fontsize=8.3, labelcolor="#e2e8f0")
    ax1.text(0.02, 0.96, "Zero broadside stopband\n19.8 mm total aperture\nHPBW = 12.8° @ 0°",
             transform=ax1.transAxes, ha="left", va="top", color="#86efac", fontsize=8.4, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#0f172a", edgecolor="#065f46", lw=0.9))

    # Panel B: 60.5 GHz S-Params & Phase
    ax2.grid(True, color="#1e293b", ls="--", lw=0.75)
    ax2.set_axisbelow(True)
    ax2.axvspan(57.0, 64.0, color="#0f766e", alpha=0.10, zorder=0)
    l1, = ax2.plot(fs_60 / 1e9, s21_60, color="#00e5ff", lw=2.3, label="S21 Active (Balanced ΔC*)")
    l2, = ax2.plot(fs_60 / 1e9, s11_60, color="#fbbf24", lw=2.0, ls="--", label="S11 Active (50 Ω ref)")
    l3, = ax2.plot(fs_60 / 1e9, np.clip(s21_60m, -58, 0), color="#94a3b8", lw=1.7, ls=":", label="S21 Muted (u = 0, <-200 dB)")
    ax2.set_xlim(56.5, 64.5)
    ax2.set_ylim(-59, 3)
    ax2.set_xlabel("Frequency (GHz, Shaded = 57–64 GHz Unlicensed V-Band)", color="#cbd5e1", fontsize=10.2)
    ax2.set_ylabel("S-Parameters (dB)", color="#cbd5e1", fontsize=10.2)
    ax2.set_title("B. 60.5 GHz 50 Ω MATCH, LOSS & SWITCHLESS MUTE", color="#e2e8f0", fontsize=11.2, fontweight="bold", pad=8)
    ax2.tick_params(colors="#94a3b8", labelsize=9)

    ax2b = ax2.twinx()
    l4, = ax2b.plot(fs_60 / 1e9, dphi_60, color="#f472b6", lw=1.9, alpha=0.9, label="Avg Phase / Cell Δφ (°)")
    ax2b.axhline(0.0, color="#f472b6", lw=0.8, ls=":", alpha=0.5)
    ax2b.set_ylim(-145, 145)
    ax2b.set_ylabel("Phase Shift / Cell Δφ (deg)", color="#f472b6", fontsize=10.0)
    ax2b.tick_params(axis="y", colors="#f472b6", labelsize=9)
    ax2b.spines["right"].set_color("#f472b6")

    ax2.annotate("Broadside Match\nS11 = -54.4 dB @ 60.5 GHz",
                 xy=(60.5, -54.4), xytext=(62.3, -52.5),
                 color="#fbbf24", fontsize=8.3, fontweight="bold", ha="center",
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="#0f172a", edgecolor="#78350f", lw=0.9),
                 arrowprops=dict(arrowstyle="->", color="#fbbf24", lw=1.2))
    ax2.legend(handles=[l1, l2, l3, l4], loc="lower left", frameon=True, facecolor="#0f172a",
               edgecolor="#334155", fontsize=7.9, labelcolor="#e2e8f0")

    # Panel C: 1.533 MHz v0.1 E12 Bench Mod
    i_153 = int(np.argmin(np.abs(fs_b - 1.533e6)))
    ax3.grid(True, color="#1e293b", ls="--", lw=0.75)
    ax3.set_axisbelow(True)
    c1, = ax3.plot(fs_b / 1e6, s21_b, color="#38bdf8", lw=2.3, label="S21 Active (2.7 nF / 1.3 nF E12)")
    c2, = ax3.plot(fs_b / 1e6, s11_b, color="#fb923c", lw=2.0, ls="--", label="S11 Active (180 Ω ends)")
    c3, = ax3.plot(fs_b / 1e6, np.clip(s21_bm, -58, 0), color="#94a3b8", lw=1.7, ls=":", label="S21 Muted (2.0 nF / 2.0 nF)")
    ax3.set_xlim(1.30, 1.78)
    ax3.set_ylim(-59, 3)
    ax3.set_xlabel("Frequency (MHz, Bench NanoVNA Sweep)", color="#cbd5e1", fontsize=10.2)
    ax3.set_ylabel("S-Parameters (dB)", color="#cbd5e1", fontsize=10.2)
    ax3.set_title("C. 1.533 MHz v0.1 BENCH MOD (E12 CAPS, ZERO NEW PCB)", color="#e2e8f0", fontsize=11.2, fontweight="bold", pad=8)
    ax3.tick_params(colors="#94a3b8", labelsize=9)

    ax3b = ax3.twinx()
    c4, = ax3b.plot(fs_b / 1e6, dphi_b, color="#a78bfa", lw=2.0, label="Avg Phase / Cell Δφ (°)")
    ax3b.axhline(0.0, color="#a78bfa", lw=0.8, ls=":", alpha=0.5)
    ax3b.set_ylim(-135, 135)
    ax3b.set_ylabel("Phase Shift / Cell Δφ (deg)", color="#a78bfa", fontsize=10.0)
    ax3b.tick_params(axis="y", colors="#a78bfa", labelsize=9)
    ax3b.spines["right"].set_color("#a78bfa")

    ax3.annotate("0° Broadside Crossing\n1.533 MHz (S21 = -2.6 dB)",
                 xy=(1.533, s21_b[i_153]), xytext=(1.625, -11.5),
                 color="#38bdf8", fontsize=8.3, fontweight="bold", ha="center",
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="#0f172a", edgecolor="#0369a1", lw=0.9),
                 arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=1.2))
    ax3.legend(handles=[c1, c2, c3, c4], loc="lower left", frameon=True, facecolor="#0f172a",
               edgecolor="#334155", fontsize=7.9, labelcolor="#e2e8f0")

    # Panel D: Drone Link Budget + Tolerance MC (clean zero-overlap label placement)
    rcs_grid = np.logspace(-2.3, 1.3, 200)
    r_12 = np.array([radar_rmax(r, pt_dbm=12.0) for r in rcs_grid])
    r_16 = np.array([radar_rmax(r, pt_dbm=16.0) for r in rcs_grid])

    ax4.grid(True, which="both", color="#1e293b", ls="--", lw=0.7)
    ax4.set_axisbelow(True)
    ax4.semilogx(rcs_grid, r_12, color="#00e676", lw=2.4, label="Tx = +12 dBm (16 mW, low-power drone)")
    ax4.semilogx(rcs_grid, r_16, color="#38bdf8", lw=2.0, ls="--", label="Tx = +16 dBm (40 mW, SiGe PA)")

    for rcs_t, name, offs in [
        (0.01, "Power line",  (20, -28)),
        (0.10, "Small drone", (30, -28)),
        (1.00, "Human/pole",  (32, -28)),
        (10.0, "Wall/truck",  (-12, -34)),
    ]:
        rv = radar_rmax(rcs_t, pt_dbm=12.0)
        ax4.scatter([rcs_t], [rv], color="#00e676", s=44, zorder=6, edgecolors="#0b101b", lw=1.0)
        ax4.annotate(f"{name}\n{rv:.1f} m", xy=(rcs_t, rv), xytext=offs, textcoords="offset points",
                     color="#bbf7d0", fontsize=8.2, fontweight="bold", ha="center",
                     arrowprops=dict(arrowstyle="->", color="#00e676", lw=1.0))

    ax4.set_xlim(0.005, 20.0)
    ax4.set_ylim(0, 165)
    ax4.set_xlabel("Target Radar Cross Section — RCS (m²)", color="#cbd5e1", fontsize=10.2)
    ax4.set_ylabel("Max Detection Range R_max (m)", color="#cbd5e1", fontsize=10.2)
    ax4.set_title("D. 60.5 GHz DRONE LINK BUDGET (10 Hz, ΔR = 9.7 cm)", color="#e2e8f0", fontsize=11.2, fontweight="bold", pad=8)
    ax4.tick_params(colors="#94a3b8", labelsize=9)
    ax4.legend(loc="upper left", frameon=True, facecolor="#0f172a", edgecolor="#334155", fontsize=8.3, labelcolor="#e2e8f0")

    ax4.text(0.98, 0.05,
             "±1% L/C Monte Carlo @ 62 GHz (n=100):\n• k_m = 0.00 → 0.40° med pointing err\n• k_m = 0.01 → 1.00° med pointing err\n• k_m = 0.02 → 1.60° med pointing err",
             transform=ax4.transAxes, ha="right", va="bottom", color="#cbd5e1", fontsize=8.1,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#0f172a", edgecolor="#475569", lw=0.9))

    fig.text(0.5, 0.02,
             "Simulation-verified v0.1 extension (no 60/79 GHz hardware fabricated yet). Link budget includes 15 dB/km O2 loss, NF = 12 dB, G = 12.7 dBi, 2.0 ms dwell, 13 dB SNR.",
             ha="center", va="center", color="#64748b", fontsize=9.0)

    plt.savefig(out_path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    thetas = np.linspace(-90, 90, 1801)
    k_idx = np.arange(8)[:, None]

    # 1. 60.5 GHz Drone Radar
    dp = scaled_8elem_params(60.5e9, 0.16, Q0=300.0, Z_target=50.0)
    print("=== 1. 60.5 GHz 8-ELEMENT DRONE RADAR (57-64 GHz, kappa=0.16, Q=300, 50 Ohm) ===")
    print(f"  f0={dp['f0']/1e9:.3f} GHz | L0={dp['L0']*1e12:.2f} pH | C_tot={dp['C_tot']*1e15:.1f} fF | Cc={dp['Cc']*1e15:.1f} fF | dC*={dp['dC']*1e15:.1f} fF")
    for f_g in [57.0, 58.0, 59.0, 60.5, 62.0, 63.0, 64.0]:
        Vh, s11, s21 = solve_chain_explicit([f_g * 1e9], 7, dp["L_arr"], dp["Rs_arr"], dp["C_act"], dp["Cc"], 50.0)
        af = np.abs(np.sum(Vh[0][:, None] * np.exp(1j * k_idx * np.pi * np.sin(np.radians(thetas))[None, :]), axis=0))
        af_db = 20.0 * np.log10(af / af.max() + 1e-18)
        pk_th = thetas[int(np.argmax(af))]
        bw = np.where(af_db >= -3.0)[0]
        hpbw = thetas[bw[-1]] - thetas[bw[0]]
        sll = af_db[np.abs(thetas - pk_th) > 1.3 * hpbw].max()
        print(f"  {f_g:4.1f} GHz | S11={s11[0]:+5.1f} dB | S21={s21[0]:+5.1f} dB | θ={pk_th:+5.1f}° | HPBW={hpbw:4.1f}° | SLL={sll:5.1f} dB")
    _, s11_m, s21_m = solve_chain_explicit([60.5e9], 7, dp["L_arr"], dp["Rs_arr"], dp["C_mute"], dp["Cc"], 50.0)
    print(f"  Muted @ 60.5 GHz (u=0): S21={s21_m[0]:.1f} dB, S11={s11_m[0]:+.1f} dB (reflective)")

    # 2. 79.0 GHz Automotive / Corridor Radar
    ap = scaled_8elem_params(79.0e9, 0.10, Q0=300.0, Z_target=50.0)
    print("\n=== 2. 79.0 GHz 8-ELEMENT AUTOMOTIVE/CORRIDOR RADAR (77-81 GHz, kappa=0.10, Q=300, 50 Ohm) ===")
    print(f"  f0={ap['f0']/1e9:.3f} GHz | L0={ap['L0']*1e12:.3f} pH | C_tot={ap['C_tot']*1e15:.2f} fF | Cc={ap['Cc']*1e15:.2f} fF | dC*={ap['dC']*1e15:.2f} fF")
    for f_g in [77.0, 78.0, 79.0, 80.0, 81.0]:
        Vh, s11, s21 = solve_chain_explicit([f_g * 1e9], 7, ap["L_arr"], ap["Rs_arr"], ap["C_act"], ap["Cc"], 50.0)
        af = np.abs(np.sum(Vh[0][:, None] * np.exp(1j * k_idx * np.pi * np.sin(np.radians(thetas))[None, :]), axis=0))
        af_db = 20.0 * np.log10(af / af.max() + 1e-18)
        pk_th = thetas[int(np.argmax(af))]
        bw = np.where(af_db >= -3.0)[0]
        hpbw = thetas[bw[-1]] - thetas[bw[0]]
        print(f"  {f_g:4.1f} GHz | S11={s11[0]:+5.1f} dB | S21={s21[0]:+5.1f} dB | θ={pk_th:+5.1f}° | HPBW={hpbw:4.1f}°")
    _, s11_m79, s21_m79 = solve_chain_explicit([79.0e9], 7, ap["L_arr"], ap["Rs_arr"], ap["C_mute"], ap["Cc"], 50.0)
    print(f"  Muted @ 79.0 GHz (u=0): S21={s21_m79[0]:.1f} dB, S11={s11_m79[0]:+.1f} dB (reflective)")

    # 3. 60.5 GHz Link Budget & MC Robustness
    print("\n=== 3. 60.5 GHz DRONE LINK BUDGET (+12 dBm / 16 mW, NF=12 dB, G=12.7 dBi, 2.0 ms dwell) ===")
    for name, rcs in [("Power line/branch (0.01 m2)", 0.01), ("Small drone (0.1 m2)", 0.1),
                      ("Human/pole (1.0 m2)", 1.0), ("Wall/vehicle (10 m2)", 10.0)]:
        print(f"  {name:30s} -> R_max = {radar_rmax(rcs):5.1f} m")

    print("\n=== 4. 60.5 GHz TOLERANCE MONTE CARLO @ 62.0 GHz (n=100, +/-1% L/C) ===")
    rng = np.random.default_rng(42)
    Vh0, _, _ = solve_chain_explicit([62.0e9], 7, dp["L_arr"], dp["Rs_arr"], dp["C_act"], dp["Cc"], 50.0)
    af0 = np.abs(np.sum(Vh0[0][:, None] * np.exp(1j * k_idx * np.pi * np.sin(np.radians(thetas))[None, :]), axis=0))
    th0 = thetas[int(np.argmax(af0))]
    for km_t in [0.0, 0.01, 0.02]:
        errs = []
        for _ in range(100):
            Lj = dp["L_arr"] * (1.0 + rng.uniform(-0.01, 0.01, 22))
            Cj = dp["C_act"] * (1.0 + rng.uniform(-0.01, 0.01, 22))
            Vm, _, _ = solve_chain_explicit([62.0e9], 7, Lj, dp["Rs_arr"], Cj, dp["Cc"], 50.0, k_m=km_t)
            af = np.abs(np.sum(Vm[0][:, None] * np.exp(1j * k_idx * np.pi * np.sin(np.radians(thetas))[None, :]), axis=0))
            errs.append(abs(thetas[int(np.argmax(af))] - th0))
        print(f"  k_m={km_t:.2f}: med pointing err = {np.median(errs):.2f}° (p90 = {np.percentile(errs, 90):.2f}°)")

    # 4. 1.533 MHz v0.1 Zero-Respin E12 Bench Mod
    bp = v01_bench_e12_params()
    print("\n=== 5. 1.533 MHz v0.1 ZERO-RESPIN E12 BENCH MOD (2.7 nF / 1.3 nF / 9.4 uH / 180 Ohm) ===")
    for f_m in [1.35, 1.45, 1.533, 1.62, 1.72]:
        Vb, sb11, sb21 = solve_chain_explicit([f_m * 1e6], 4, bp["L_arr"], bp["Rs_arr"], bp["C_act"], bp["Cc"], bp["R_load"])
        dphis = [round(float(np.degrees(np.angle(Vb[0, k + 1] / Vb[0, k]))), 1) for k in range(4)]
        print(f"  {f_m:5.3f} MHz | S11={sb11[0]:+5.1f} dB | S21={sb21[0]:+5.1f} dB | dphi(H0->H4)={dphis}")

    if "--plot" in sys.argv:
        out_p = sys.argv[sys.argv.index("--plot") + 1]
        make_plot(out_p)
        print(f"\nSaved verification plot: {out_p}")
