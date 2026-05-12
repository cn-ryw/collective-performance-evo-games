"""Render final static paper figures from theory and simulation CSVs."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import ROOT

from paper_repro.io_utils import FIGURES_DIR, RESULTS_DIR, read_csv
from paper_repro.plotting import plot_figure


def _to_float_rows(rows):
    converted = []
    for row in rows:
        converted.append({key: (float(value) if key not in {"network", "rule"} else value) for key, value in row.items()})
    return converted


def _plot_static(network_name: str, figure_name: str, simulation_rows, theory_rows) -> None:
    sim_series = {
        "label": "simulation",
        "x": [row["eta"] for row in simulation_rows],
        "y": [row["f_a"] for row in simulation_rows],
        "color": "#1f77b4",
    }
    if simulation_rows and "se_f_a" in simulation_rows[0]:
        sim_series["y_err"] = [row.get("se_f_a", 0.0) for row in simulation_rows]
    plot_figure(
        name=figure_name,
        series=[
            sim_series,
            {
                "label": "theory",
                "x": [row["eta"] for row in theory_rows],
                "y": [row["f_a"] for row in theory_rows],
                "color": "#ff7f9f",
            },
        ],
        output_path=FIGURES_DIR / f"{figure_name}_{network_name}.svg",
        x_label="Preference of social learning, eta",
        y_label="Average fraction, f_A",
        title=f"{figure_name} - {network_name}",
        reference_y=0.5,
    )


def _plot_figure_three(network_name: str, theory_rows) -> None:
    plot_figure(
        name="figure3",
        series=[
            {
                "label": "theory f_A",
                "x": [row["eta"] for row in theory_rows],
                "y": [row["f_a"] for row in theory_rows],
                "color": "#ff7f9f",
            },
            {
                "label": "eta f_AS + (1-eta) f_AI",
                "x": [row["eta"] for row in theory_rows],
                "y": [row["f_additive"] for row in theory_rows],
                "color": "#1f77b4",
            },
        ],
        output_path=FIGURES_DIR / f"figure3_{network_name}.svg",
        x_label="Preference of social learning, eta",
        y_label="Average fraction, f_A",
        title=f"Figure 3 - {network_name}",
        reference_y=0.5,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", choices=("regular", "newman_watts", "barabasi_albert", "all"), default="all")
    args = parser.parse_args()

    networks = ("regular", "newman_watts", "barabasi_albert") if args.network == "all" else (args.network,)
    for network_name in networks:
        theory_rows = _to_float_rows(read_csv(RESULTS_DIR / f"figure2_{network_name}_theory.csv"))
        simulation_rows = _to_float_rows(read_csv(RESULTS_DIR / f"figure2_{network_name}_simulation.csv"))
        if theory_rows and simulation_rows:
            _plot_static(network_name, "figure2", simulation_rows, theory_rows)
            _plot_figure_three(network_name, theory_rows)
        theory_rows_rule2 = _to_float_rows(read_csv(RESULTS_DIR / f"figure4_{network_name}_theory.csv"))
        simulation_rows_rule2 = _to_float_rows(read_csv(RESULTS_DIR / f"figure4_{network_name}_simulation.csv"))
        if theory_rows_rule2 and simulation_rows_rule2:
            _plot_static(network_name, "figure4", simulation_rows_rule2, theory_rows_rule2)


if __name__ == "__main__":
    main()
