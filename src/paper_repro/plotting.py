"""Matplotlib plotting helpers for publication-style figures."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DEFAULT_COLORS = ["#f48aa7", "#1f77b4", "#2ca02c", "#d62728", "#9467bd"]


def plot_figure(
    name: str,
    series: List[Dict[str, object]],
    output_path: Path,
    x_label: str,
    y_label: str,
    title: str,
    reference_y: float | None = None,
    width: int = 7,
    height: int = 5.4,
) -> None:
    figure, axis = plt.subplots(figsize=(width, height))
    for index, item in enumerate(series):
        color = item.get("color", DEFAULT_COLORS[index % len(DEFAULT_COLORS)])
        xs = [float(x) for x in item["x"]]
        ys = [float(y) for y in item["y"]]
        axis.plot(
            xs,
            ys,
            label=str(item["label"]),
            color=str(color),
            linestyle=str(item.get("linestyle", "-")),
            marker=str(item.get("marker", ">")),
            linewidth=float(item.get("linewidth", 2.2)),
            markersize=float(item.get("markersize", 5.5)),
        )
        if "y_err" in item and item["y_err"] is not None:
            y_errs = [float(e) for e in item["y_err"]]
            axis.fill_between(
                xs,
                [y - e for y, e in zip(ys, y_errs)],
                [y + e for y, e in zip(ys, y_errs)],
                color=str(color),
                alpha=0.15,
            )
    if reference_y is not None:
        axis.axhline(reference_y, color="#666666", linestyle="--", linewidth=1.8)
        axis.text(
            0.53,
            reference_y - 0.01,
            f"$f_A={reference_y:.1f}$",
            fontsize=13,
            color="#333333",
            transform=axis.get_yaxis_transform(which="grid"),
        )
    axis.set_xlim(0.0, 1.0)
    axis.set_ylim(0.0, 1.0)
    axis.set_xlabel(x_label, fontsize=13)
    axis.set_ylabel(y_label, fontsize=13)
    axis.set_title(title, fontsize=14)
    axis.legend(frameon=False, fontsize=11, loc="best")
    axis.grid(False)
    axis.tick_params(labelsize=11, direction="in", top=True, right=True)
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, format=output_path.suffix.lstrip(".") or "svg")
    if output_path.suffix.lower() == ".svg":
        png_path = output_path.with_suffix(".png")
        figure.savefig(png_path, format="png", dpi=200)
    plt.close(figure)
