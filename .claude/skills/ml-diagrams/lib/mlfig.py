"""mlfig: paper-quality charts for ML experiments (matplotlib).

One look for every chart in this repo: a strong blue for the model the figure is
about, lighter blues / grey for baselines, light horizontal grid, no top/right
spines, bold titles, value labels on bars.

    import sys; sys.path.insert(0, "<repo>/.claude/skills/ml-diagrams/lib")
    import mlfig as mf
    fig = mf.bench_grid({"MMLU": {"ours": 61.2, "base": 55.0}}, title="...")
    mf.save(fig, "reports/figures/run1/bench")   # -> .png .svg .pdf

Every function returns the Figure; call ``save`` to write it. Pass real numbers
from result files only; never type numbers in by hand from memory.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

INK = "#1A2233"
MUTED = "#4A5568"
GRID = "#DDE0EE"
# Bar series: index 0 is the model the figure is about ("ours").
SERIES = ["#3B4BE0", "#8890EE", "#C4C9F5", "#A0A4AD", "#5FB3A1", "#E8A33D", "#D9677A"]
# Line series: strong vs light blue reads as "new vs old" at a glance.
LINES = ["#4A63F0", "#9AAAF7", "#1F2A8A", "#A0A4AD", "#5FB3A1", "#E8A33D"]
MARKERS = ["*", "^", "o", "s", "D", "v", "P"]
CMAP = LinearSegmentedColormap.from_list("mlfig", ["#FFFFFF", "#C4C9F5", "#3B4BE0", "#1F2A8A"])


def use_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "font.size": 12,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": INK,
        "axes.titleweight": "bold",
        "axes.titlesize": 16,
        "axes.labelsize": 13,
        "axes.labelweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.9,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "legend.frameon": True,
        "legend.edgecolor": GRID,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "mathtext.fontset": "stix",
    })


use_style()


def save(fig, path: str | Path, formats: Iterable[str] = ("png", "svg", "pdf"), dpi: int = 200) -> list[Path]:
    """Write ``path.{png,svg,pdf}`` (parent dirs created) and close the figure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for ext in formats:
        p = path.with_suffix("." + ext)
        fig.savefig(p, dpi=dpi, bbox_inches="tight", pad_inches=0.25)
        out.append(p)
    plt.close(fig)
    for p in out:
        print("wrote", p)
    return out


def _fmt(v: float, fmt: str | None) -> str:
    if fmt:
        return format(v, fmt)
    if abs(v) >= 100:
        return f"{v:.0f}"
    return f"{v:.1f}" if abs(v) >= 0.1 or v == 0 else f"{v:.2g}"


