#!/usr/bin/env python3
"""Time-trace figures for the Project Snoopy water-takeoff Julia model."""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

# Case colours — same mapping for old and v6.6 7x5 overlays
COLORS = {
    "Full batt, −25°": "#1b4f72",
    "30% batt, −25°": "#c0392b",
    "Full batt, 0°": "#1e8449",
    "30% batt, 0°": "#148f77",
    "Rear prop only, −25°": "#7d3c98",
    "6×4, 30% batt, −25°": "#d35400",
}
ORDER_V66 = [
    "v66_7x5_s100_de-25",
    "v66_7x5_s30_de-25",
    "v66_7x5_s100_de0",
    "v66_7x5_s30_de0",
    "v66_7x5_s30_rearonly_de-25",
]
RECOMMENDED_ID = "v66_7x5_s30_de-25"
OLD_RECOMMENDED_ID = "old_7x5_s30_de-25"


def load_summary():
    rows = []
    with (OUT / "takeoff_trace_summary.csv").open() as f:
        for row in csv.DictReader(f):
            for k, v in list(row.items()):
                if k in ("id", "group", "prop", "label", "short", "soc", "edf_on", "match_old"):
                    continue
                if v == "":
                    row[k] = float("nan")
                else:
                    try:
                        row[k] = float(v)
                    except ValueError:
                        pass
            row["edf_on"] = str(row["edf_on"]).lower() in ("true", "1")
            rows.append(row)
    return {r["id"]: r for r in rows}


def load_trace(case_id: str):
    path = OUT / f"trace_{case_id}.csv"
    with path.open() as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        data = {c: [] for c in cols}
        for row in reader:
            for c in cols:
                data[c].append(float(row[c]))
    return {c: np.asarray(v) for c, v in data.items()}


def style():
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 11,
            "axes.labelsize": 9.5,
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "grid.alpha": 0.28,
            "grid.linewidth": 0.6,
            "legend.framealpha": 0.95,
            "legend.fontsize": 8.2,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
            "savefig.dpi": 160,
        }
    )


def tag(fig, x=0.99, y=0.01):
    fig.text(x, y, "@VibeChiefEngr", ha="right", va="bottom", fontsize=8, color="#555555", style="italic")


