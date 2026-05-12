"""Accumulate static simulations until each network/figure reaches a target run count."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from _bootstrap import ROOT

from paper_repro.config import PAPER_PARAMS
from paper_repro.io_utils import RESULTS_DIR, read_csv


def _batch_file(network_name: str, figure_name: str, eta: float) -> Path:
    safe_eta = f"{eta:.1f}".replace(".", "p")
    return RESULTS_DIR / "batches" / f"{figure_name}_{network_name}_eta_{safe_eta}.csv"


def _current_min_runs(network_name: str, figure_name: str) -> float:
    totals = []
    for eta in PAPER_PARAMS.eta_grid:
        rows = read_csv(_batch_file(network_name, figure_name, eta))
        totals.append(sum(float(row["runs"]) for row in rows))
    return min(totals) if totals else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", choices=("regular", "newman_watts", "barabasi_albert", "all"), default="all")
    parser.add_argument("--figure", choices=("figure2", "figure4", "all"), default="all")
    parser.add_argument("--target-runs", type=int, required=True)
    parser.add_argument("--seed", type=int, default=PAPER_PARAMS.seed)
    args = parser.parse_args()

    networks = ("regular", "newman_watts", "barabasi_albert") if args.network == "all" else (args.network,)
    figures = ("figure2", "figure4") if args.figure == "all" else (args.figure,)

    for figure_name in figures:
        batch_runs = 200 if figure_name == "figure2" else 100
        for network_name in networks:
            current_runs = _current_min_runs(network_name, figure_name)
            while current_runs < args.target_runs:
                command = [
                    sys.executable,
                    str(ROOT / "scripts" / "run_static_simulation_batches.py"),
                    "--network",
                    network_name,
                    "--figure",
                    figure_name,
                    "--batch-runs",
                    str(batch_runs),
                    "--batches",
                    "1",
                    "--seed",
                    str(args.seed + int(current_runs) + (0 if figure_name == "figure2" else 500_000)),
                ]
                subprocess.run(command, cwd=ROOT, check=True)
                current_runs = _current_min_runs(network_name, figure_name)
                print(f"{figure_name} {network_name}: min runs now {current_runs}")

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "build_static_simulation_summary.py"),
            "--network",
            args.network,
            "--figure",
            args.figure,
        ],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "render_static_paper_figures.py"),
            "--network",
            args.network,
        ],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    main()
