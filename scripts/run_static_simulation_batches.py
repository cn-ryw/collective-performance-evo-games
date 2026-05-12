"""Run resumable paper-scale static simulations in batches."""

from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import ROOT

from paper_repro.config import PAPER_PARAMS
from paper_repro.dynamics import RULE_BENCHMARK, RULE_PRIMARY, simulate_fixation_batch_counts
from paper_repro.io_utils import RESULTS_DIR, ensure_project_dirs, read_csv, write_csv
from paper_repro.networks import build_static_networks


def _batch_file(network_name: str, figure_name: str, eta: float) -> Path:
    safe_eta = f"{eta:.1f}".replace(".", "p")
    return RESULTS_DIR / "batches" / f"{figure_name}_{network_name}_eta_{safe_eta}.csv"


def _append_batch_row(path: Path, row: dict[str, float]) -> None:
    existing = read_csv(path)
    normalized_existing = [
        {
            key: value
            for key, value in entry.items()
        }
        for entry in existing
    ]
    normalized_existing.append({key: row[key] for key in row})
    write_csv(path, normalized_existing)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", choices=("regular", "newman_watts", "barabasi_albert", "all"), default="all")
    parser.add_argument("--figure", choices=("figure2", "figure4", "all"), default="all")
    parser.add_argument("--batch-runs", type=int, default=200)
    parser.add_argument("--batches", type=int, default=1)
    parser.add_argument("--seed", type=int, default=PAPER_PARAMS.seed)
    args = parser.parse_args()

    ensure_project_dirs()
    params = PAPER_PARAMS
    networks = build_static_networks(seed=params.seed, n=params.n)
    selected_networks = networks if args.network == "all" else {args.network: networks[args.network]}
    figure_rules = {
        "figure2": RULE_PRIMARY,
        "figure4": RULE_BENCHMARK,
    }
    selected_figures = figure_rules if args.figure == "all" else {args.figure: figure_rules[args.figure]}

    for network_name, network in selected_networks.items():
        for figure_name, rule in selected_figures.items():
            for eta_index, eta in enumerate(params.eta_grid):
                batch_path = _batch_file(network_name, figure_name, eta)
                for batch_index in range(args.batches):
                    seed = args.seed + eta_index * 100_000 + batch_index * 1_000 + (0 if figure_name == "figure2" else 500_000)
                    result = simulate_fixation_batch_counts(
                        network=network,
                        eta=float(eta),
                        rule=rule,
                        params=params,
                        runs=args.batch_runs,
                        seed=seed,
                    )
                    result["batch_index"] = float(len(read_csv(batch_path)))
                    _append_batch_row(batch_path, result)
                    print(f"saved batch: {figure_name} {network_name} eta={eta:.1f} batch={int(result['batch_index'])}")


if __name__ == "__main__":
    main()