def commentary_box(fig, text, x=0.04, y=0.015, w=0.90, h=0.16):
    ax = fig.add_axes([x, y, w, h])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    patch = FancyBboxPatch(
        (0.0, 0.0),
        1.0,
        1.0,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        linewidth=0.7,
        edgecolor="#9bb4c9",
        facecolor="#eef3f7",
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.add_patch(patch)
    ax.text(
        0.012,
        0.92,
        text,
        ha="left",
        va="top",
        fontsize=8.3,
        color="#1a1a1a",
        linespacing=1.35,
        wrap=True,
        transform=ax.transAxes,
    )


def mark_events(ax, t_hump, t_lift, color, which="both"):
    if which in ("both", "hump") and np.isfinite(t_hump):
        ax.axvline(t_hump, color=color, ls="--", lw=0.9, alpha=0.55, zorder=1)
    if which in ("both", "lift") and np.isfinite(t_lift):
        ax.axvline(t_lift, color=color, ls="-", lw=0.9, alpha=0.45, zorder=1)


def fmt_num(x, nd=1, suffix=""):
    if x is None or not np.isfinite(x):
        return "—"
    return f"{x:.{nd}f}{suffix}"


def plot_overview(summary):
    fig = plt.figure(figsize=(14.2, 10.6))
    fig.suptitle(
        "Project Snoopy — water takeoff time traces  ·  v6.6 mass 1.776 kg, 7×5, Julia model",
        fontsize=13.5,
        fontweight="bold",
        y=0.985,
    )
    # leave room at the bottom for commentary
    gs = fig.add_gridspec(3, 2, left=0.06, right=0.98, top=0.93, bottom=0.24, wspace=0.22, hspace=0.38)
    axes = [fig.add_subplot(gs[i, j]) for i in range(3) for j in range(2)]
    titles = [
        "Airspeed",
        "Hull keel height (waterline = 0)",
        "Pitch attitude",
        "Thrust and total drag (hump = peak water drag)",
        "Wetted wing fraction",
        "Wing aero lift vs weight",
    ]
    ylabels = [
        "Airspeed [m/s]",
        "Keel height [mm]",
        "Pitch [deg]",
        "Force [N]",
        "Wetted fraction [–]",
        "Lift / weight [–]",
    ]
    for ax, title, ylab in zip(axes, titles, ylabels):
        ax.set_title(title, loc="left", fontsize=10.5, pad=4)
        ax.set_ylabel(ylab)
        ax.set_xlabel("Time [s]")

    handles = []
    for cid in ORDER_V66:
        s = summary[cid]
        tr = load_trace(cid)
        color = COLORS[s["short"]]
        lw = 2.3 if cid == RECOMMENDED_ID else 1.5
        z = 4 if cid == RECOMMENDED_ID else 3
        t, V = tr["t_s"], tr["V_mps"]
        t_h, t_l = s["hump_t_s"], s["lift_t_s"]

        h1, = axes[0].plot(t, V, color=color, lw=lw, zorder=z, label=s["short"])
        if np.isfinite(t_l):
            axes[0].plot(t_l, nearest({"t_s": t, "V_mps": V}, t_l, "V_mps"), "o", color=color, ms=5.5, zorder=z + 1)
        if np.isfinite(t_h):
            axes[0].plot(t_h, nearest({"t_s": t, "V_mps": V}, t_h, "V_mps"), "D", color=color, ms=4.5, zorder=z + 1)
        mark_events(axes[0], t_h, t_l, color)

        axes[1].plot(t, tr["h_keel_m"] * 1000, color=color, lw=lw, zorder=z)
        mark_events(axes[1], t_h, t_l, color)

        axes[2].plot(t, tr["theta_deg"], color=color, lw=lw, zorder=z)
        mark_events(axes[2], t_h, t_l, color)

        axes[3].plot(t, tr["T_N"], color=color, lw=lw, zorder=z)
        axes[3].plot(t, tr["D_total_N"], color=color, lw=1.2, ls="--", zorder=z, alpha=0.9)
        mark_events(axes[3], t_h, t_l, color)

        axes[4].plot(t, tr["wfrac"], color=color, lw=lw, zorder=z)
        mark_events(axes[4], t_h, t_l, color)

        axes[5].plot(t, tr["L_wing_over_W"], color=color, lw=lw, zorder=z)
        mark_events(axes[5], t_h, t_l, color)
        handles.append(h1)

    axes[1].axhline(0.0, color="#2c6f9c", lw=1.0, ls=":", zorder=2)
    axes[1].fill_between([-0.2, 12], [-30, -30], [0, 0], color="#2c6f9c", alpha=0.10, zorder=0)
    axes[1].set_ylim(-20, 220)
    axes[1].text(0.98, 0.96, "climbs out of frame after liftoff\n(stick still held back)",
                 ha="right", va="top", fontsize=7.2, color="#555", transform=axes[1].transAxes)
    axes[5].axhline(1.0, color="#444", lw=0.9, ls=":", zorder=2)
    axes[5].text(0.02, 1.03, "weight", color="#444", fontsize=7.5, transform=axes[5].get_yaxis_transform())

    for ax in axes:
        ax.set_xlim(0, 7.2)
        ax.xaxis.set_major_locator(mticker.MultipleLocator(1))

    # shared legend + event key
    event_handles = [
        Line2D([0], [0], color="#333", lw=0, marker="D", ms=5, label="Hump"),
        Line2D([0], [0], color="#333", lw=0, marker="o", ms=5.5, label="Liftoff"),
        Line2D([0], [0], color="#333", lw=1.6, label="Thrust"),
        Line2D([0], [0], color="#333", lw=1.2, ls="--", label="Total drag"),
    ]
    axes[0].legend(handles=handles, loc="lower right", ncol=1, title="7×5 cases (v6.6)")
    axes[3].legend(handles=event_handles, loc="upper right", fontsize=7.6)

    rec = summary[RECOMMENDED_ID]
    old = summary[OLD_RECOMMENDED_ID]
    dv = rec["lift_V_mps"] - old["lift_V_mps"]
    pct = 100 * dv / old["lift_V_mps"]
    dd = rec["lift_x_m"] - old["lift_x_m"]
    dt = rec["lift_t_s"] - old["lift_t_s"]
    # 6x4 line
    p64 = summary["v66_6x4_s30_de-25"]

    text = (
        f"• Recommended procedure (red, thicker): full power, stick held back (−25° elevator) from a standing start, 30% battery worst case.\n"
        f"• Hump stays near {fmt_num(rec['hump_V_mps'])} m/s. Peak water drag is still well below thrust "
        f"(hump T/D = {fmt_num(rec['hump_TD'], 2)}; even the rear-prop-only case is {fmt_num(summary['v66_7x5_s30_rearonly_de-25']['hump_TD'], 2)}).\n"
        f"• Liftoff with stick back, 30% battery, v6.6 mass: {fmt_num(rec['lift_V_mps'])} m/s in {fmt_num(rec['lift_t_s'])} s over {fmt_num(rec['lift_x_m'])} m. "
        f"Full battery is {fmt_num(summary['v66_7x5_s100_de-25']['lift_V_mps'])} m/s / {fmt_num(summary['v66_7x5_s100_de-25']['lift_t_s'])} s / {fmt_num(summary['v66_7x5_s100_de-25']['lift_x_m'])} m.\n"
        f"• Neutral elevator still works, but needs {fmt_num(summary['v66_7x5_s30_de0']['lift_V_mps'])}–{fmt_num(summary['v66_7x5_s100_de0']['lift_V_mps'])} m/s and a run of "
        f"{fmt_num(min(summary['v66_7x5_s100_de0']['lift_x_m'], summary['v66_7x5_s30_de0']['lift_x_m']), 0)}–{fmt_num(max(summary['v66_7x5_s100_de0']['lift_x_m'], summary['v66_7x5_s30_de0']['lift_x_m']), 0)} m. Rear props alone (EDFs failed) still get it off in "
        f"{fmt_num(summary['v66_7x5_s30_rearonly_de-25']['lift_t_s'])} s / {fmt_num(summary['v66_7x5_s30_rearonly_de-25']['lift_x_m'])} m.\n"
        f"• Versus the 1.658 kg sim, the same 30% / −25° case lifts off {fmt_num(dv, 2)} m/s faster ({fmt_num(pct, 1)}%) "
        f"and the run is {fmt_num(dd, 1)} m longer (+{fmt_num(dt, 2)} s). 6×4 props at 1.767 kg, 30% / −25°: "
        f"{fmt_num(p64['lift_V_mps'])} m/s in {fmt_num(p64['lift_t_s'])} s / {fmt_num(p64['lift_x_m'])} m.\n"
        f"• Caveat: planar model with EDF-assist cushion off (η = 0). Breaking suction and early bow lift are left for water tests. Dashed verticals = hump, solid = liftoff."
    )
    commentary_box(fig, text, x=0.04, y=0.015, w=0.92, h=0.205)
    tag(fig)
    path = FIG / "takeoff_traces_overview_v66.png"
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)
    return path


