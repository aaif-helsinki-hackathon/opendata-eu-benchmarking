"""Generate animated showcase GIF for the GAIK EU Open Data Hackathon."""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MACRO_CSV = ROOT / "context-data" / "country_macro_indicators.csv"
TED_CSV = ROOT / "sample-outputs" / "ted_notices_enriched.csv"
OUT_GIF = ROOT / "sample-outputs" / "demo_showcase.gif"

# Canvas & timing
FIG_W, FIG_H = 11.2, 6.4
DPI = 100  # 1120 x 640 px
ANIM_STEPS = [0.16, 0.36, 0.58, 0.78, 0.93, 1.0]
HOLD_FRAMES = 12
FRAME_MS = 120

# Dark slate theme
BG = "#0B1120"
PANEL = "#111A2E"
BORDER = "#1E293B"
TEXT_MAIN = "#F8FAFC"
TEXT_SUB = "#94A3B8"
TEXT_MUTED = "#64748B"

CYAN = "#38BDF8"
EMERALD = "#34D399"
AMBER = "#FBBF24"
VIOLET = "#A78BFA"
ROSE = "#FB7185"
ORANGE = "#FB923C"

COUNTRY_COLORS = {
    "FIN": CYAN,
    "SWE": EMERALD,
    "EST": VIOLET,
    "DEU": AMBER,
    "NLD": ORANGE,
    "FRA": ROSE,
}

SOURCES_FOOTER = "Sources: Eurostat (2015-2024) · TED Search API v3 · World Bank WGI"


def setup_figure() -> plt.Figure:
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor=BG)
    return fig


def add_chrome(
    fig: plt.Figure,
    slide_idx: int,
    total_slides: int,
    tag: str,
    title: str,
    question: str,
    takeaway: str,
    trust: str,
) -> None:
    """Draw consistent header, trust badge, takeaway banner, and footer."""
    # Top-left pill: Q1/5 + tag
    fig.text(
        0.04,
        0.935,
        f"  Q{slide_idx + 1} / {total_slides}  ",
        fontsize=10,
        fontweight="bold",
        color="#0B1120",
        va="center",
        bbox=dict(boxstyle="round,pad=0.3", facecolor=CYAN, edgecolor="none"),
    )
    fig.text(
        0.115,
        0.935,
        tag.upper(),
        fontsize=9.5,
        fontweight="bold",
        color=CYAN,
        va="center",
    )

    # Top-right trust badge
    fig.text(
        0.96,
        0.935,
        f"  {trust}  ",
        fontsize=9.5,
        fontweight="bold",
        color=EMERALD,
        ha="right",
        va="center",
        bbox=dict(
            boxstyle="round,pad=0.3",
            facecolor="#064E3B",
            edgecolor=EMERALD,
            linewidth=1.0,
        ),
    )

    # Title & question
    fig.text(0.04, 0.875, title, fontsize=17, fontweight="bold", color=TEXT_MAIN, va="center")
    fig.text(0.04, 0.832, question, fontsize=10.5, color=TEXT_SUB, va="center")

    # Takeaway banner near bottom
    banner = patches.FancyBboxPatch(
        (0.04, 0.085),
        0.92,
        0.068,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        transform=fig.transFigure,
        facecolor="#132238",
        edgecolor="#1E3A5F",
        linewidth=1.0,
        zorder=1,
    )
    fig.add_artist(banner)
    fig.text(
        0.055,
        0.119,
        "KEY ANSWER:",
        fontsize=9.5,
        fontweight="bold",
        color=AMBER,
        va="center",
        zorder=2,
    )
    fig.text(
        0.158,
        0.119,
        takeaway,
        fontsize=9.8,
        color=TEXT_MAIN,
        va="center",
        zorder=2,
    )

    # Footer
    fig.text(0.04, 0.035, SOURCES_FOOTER, fontsize=8.8, color=TEXT_MUTED, va="center")

    # Slide progress dots
    dots = "  ".join("●" if i == slide_idx else "○" for i in range(total_slides))
    fig.text(0.96, 0.035, dots, fontsize=10, color=CYAN, ha="right", va="center")


def style_ax(ax: plt.Axes) -> None:
    ax.set_facecolor(PANEL)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color(BORDER)
        ax.spines[spine].set_linewidth(1.0)
    ax.tick_params(colors=TEXT_SUB, labelsize=9.5)
    ax.grid(axis="x", color=BORDER, linestyle="--", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)