# ---------------------------------------------------------------------------
# 1. Benchmark comparison: small multiples, one panel per benchmark
# ---------------------------------------------------------------------------
def bench_grid(
    results: Mapping[str, Mapping[str, float | None]],
    *,
    models: Sequence[str] | None = None,
    title: str | None = None,
    ncols: int = 4,
    highlight: str | None = None,
    lower_is_better: Iterable[str] = (),
    fmt: str | None = None,
    colors: Sequence[str] | None = None,
):
    """``results[benchmark][model] = score`` (None/NaN = not run, shown as "n/a").

    ``models`` fixes bar order and colour (first = ours, strong blue);
    ``highlight`` (default: first model) gets bold value labels.
    Benchmarks in ``lower_is_better`` get a down-arrow in their title.
    """
    benches = list(results)
    if models is None:
        models = list(dict.fromkeys(m for b in benches for m in results[b]))
    highlight = highlight or models[0]
    colors = list(colors or SERIES)
    if len(models) > len(colors):
        raise ValueError(f"{len(models)} models but only {len(colors)} colours; pass colors=")
    lower = set(lower_is_better)
    ncols = min(ncols, len(benches))
    nrows = math.ceil(len(benches) / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.3 * ncols, 3.4 * nrows + 1.2), squeeze=False)
    x = np.arange(len(models))
    for ax, bench in zip(axes.flat, benches):
        vals = [results[bench].get(m) for m in models]
        nums = [np.nan if v is None else float(v) for v in vals]
        finite = [v for v in nums if not math.isnan(v)]
        top = max(finite) if finite else 1.0
        ax.bar(x, [0 if math.isnan(v) else v for v in nums], width=0.74, color=colors[: len(models)], zorder=3)
        for xi, v, m in zip(x, nums, models):
            txt, y = ("n/a", 0) if math.isnan(v) else (_fmt(v, fmt), v)
            ax.annotate(txt, (xi, y), xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                        fontsize=12, color=INK, fontweight="bold" if m == highlight else "normal")
        ax.set_ylim(0, top * 1.18)
        ax.set_title(bench + (r"  $\downarrow$" if bench in lower else ""), loc="left", fontsize=15, pad=14)
        ax.set_xticks([])
        ax.grid(axis="x", visible=False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="y", length=0, labelsize=10)
    for ax in list(axes.flat)[len(benches):]:
        ax.set_visible(False)
    top_pad = 0.80 if nrows > 1 else 0.70
    if title:
        fig.text(0.02, 0.985, title, fontsize=26, fontweight="bold", va="top", color=INK)
    fig.legend(
        handles=[Patch(color=c, label=m) for m, c in zip(models, colors)],
        loc="upper left", bbox_to_anchor=(0.02, 0.93 if title else 0.99), ncol=len(models),
        frameon=False, fontsize=12, handlelength=1.6, handleheight=0.8, columnspacing=2.2,
    )
    fig.tight_layout(rect=(0, 0, 1, top_pad + (0.12 if nrows > 1 else 0.14)))
    fig.subplots_adjust(hspace=0.55, wspace=0.28)
    return fig


# ---------------------------------------------------------------------------
# 2. Trade-off plot: score vs cost (time, params, FLOPs) with labelled points
# ---------------------------------------------------------------------------
Point = tuple  # (x, y) | (x, y, label) | (x, y, label, "above"|"below"|"left"|"right")
_OFFS = {"above": (0, 9, "center", "bottom"), "below": (0, -10, "center", "top"),
         "left": (-10, 0, "right", "center"), "right": (10, 0, "left", "center")}


def tradeoff(
    panels: Mapping[str, Mapping[str, Sequence[Point]]],
    *,
    xlabel: str,
    ylabel: str,
    ncols: int = 2,
    xlim: Mapping[str, tuple] | None = None,
    ylim: Mapping[str, tuple] | None = None,
    legend_loc: str = "lower right",
):
    """``panels[panel_title][series] = [(x, y, label, pos), ...]``.

    Series order sets style: first = strong blue star, second = light blue
    triangle, ... Point labels are bold; ``pos`` defaults to "above".
    """
    names = list(panels)
    ncols = min(ncols, len(names))
    nrows = math.ceil(len(names) / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(6.6 * ncols, 4.6 * nrows), squeeze=False)
    for ax, name in zip(axes.flat, names):
        for i, (series, pts) in enumerate(panels[name].items()):
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            mk = MARKERS[i % len(MARKERS)]
            ax.plot(xs, ys, color=LINES[i % len(LINES)], lw=2.4, marker=mk,
                    ms=16 if mk == "*" else 11, label=series, zorder=3)
            for p in pts:
                if len(p) >= 3 and p[2]:
                    dx, dy, ha, va = _OFFS[p[3] if len(p) > 3 else "above"]
                    ax.annotate(p[2], (p[0], p[1]), xytext=(dx, dy), textcoords="offset points",
                                ha=ha, va=va, fontsize=13, fontweight="bold", color=INK)
        ax.set_title(name, fontsize=19, pad=12)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.margins(x=0.12, y=0.15)
        if xlim and name in xlim:
            ax.set_xlim(*xlim[name])
        if ylim and name in ylim:
            ax.set_ylim(*ylim[name])
        ax.legend(loc=legend_loc, prop={"weight": "bold", "size": 12}, borderpad=0.7)
    for ax in list(axes.flat)[len(names):]:
        ax.set_visible(False)
    fig.tight_layout(w_pad=3)
    return fig