def nearest(tr, t0, col):
    if not np.isfinite(t0):
        return float("nan")
    i = int(np.argmin(np.abs(tr["t_s"] - t0)))
    return float(tr[col][i])


def plot_recommended(summary):
    cid = RECOMMENDED_ID
    s = summary[cid]
    tr = load_trace(cid)
    t = tr["t_s"]
    t_h, t_l = s["hump_t_s"], s["lift_t_s"]
    color = COLORS[s["short"]]
    water = "#2c6f9c"

    fig = plt.figure(figsize=(14.2, 11.4))
    fig.suptitle(
        "Project Snoopy — recommended takeoff  ·  30% battery, elev −25°, v6.6 1.776 kg, 7×5",
        fontsize=13.5,
        fontweight="bold",
        y=0.985,
    )
    gs = fig.add_gridspec(4, 2, left=0.06, right=0.98, top=0.93, bottom=0.23, wspace=0.22, hspace=0.42)
    ax = [fig.add_subplot(gs[i, j]) for i in range(4) for j in range(2)]

    def ev(a, labels=True):
        if np.isfinite(t_h):
            a.axvline(t_h, color="#c0392b", ls="--", lw=1.0, alpha=0.7, zorder=1, label="Hump" if labels else None)
        if np.isfinite(t_l):
            a.axvline(t_l, color="#1e8449", ls="-", lw=1.2, alpha=0.75, zorder=1, label="Liftoff" if labels else None)

    # 0 speed
    ax[0].set_title("Airspeed", loc="left")
    ax[0].plot(t, tr["V_mps"], color=color, lw=2.2)
    ev(ax[0])
    if np.isfinite(t_h):
        vh = nearest(tr, t_h, "V_mps")
        ax[0].plot(t_h, vh, "D", color="#c0392b", ms=6)
        ax[0].annotate(
            f"hump  {s['hump_V_mps']:.1f} m/s",
            xy=(t_h, vh),
            xytext=(t_h + 0.35, s["hump_V_mps"] - 1.6),
            fontsize=8,
            arrowprops=dict(arrowstyle="->", color="#c0392b", lw=0.8),
            color="#922b21",
        )
    if np.isfinite(t_l):
        v_mark = nearest(tr, t_l, "V_mps")
        ax[0].plot(t_l, v_mark, "o", color="#1e8449", ms=7)
        ax[0].annotate(
            f"liftoff  {s['lift_V_mps']:.1f} m/s\n{s['lift_t_s']:.2f} s,  {s['lift_x_m']:.1f} m",
            xy=(t_l, v_mark),
            xytext=(t_l + 0.35, s["lift_V_mps"] - 2.4),
            fontsize=8,
            arrowprops=dict(arrowstyle="->", color="#1e8449", lw=0.8),
            color="#145a32",
        )
    ax[0].set_ylabel("Airspeed [m/s]")
    ax[0].legend(loc="lower right")

    # 1 heights
    ax[1].set_title("Hull keel and wing height", loc="left")
    ax[1].fill_between(t, np.minimum(tr["h_keel_m"] * 1000, 0), 0, color=water, alpha=0.18, label="Immersed keel")
    ax[1].axhline(0.0, color=water, lw=1.0, ls=":")
    ax[1].plot(t, tr["h_keel_m"] * 1000, color="#1b4f72", lw=2.2, label="Keel height")
    ax[1].plot(t, tr["h_wing_m"] * 1000, color="#d35400", lw=1.8, label="Wing height")
    ev(ax[1], labels=False)
    ax[1].set_ylabel("Height above waterline [mm]")
    ax[1].set_ylim(-20, 220)
    ax[1].legend(loc="upper left", fontsize=7.4)
    ax[1].text(0.98, 0.96, "climbs out of frame after liftoff",
               ha="right", va="top", fontsize=7.2, color="#555", transform=ax[1].transAxes)

    # 2 pitch
    ax[2].set_title("Pitch attitude", loc="left")
    ax[2].plot(t, tr["theta_deg"], color=color, lw=2.2)
    ev(ax[2], labels=False)
    ax[2].axhline(0.0, color="#666", lw=0.7, ls=":")
    th_h = nearest(tr, t_h, "theta_deg")
    th_l = nearest(tr, t_l, "theta_deg")
    if np.isfinite(t_l):
        ax[2].annotate(
            f"pitch at liftoff  {th_l:.1f}°",
            xy=(t_l, th_l),
            xytext=(t_l + 0.4, max(th_l - 8, s["theta_min_deg"] - 1)),
            fontsize=8,
            arrowprops=dict(arrowstyle="->", color="#333", lw=0.7),
        )
    ax[2].set_ylabel("Pitch [deg]")

    # 3 elevator
    ax[3].set_title("Elevator command  (− = stick back / TE up)", loc="left")
    ax[3].plot(t, tr["de_deg"], color="#1b4f72", lw=2.2)
    ev(ax[3], labels=False)
    ax[3].set_ylabel("Elevator [deg]")
    ax[3].set_ylim(-30, 5)

    # 4 forces: T and drag
    ax[4].set_title("Thrust vs water and air drag", loc="left")
    ax[4].plot(t, tr["T_N"], color="#1b4f72", lw=2.2, label="Total thrust")
    ax[4].plot(t, tr["T_contra_N"], color="#1b4f72", lw=1.2, ls=":", label="Rear props")
    ax[4].plot(t, tr["T_edf_N"], color="#5dade2", lw=1.2, ls=":", label="Twin EDFs")
    ax[4].plot(t, tr["D_water_N"], color="#c0392b", lw=1.8, label="Water drag")
    ax[4].plot(t, tr["D_air_N"], color="#d68910", lw=1.6, label="Air drag")
    ax[4].plot(t, tr["D_total_N"], color="#333", lw=1.4, ls="--", label="Total drag")
    ev(ax[4], labels=False)
    if np.isfinite(t_h):
        d_h = nearest(tr, t_h, "D_water_N")
        ax[4].plot(t_h, d_h, "D", color="#c0392b", ms=6)
        ax[4].annotate(
            f"hump drag  {d_h:.1f} N\nT/D = {s['hump_TD']:.2f}",
            xy=(t_h, d_h),
            xytext=(t_h + 0.45, d_h + 1.6),
            fontsize=8,
            arrowprops=dict(arrowstyle="->", color="#c0392b", lw=0.8),
            color="#922b21",
        )
    ax[4].set_ylabel("Force [N]")
    ax[4].legend(loc="upper right", fontsize=7.4, ncol=2)

    # 5 wetted
    ax[5].set_title("Wetted wing fraction", loc="left")
    ax[5].plot(t, tr["wfrac"], color=color, lw=2.2)
    ev(ax[5], labels=False)
    ax[5].set_ylabel("Wetted fraction [–]")
    ax[5].set_ylim(-0.02, 1.05)

    # 6 lift vs weight
    ax[6].set_title("Lift building vs weight", loc="left")
    W = float(tr["weight_N"][0])
    ax[6].plot(t, tr["L_wing_N"], color="#1b4f72", lw=2.0, label="Wing aero lift")
    ax[6].plot(t, tr["L_aero_N"], color="#148f77", lw=1.6, label="Wing + tail aero")
    ax[6].plot(t, tr["F_water_N"], color=water, lw=1.6, label="Water support (buoyancy + planing)")
    ax[6].axhline(W, color="#444", lw=1.0, ls=":", label=f"Weight  {W:.1f} N")
    ev(ax[6], labels=False)
    ax[6].set_ylabel("Force [N]")
    ax[6].legend(loc="best", fontsize=7.4)

    # 7 T/D
    ax[7].set_title("Thrust-to-drag ratio (on water)", loc="left")
    mask = tr["F_water_N"] > 0.05
    ax[7].plot(t[mask], tr["TD_water"][mask], color="#c0392b", lw=1.8, label="T / water drag")
    ax[7].plot(t[mask], tr["TD_total"][mask], color="#1b4f72", lw=1.8, label="T / (water + air)")
    ev(ax[7], labels=False)
    ax[7].axhline(1.0, color="#444", lw=0.8, ls=":")
    ax[7].set_ylabel("T/D [–]")
    ax[7].set_ylim(0, 8)
    ax[7].legend(loc="upper right", fontsize=7.4)

    tmax = min(max(t[-1] + 0.1, (t_l + 1.2) if np.isfinite(t_l) else 6), 8)
    for a in ax:
        a.set_xlim(0, tmax)
        a.set_xlabel("Time [s]")
        a.xaxis.set_major_locator(mticker.MultipleLocator(0.5))

    old = summary[OLD_RECOMMENDED_ID]
    dv = s["lift_V_mps"] - old["lift_V_mps"]
    pct = 100 * dv / old["lift_V_mps"]
    dd = s["lift_x_m"] - old["lift_x_m"]
    L_over = nearest(tr, t_l, "L_aero_over_W")
    text = (
        f"• Procedure: full power, stick held back the whole run. Up elevator plus prop wash over the tail fights the high rear thrust line, so the bow does not dig in "
        f"(pitch stays between {s['theta_min_deg']:.1f}° and {s['theta_max_deg']:.1f}°).\n"
        f"• Hump at {s['hump_V_mps']:.1f} m/s, t = {s['hump_t_s']:.2f} s: peak water drag just before the hull climbs onto the step. "
        f"Thrust is still {s['hump_TD']:.2f}× water drag (min T/(water+air) = {s['min_TD_total']:.2f}), so it pushes through easily.\n"
        f"• Stick back unloads the wing in the first 0.5 s (wetted fraction falls from 1 to about 0.2), so aero lift can start building well before the hull leaves the water. "
        f"A light porpoise shows up in the water force just before unstick.\n"
        f"• Liftoff (water first clear) at {s['lift_t_s']:.2f} s; speed and run at the end of the 0.2 s clear window are {s['lift_V_mps']:.1f} m/s and {s['lift_x_m']:.1f} m, the same definition as Dec 5. "
        f"Aero lift is then about {L_over:.2f}× weight and water support has fallen to zero.\n"
        f"• Versus the 1.658 kg sim of this same case (liftoff {old['lift_V_mps']:.1f} m/s, {old['lift_t_s']:.2f} s, {old['lift_x_m']:.1f} m): "
        f"+{dv:.2f} m/s ({pct:.1f}%) and a {dd:.1f} m longer run, in line with the added 118 g.\n"
        f"• Caveat: planar expected-value model, EDF-assist cushion off (η = 0). EDF-assist blowing cut the run by only about 1 m in the earlier sweep; its real value — breaking suction and early bow lift — needs water tests."
    )
    commentary_box(fig, text, x=0.04, y=0.010, w=0.92, h=0.205)
    tag(fig)
    path = FIG / "takeoff_traces_recommended_v66.png"
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)
    return path