def render_q1(macro: pd.DataFrame, p: float) -> plt.Figure:
    fig = setup_figure()
    add_chrome(
        fig,
        0,
        5,
        "Fiscal & Procurement · 2024",
        "Gov. Expenditure per Capita vs. TED Procurement Intensity",
        "How does public spending per citizen compare with EU TED notice volume across all 6 countries?",
        "Estonia posts 5,222 TED notices/M despite €12.7k/cap spending; Finland leads spending (€28.4k/cap) at 2,545/M.",
        "Trust: 0.98 (high)",
    )

    df = macro[macro["year"] == 2024].sort_values("ted_notices_per_million", ascending=True)
    y = np.arange(len(df))
    labels = [f"{r['country_name']} ({r['country_code']})" for _, r in df.iterrows()]

    ax1 = fig.add_axes([0.16, 0.22, 0.35, 0.54])
    ax2 = fig.add_axes([0.59, 0.22, 0.36, 0.54])
    style_ax(ax1)
    style_ax(ax2)

    vals1 = df["gov_exp_per_capita_eur"].values * p
    vals2 = df["ted_notices_per_million"].values * p
    colors = [COUNTRY_COLORS[c] for c in df["country_code"]]

    ax1.barh(y, vals1, height=0.58, color=colors, alpha=0.92, edgecolor="none")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=10, fontweight="bold", color=TEXT_MAIN)
    ax1.set_xlim(0, 34000)
    ax1.set_title("Gov. Expenditure / Capita (EUR)", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)
    for yi, v in zip(y, vals1):
        ax1.text(v + 500, yi, f"€{v:,.0f}", va="center", fontsize=9, color=TEXT_MAIN, fontweight="bold")

    ax2.barh(y, vals2, height=0.58, color=colors, alpha=0.92, edgecolor="none")
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.set_xlim(0, 6300)
    ax2.set_title("TED Notices / Million Population", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)
    for yi, v in zip(y, vals2):
        ax2.text(v + 110, yi, f"{v:,.0f}", va="center", fontsize=9, color=TEXT_MAIN, fontweight="bold")

    return fig


def render_q2(macro: pd.DataFrame, p: float) -> plt.Figure:
    fig = setup_figure()
    add_chrome(
        fig,
        1,
        5,
        "Demographics & Healthcare · 2015-2024",
        "10-Year Healthcare Procurement vs. 65+ Aging",
        "How did healthcare TED procurement intensity evolve alongside 65+ population aging in FIN, SWE, and NLD?",
        "Finland's 65+ share rose +3.5 pp (19.9% to 23.4%) as healthcare notices hit 337.6/M — 8x Netherlands (42.3/M).",
        "Trust: 0.98 (high)",
    )

    ax1 = fig.add_axes([0.08, 0.23, 0.39, 0.52])
    ax2 = fig.add_axes([0.56, 0.23, 0.39, 0.52])
    for ax in (ax1, ax2):
        style_ax(ax)
        ax.grid(True, color=BORDER, linestyle="--", linewidth=0.7, alpha=0.8)

    years = np.arange(2015, 2025)
    max_idx = max(2, int(round(1 + p * (len(years) - 1))))

    for code, name in [("FIN", "Finland"), ("SWE", "Sweden"), ("NLD", "Netherlands")]:
        sub = macro[macro["country_code"] == code].sort_values("year")
        xs = sub["year"].values[:max_idx]
        y_age = sub["pop_65_plus_pct"].values[:max_idx]
        y_hc = sub["ted_healthcare_notices_per_million"].values[:max_idx]
        col = COUNTRY_COLORS[code]

        ax1.plot(xs, y_age, marker="o", markersize=5, linewidth=2.6, color=col, label=name)
        ax2.plot(xs, y_hc, marker="o", markersize=5, linewidth=2.6, color=col, label=name)

        if p >= 0.99:
            ax1.text(xs[-1] + 0.18, y_age[-1], f"{y_age[-1]:.1f}%", va="center", fontsize=9, fontweight="bold", color=col)
            ax2.text(xs[-1] + 0.18, y_hc[-1], f"{y_hc[-1]:.0f}", va="center", fontsize=9, fontweight="bold", color=col)

    ax1.set_xlim(2014.7, 2025.2)
    ax1.set_ylim(17, 24.8)
    ax1.set_xticks([2015, 2018, 2021, 2024])
    ax1.set_title("Population Aged 65+ (%)", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)
    ax1.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=BORDER, labelcolor=TEXT_MAIN, fontsize=9)

    ax2.set_xlim(2014.7, 2025.2)
    ax2.set_ylim(-15, 385)
    ax2.set_xticks([2015, 2018, 2021, 2024])
    ax2.set_title("TED Healthcare Notices / Million", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)

    return fig