# ---------------------------------------------------------------------------
# 3. Training curves: loss / metrics vs step, optional EMA smoothing
# ---------------------------------------------------------------------------
def _ema(v: np.ndarray, alpha: float) -> np.ndarray:
    out = np.empty_like(v, dtype=float)
    acc = v[0]
    for i, x in enumerate(v):
        acc = alpha * acc + (1 - alpha) * x
        out[i] = acc
    return out


def training_curves(
    runs: Mapping[str, Mapping[str, tuple[Sequence[float], Sequence[float]]]],
    *,
    metrics: Sequence[str] | None = None,
    smooth: float = 0.0,
    xlabel: str = "step",
    logy: Iterable[str] = (),
    best: Mapping[str, str] | None = None,
):
    """``runs[run_name][metric] = (steps, values)``; one panel per metric.

    ``smooth`` in [0, 1) draws an EMA line over the faint raw curve (only for
    series with >= 50 points; sparse eval series are drawn raw).
    ``best={"val/acc": "max", "val/loss": "min"}`` marks each run's best point.
    """
    if metrics is None:
        metrics = list(dict.fromkeys(m for r in runs.values() for m in r))
    logy = set(logy)
    fig, axes = plt.subplots(1, len(metrics), figsize=(5.6 * len(metrics), 4.2), squeeze=False)
    for ax, metric in zip(axes.flat, metrics):
        for i, (run, data) in enumerate(runs.items()):
            if metric not in data:
                continue
            s, v = (np.asarray(a, dtype=float) for a in data[metric])
            c = LINES[i % len(LINES)]
            if smooth and len(v) >= 50:  # sparse series (eval every N steps) stay raw
                ax.plot(s, v, color=c, lw=1, alpha=0.25)
                ax.plot(s, _ema(v, smooth), color=c, lw=2.2, label=run)
            else:
                ax.plot(s, v, color=c, lw=2.2, label=run)
            if best and metric in best:
                j = int(np.argmax(v) if best[metric] == "max" else np.argmin(v))
                ax.plot(s[j], v[j], marker="*", ms=14, color=c, zorder=4)
                ax.annotate(f"{v[j]:.3g}", (s[j], v[j]), xytext=(0, 9), textcoords="offset points",
                            ha="center", fontsize=11, fontweight="bold")
        ax.set_title(metric, loc="left", fontsize=15)
        ax.set_xlabel(xlabel)
        if metric in logy:
            ax.set_yscale("log")
        ax.legend(fontsize=10)
    fig.tight_layout(w_pad=2.5)
    return fig


# ---------------------------------------------------------------------------
# 4. Confusion matrix
# ---------------------------------------------------------------------------
def confusion_matrix(cm, labels: Sequence[str], *, normalize: bool = True, title: str | None = None):
    """Rows = true class, columns = predicted. ``normalize`` shows row-wise %,
    with raw counts underneath."""
    cm = np.asarray(cm, dtype=float)
    shown = cm / cm.sum(axis=1, keepdims=True).clip(min=1) if normalize else cm
    n = len(labels)
    fig, ax = plt.subplots(figsize=(1.0 * n + 2.4, 1.0 * n + 1.6))
    ax.imshow(shown, cmap=CMAP, vmin=0, vmax=1 if normalize else shown.max())
    ax.grid(False)
    for i in range(n):
        for j in range(n):
            dark = shown[i, j] > (0.55 if normalize else 0.55 * shown.max())
            txt = f"{shown[i, j]:.0%}\n{int(cm[i, j])}" if normalize else f"{int(cm[i, j])}"
            ax.text(j, i, txt, ha="center", va="center", fontsize=11,
                    color="white" if dark else INK, fontweight="bold" if i == j else "normal")
    ax.set_xticks(range(n), labels, rotation=35 if max(map(len, labels)) > 6 else 0, ha="right" if max(map(len, labels)) > 6 else "center")
    ax.set_yticks(range(n), labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    for sp in ax.spines.values():
        sp.set_visible(False)
    if title:
        ax.set_title(title, loc="left", pad=12)
    fig.tight_layout()
    return fig