def plot_table(summary):
    # rows: 5 cases x (old, v6.6) plus 6x4 worst
    pairs = [
        ("Full battery, elev −25°", "old_7x5_s100_de-25", "v66_7x5_s100_de-25"),
        ("30% battery, elev −25°  (recommended)", "old_7x5_s30_de-25", "v66_7x5_s30_de-25"),
        ("Full battery, elev 0°", "old_7x5_s100_de0", "v66_7x5_s100_de0"),
        ("30% battery, elev 0°", "old_7x5_s30_de0", "v66_7x5_s30_de0"),
        ("Rear prop only, elev −25°  (30% batt.)", "old_7x5_s30_rearonly_de-25", "v66_7x5_s30_rearonly_de-25"),
    ]
    cols = [
        "Case",
        "Mass",
        "Hump V\n[m/s]",
        "Hump T/D\n(water)",
        "Min T/D\n(water+air)",
        "Liftoff t\n[s]",
        "Liftoff dist\n[m]",
        "Liftoff V\n[m/s]",
    ]

    cell = []
    row_colors = []
    highlight = set()
    ridx = 0
    for name, oid, nid in pairs:
        for tag_, cid, mass_lbl in (
            ("1.658 kg  (Dec 5)", oid, "1.658 kg"),
            ("v6.6  7×5", nid, "1.776 kg"),
        ):
            s = summary[cid]
            cell.append(
                [
                    name,
                    mass_lbl,
                    f"{s['hump_V_mps']:.1f}",
                    f"{s['hump_TD']:.2f}",
                    f"{s['min_TD_total']:.2f}",
                    f"{s['lift_t_s']:.2f}",
                    f"{s['lift_x_m']:.1f}",
                    f"{s['lift_V_mps']:.1f}",
                ]
            )
            row_colors.append("#f7fbfc" if "1.658" in tag_ else "#eaf3e8")
            if cid == RECOMMENDED_ID:
                highlight.add(ridx)
            ridx += 1
    s = summary["v66_6x4_s30_de-25"]
    cell.append(
        [
            "6×4, 30% battery, elev −25°",
            "1.767 kg",
            f"{s['hump_V_mps']:.1f}",
            f"{s['hump_TD']:.2f}",
            f"{s['min_TD_total']:.2f}",
            f"{s['lift_t_s']:.2f}",
            f"{s['lift_x_m']:.1f}",
            f"{s['lift_V_mps']:.1f}",
        ]
    )
    row_colors.append("#fdebd0")

    fig = plt.figure(figsize=(14.2, 6.8))
    fig.suptitle(
        "Project Snoopy — water takeoff, old mass vs v6.6  ·  7×5 full model (plus 6×4 worst case)",
        fontsize=13.5,
        fontweight="bold",
        y=0.97,
    )
    ax = fig.add_axes([0.03, 0.28, 0.94, 0.62])
    ax.axis("off")
    table = ax.table(
        cellText=cell,
        colLabels=cols,
        loc="upper center",
        cellLoc="center",
        colLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.6)
    table.scale(1.0, 1.45)
    table.auto_set_column_width(list(range(len(cols))))
    for (r, c), cell_obj in table.get_celld().items():
        cell_obj.set_edgecolor("#c5d0d8")
        cell_obj.set_linewidth(0.6)
        if r == 0:
            cell_obj.set_facecolor("#1b4f72")
            cell_obj.set_text_props(color="white", weight="bold", fontsize=8.2)
            cell_obj.set_height(0.12)
        else:
            cell_obj.set_facecolor(row_colors[r - 1])
            if (r - 1) in highlight:
                cell_obj.set_facecolor("#fadbd8")
                cell_obj.set_text_props(weight="bold")
            if c == 0:
                cell_obj._loc = "left"
                cell_obj.set_text_props(ha="left")

    rec = summary[RECOMMENDED_ID]
    old = summary[OLD_RECOMMENDED_ID]
    text = (
        f"• The 1.658 kg rerun reproduced the Dec 5 table (liftoff 10.1 / 9.6 / 13.3 / 12.2 / 9.7 m/s) within the rounding shown here.\n"
        f"• At v6.6 mass the recommended 30% / −25° case lifts off at {rec['lift_V_mps']:.1f} m/s in {rec['lift_t_s']:.2f} s over {rec['lift_x_m']:.1f} m "
        f"(was {old['lift_V_mps']:.1f} m/s, {old['lift_t_s']:.2f} s, {old['lift_x_m']:.1f} m). Hump T/D stays above 2 except on rear props only.\n"
        f"• T/D is reported two ways: hump T / water drag (same definition as Dec 5) and the minimum of T / (water + air drag) while still on the water.\n"
        f"• Highlighted row = recommended procedure. Orange row = 6×4 props at the v6.6 1.767 kg mass, same 30% / −25° procedure. Planar model, EDF-assist cushion off."
    )
    commentary_box(fig, text, x=0.04, y=0.03, w=0.92, h=0.22)
    tag(fig, y=0.01)
    path = FIG / "takeoff_mass_comparison.png"
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)
    return path


def main():
    style()
    summary = load_summary()
    p1 = plot_overview(summary)
    p2 = plot_recommended(summary)
    p3 = plot_table(summary)
    print("done", p1, p2, p3)


if __name__ == "__main__":
    main()
