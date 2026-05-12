"""Run a tiny end-to-end smoke test for the reproduction project."""

from __future__ import annotations

from pathlib import Path

from _bootstrap import ROOT

from paper_repro.config import ReproParams
from paper_repro.dynamics import RULE_PRIMARY, simulate_curve
from paper_repro.io_utils import FIGURES_DIR, RESULTS_DIR, ensure_project_dirs, write_csv
from paper_repro.networks import make_regular_ring
from paper_repro.plotting import plot_figure
from paper_repro.theory import compute_theory_curve


def main() -> None:
    ensure_project_dirs()
    params = ReproParams(
        n=12,
        eta_grid=(0.0, 0.5, 1.0),
        simulation_runs=8,
        dynamic_runs=8,
        simulation_batch_size=4,
        max_steps_per_run=4000,
        seed=12345,
    )
    network = make_regular_ring(n=params.n, k=4, name="smoke_regular")
    simulation_rows = simulate_curve(network, params.eta_grid, RULE_PRIMARY, params)
    theory_rows = compute_theory_curve(network, params.eta_grid, RULE_PRIMARY, params)
    write_csv(RESULTS_DIR / "smoke_simulation.csv", simulation_rows)
    write_csv(RESULTS_DIR / "smoke_theory.csv", theory_rows)
    plot_figure(
        name="smoke",
        series=[
            {
                "label": "simulation",
                "x": [row["eta"] for row in simulation_rows],
                "y": [row["f_a"] for row in simulation_rows],
                "color": "#1f77b4",
            },
            {
                "label": "theory",
                "x": [row["eta"] for row in theory_rows],
                "y": [row["f_a"] for row in theory_rows],
                "color": "#ff7f9f",
            },
        ],
        output_path=FIGURES_DIR / "smoke.svg",
        x_label="Preference of social learning, eta",
        y_label="Average fraction, f_A",
        title="Smoke reproduction",
        reference_y=0.5,
    )
    print(f"Smoke results written under: {ROOT}")


if __name__ == "__main__":
    main()
