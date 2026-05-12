"""Aggregate batched static simulations into figure-ready CSVs."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from _bootstrap import ROOT

from paper_repro.config import PAPER_PARAMS
from paper_repro.io_utils import RESULTS_DIR, read_csv, write_csv


def _batch_file(network_name: str, figure_name: str, eta: float) -> Path:
    safe_eta = f"{eta:.1f}".replace(".", "p")
    return RESULTS_DIR / "batches" / f"{figure_name}_{network_name}_eta_{safe_eta}.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", choices=("regular", "newman_watts", "barabasi_albert", "all"), default="all")
    parser.add_argument("--figure", choices=("figure2", "figure4", "all"), default="all")
    args = parser.parse_args()

    params = PAPER_PARAMS
    networks = ("regular", "newman_watts", "barabasi_albert") if args.network == "all" else (args.network,)
    figures = ("figure2", "figure4") if args.figure == "all" else (args.figure,)

    for network_name in networks:
        for figure_name in figures:
            rows = []
            for eta in params.eta_grid:
                batch_rows = read_csv(_batch_file(network_name, figure_name, eta))
                seen_indices = set()
                deduped_rows = []
                dupes = 0
                for row in batch_rows:
                    idx = row.get("batch_index")
                    if idx is not None:
                        if idx in seen_indices:
                            dupes += 1
                            continue
                        seen_indices.add(idx)
                    deduped_rows.append(row)
                if dupes > 0:
                    print(f"WARNING: removed {dupes} duplicate batch rows in {figure_name}_{network_name} eta={eta}")
                total_runs = sum(float(row["runs"]) for row in deduped_rows)
                total_fix_a = sum(float(row["fixation_a_count"]) for row in deduped_rows)
                total_fix_b = sum(float(row["fixation_b_count"]) for row in deduped_rows)
                if total_runs == 0:
                    rho_a = 0.0
                    rho_b = 0.0
                    f_a = 0.5
                    se_fa = 0.0
                else:
                    rho_a = total_fix_a / total_runs
                    rho_b = total_fix_b / total_runs
                    se_rho_a = math.sqrt(rho_a * (1.0 - rho_a) / total_runs)
                    se_rho_b = math.sqrt(rho_b * (1.0 - rho_b) / total_runs)
                    rho_sum = rho_a + rho_b
                    if rho_sum > 0:
                        f_a = rho_a / rho_sum
                        se_fa_num = (rho_b * se_rho_a) ** 2 + (rho_a * se_rho_b) ** 2
                        se_fa = math.sqrt(se_fa_num) / (rho_sum ** 2)
                    else:
                        f_a = 0.5
                        se_fa = 0.0
                rows.append(
                    {
                        "rho_a": rho_a,
                        "rho_b": rho_b,
                        "f_a": f_a,
                        "se_rho_a": float(se_rho_a),
                        "se_rho_b": float(se_rho_b),
                        "se_f_a": float(se_fa),
                        "runs": total_runs,
                        "eta": eta,
                        "network": network_name,
                        "rule": "primary" if figure_name == "figure2" else "benchmark",
                    }
                )
            output_path = RESULTS_DIR / f"{figure_name}_{network_name}_simulation.csv"
            if output_path.exists():
                output_path.unlink()
            write_csv(output_path, rows)
            print(f"wrote summary: {figure_name}_{network_name}_simulation.csv")


if __name__ == "__main__":
    main()
