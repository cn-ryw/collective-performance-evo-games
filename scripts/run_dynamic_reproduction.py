"""Run dynamic-network reproductions for Figure 5."""

from __future__ import annotations

import argparse

from _bootstrap import ROOT

from paper_repro.config import DEFAULT_PARAMS, params_for_mode
from paper_repro.dynamics import RULE_PRIMARY, simulate_dynamic_curve
from paper_repro.io_utils import FIGURES_DIR, RESULTS_DIR, ensure_project_dirs, write_csv
from paper_repro.networks import build_dynamic_network_pair
from paper_repro.plotting import plot_figure


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("debug", "final"), default="debug")
    parser.add_argument("--runs", type=int, default=None)
    parser.add_argument("--seed", type=int, default=DEFAULT_PARAMS.seed)
    args = parser.parse_args()

    ensure_project_dirs()
    params = params_for_mode(args.mode, seed=args.seed)
    networks = build_dynamic_network_pair(seed=params.seed, n=params.n)
    effective_runs = args.runs or params.dynamic_runs
    rows_inf = simulate_dynamic_curve(
        eta_grid=params.eta_grid,
        g=float("inf"),
        params=params,
        networks=networks,
        runs=effective_runs,
        seed=params.seed,
        rule=RULE_PRIMARY,
    )
    rows_100 = simulate_dynamic_curve(
        eta_grid=params.eta_grid,
        g=100.0,
        params=params,
        networks=networks,
        runs=effective_runs,
        seed=params.seed + 500,
        rule=RULE_PRIMARY,
    )
    write_csv(RESULTS_DIR / "figure5_g_inf.csv", rows_inf)
    write_csv(RESULTS_DIR / "figure5_g_100.csv", rows_100)
    plot_figure(
        name="figure5",
        series=[
            {
                "label": "g = inf",
                "x": [row["eta"] for row in rows_inf],
                "y": [row["f_a"] for row in rows_inf],
                "color": "#ff7f9f",
            },
            {
                "label": "g = 100",
                "x": [row["eta"] for row in rows_100],
                "y": [row["f_a"] for row in rows_100],
                "color": "#1f77b4",
            },
        ],
        output_path=FIGURES_DIR / "figure5_dynamic.svg",
        x_label="Preference of social learning, eta",
        y_label="Average fraction, f_A",
        title="Figure 5 - dynamic networks",
        reference_y=0.5,
    )
    print(f"Dynamic reproduction artifacts written under: {ROOT}")


if __name__ == "__main__":
    main()
