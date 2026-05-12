"""Rebuild static-network theory outputs using the paper's N=100 settings."""

from __future__ import annotations

from _bootstrap import ROOT

from paper_repro.config import PAPER_PARAMS
from paper_repro.dynamics import RULE_BENCHMARK, RULE_PRIMARY
from paper_repro.io_utils import FIGURES_DIR, RESULTS_DIR, ensure_project_dirs, write_csv
from paper_repro.networks import build_static_networks
from paper_repro.plotting import plot_figure
from paper_repro.theory import compute_theory_curve


def _plot_static(network_name: str, figure_name: str, theory_rows) -> None:
    plot_figure(
        name=figure_name,
        series=[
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
        title=f"{figure_name} - {network_name} (paper theory)",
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
        title=f"Figure 3 - {network_name} (paper theory)",
        reference_y=0.5,
    )


def main() -> None:
    ensure_project_dirs()
    params = PAPER_PARAMS
    networks = build_static_networks(seed=params.seed, n=params.n)
    for network_name, network in networks.items():
        for rule, figure_name in ((RULE_PRIMARY, "figure2"), (RULE_BENCHMARK, "figure4")):
            theory_rows = compute_theory_curve(network, params.eta_grid, rule, params)
            write_csv(RESULTS_DIR / f"{figure_name}_{network_name}_theory.csv", theory_rows)
            _plot_static(network_name, figure_name, theory_rows)
            if rule == RULE_PRIMARY:
                write_csv(RESULTS_DIR / f"figure3_{network_name}_theory.csv", theory_rows)
                _plot_figure_three(network_name, theory_rows)
    print(f"Static paper-theory artifacts written under: {ROOT}")


if __name__ == "__main__":
    main()