def render_q3(macro: pd.DataFrame, p: float) -> plt.Figure:
    fig = setup_figure()
    add_chrome(
        fig,
        2,
        5,
        "Governance & Welfare · 2024",
        "Political Stability & Governance vs. Social Spending",
        "How do Nordic/Baltic states compare with Western EU peers on WGI Political Stability and social protection?",
        "Nordic/Baltic states avg +0.78 Political Stability vs. +0.20 in Western EU; Finland pairs top stability (0.87) with 26.5% social spend.",
        "Trust: 1.00 (high)",
    )

    order = ["FRA", "DEU", "NLD", "SWE", "EST", "FIN"]
    df = macro[macro["year"] == 2024].set_index("country_code").loc[order].reset_index()
    y = np.arange(len(df))
    labels = [f"{r['country_name']} ({r['country_code']})" for _, r in df.iterrows()]
    nordic_baltic = {"FIN", "EST", "SWE"}
    colors = [CYAN if c in nordic_baltic else AMBER for c in df["country_code"]]

    ax1 = fig.add_axes([0.16, 0.22, 0.35, 0.54])
    ax2 = fig.add_axes([0.59, 0.22, 0.36, 0.54])
    style_ax(ax1)
    style_ax(ax2)

    vals1 = df["wgi_political_stability"].values * p
    vals2 = df["gov_exp_social_pct_gdp"].values * p

    ax1.axvline(0, color=TEXT_MUTED, linewidth=1.0)
    ax1.barh(y, vals1, height=0.56, color=colors, alpha=0.92)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=10, fontweight="bold", color=TEXT_MAIN)
    ax1.set_xlim(-0.35, 1.15)
    ax1.set_title("WGI Political Stability (-2.5 to +2.5)", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)
    for yi, v in zip(y, vals1):
        offset = 0.03 if v >= 0 else -0.03
        ha = "left" if v >= 0 else "right"
        ax1.text(v + offset, yi, f"{v:+.2f}", va="center", ha=ha, fontsize=9, fontweight="bold", color=TEXT_MAIN)

    ax2.barh(y, vals2, height=0.56, color=colors, alpha=0.92)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.set_xlim(0, 32)
    ax2.set_title("Gov. Social Protection (% of GDP)", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)
    for yi, v in zip(y, vals2):
        ax2.text(v + 0.5, yi, f"{v:.1f}%", va="center", fontsize=9, fontweight="bold", color=TEXT_MAIN)

    # Group legend
    leg_patches = [
        patches.Patch(color=CYAN, label="Nordic / Baltic"),
        patches.Patch(color=AMBER, label="Western EU"),
    ]
    ax2.legend(handles=leg_patches, loc="lower right", frameon=True, facecolor=BG, edgecolor=BORDER, labelcolor=TEXT_MAIN, fontsize=9)

    return fig


def render_q4(macro: pd.DataFrame, p: float) -> plt.Figure:
    fig = setup_figure()
    add_chrome(
        fig,
        3,
        5,
        "Innovation, Climate & Equity · 2024",
        "R&D (% GDP), Renewable Energy & Poverty Risk",
        "Which countries combine high R&D investment and renewable energy adoption with lower poverty risk?",
        "Sweden (3.53% R&D, 62.9% renewables) and Finland (3.22%, 52.1%) lead green-tech transition with <18% poverty risk.",
        "Trust: 1.00 (high)",
    )

    df = macro[macro["year"] == 2024].copy()
    ax = fig.add_axes([0.09, 0.23, 0.86, 0.53])
    style_ax(ax)
    ax.grid(True, color=BORDER, linestyle="--", linewidth=0.7, alpha=0.8)

    xs = df["rd_exp_pct_gdp"].values
    ys = df["renewable_energy_pct"].values
    pov = df["poverty_risk_pct"].values
    sizes = (pov ** 2.1) * 1.45 * p

    for _, row in df.iterrows():
        c = row["country_code"]
        col = COUNTRY_COLORS[c]
        sz = (row["poverty_risk_pct"] ** 2.1) * 1.45 * p
        ax.scatter(
            row["rd_exp_pct_gdp"],
            row["renewable_energy_pct"],
            s=sz,
            color=col,
            alpha=0.82,
            edgecolors=TEXT_MAIN,
            linewidths=1.4,
            zorder=3,
        )
        if p >= 0.6:
            dy = 3.5 if c != "FRA" else -4.8
            dx = 0.05 if c != "SWE" else -0.18
            ax.text(
                row["rd_exp_pct_gdp"] + dx,
                row["renewable_energy_pct"] + dy,
                f"{c}  (Pov: {row['poverty_risk_pct']:.1f}%)",
                fontsize=9.3,
                fontweight="bold",
                color=TEXT_MAIN,
                zorder=4,
            )

    ax.set_xlim(1.75, 3.85)
    ax.set_ylim(12, 72)
    ax.set_xlabel("R&D Expenditure (% of GDP)", fontsize=10.5, fontweight="bold", color=TEXT_SUB, labelpad=6)
    ax.set_ylabel("Renewable Energy Share (%)", fontsize=10.5, fontweight="bold", color=TEXT_SUB, labelpad=6)
    ax.set_title("Bubble Size = At-Risk-of-Poverty Rate (%)", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)

    return fig


def render_q5(ted: pd.DataFrame, p: float) -> plt.Figure:
    fig = setup_figure()
    add_chrome(
        fig,
        4,
        5,
        "AI Enrichment & Audit · 90 TED Notices",
        "AI-Enriched TED Procurement & Human-in-the-Loop Audit",
        "How are the 90 multilingual TED notices categorized, and how many require human review?",
        "GAIK classified 90 notices across 8 categories (0.917 avg conf.) and flagged 7 lower-confidence cases (0.844 avg) for review.",
        "Trust: 0.98 (high)",
    )

    counts = (
        ted.groupby("unified_category")
        .agg(total=("notice_id", "count"), flagged=("needs_human_review", "sum"))
        .sort_values("total", ascending=True)
    )
    cats = list(counts.index)
    verified = (counts["total"] - counts["flagged"]).values * p
    flagged = counts["flagged"].values * p
    y = np.arange(len(cats))

    ax = fig.add_axes([0.27, 0.22, 0.48, 0.54])
    style_ax(ax)

    ax.barh(y, verified, height=0.58, color=CYAN, alpha=0.92, label="Auto-Verified (83)")
    ax.barh(y, flagged, left=verified, height=0.58, color=AMBER, alpha=0.95, label="Flagged for Human Review (7)")
    ax.set_yticks(y)
    ax.set_yticklabels(cats, fontsize=9.8, fontweight="bold", color=TEXT_MAIN)
    ax.set_xlim(0, 35)
    ax.set_title("Enriched TED Notices by Unified Category", fontsize=11, fontweight="bold", color=TEXT_MAIN, pad=10)
    ax.legend(loc="lower right", frameon=True, facecolor=BG, edgecolor=BORDER, labelcolor=TEXT_MAIN, fontsize=9)

    for yi, v, fl in zip(y, verified, flagged):
        tot = v + fl
        suffix = f"  ({int(round(fl))} flagged)" if fl >= 0.5 else ""
        ax.text(tot + 0.6, yi, f"{tot:.0f}{suffix}", va="center", fontsize=9, fontweight="bold", color=TEXT_MAIN)

    # Right KPI summary card
    kpis = [
        ("90", "Total Notices Enriched", CYAN),
        ("83 (92.2%)", "Auto-Verified (≥ threshold)", EMERALD),
        ("7 (7.8%)", "Flagged for Human Audit", AMBER),
        ("0.917", "Mean Classification Conf.", VIOLET),
        ("10 / 3", "Digital / Green Signals", ROSE),
    ]
    card = patches.FancyBboxPatch(
        (0.775, 0.22),
        0.185,
        0.54,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        transform=fig.transFigure,
        facecolor=PANEL,
        edgecolor=BORDER,
        linewidth=1.2,
    )
    fig.add_artist(card)
    for idx, (val, lbl, col) in enumerate(kpis):
        yy = 0.70 - idx * 0.105
        fig.text(0.79, yy, val, fontsize=14, fontweight="bold", color=col, va="center")
        fig.text(0.79, yy - 0.032, lbl, fontsize=8.5, color=TEXT_SUB, va="center")

    return fig


def fig_to_pil(fig: plt.Figure) -> Image.Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def main() -> None:
    macro = pd.read_csv(MACRO_CSV)
    ted = pd.read_csv(TED_CSV)

    renderers = [
        lambda p: render_q1(macro, p),
        lambda p: render_q2(macro, p),
        lambda p: render_q3(macro, p),
        lambda p: render_q4(macro, p),
        lambda p: render_q5(ted, p),
    ]

    frames: list[Image.Image] = []
    for render_fn in renderers:
        for p in ANIM_STEPS:
            frames.append(fig_to_pil(render_fn(p)))
        final_frame = frames[-1]
        for _ in range(HOLD_FRAMES):
            frames.append(final_frame.copy())

    OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    pal_frames = [f.quantize(colors=256, method=Image.Quantize.MEDIANCUT) for f in frames]
    pal_frames[0].save(
        OUT_GIF,
        save_all=True,
        append_images=pal_frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
    )
    print(f"Saved {OUT_GIF} ({len(pal_frames)} frames, {frames[0].size[0]}x{frames[0].size[1]}, {OUT_GIF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
