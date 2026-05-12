"""Report the current accumulated static simulation progress."""

from __future__ import annotations

from pathlib import Path

from _bootstrap import ROOT

from paper_repro.config import PAPER_PARAMS
from paper_repro.io_utils import read_csv


def main() -> None:
    for figure in ("figure2", "figure4"):
        print(figure)
        for network in ("regular", "newman_watts", "barabasi_albert"):
            totals = []
            for eta in PAPER_PARAMS.eta_grid:
                safe_eta = f"{eta:.1f}".replace(".", "p")
                rows = read_csv(Path(ROOT / "results" / "batches" / f"{figure}_{network}_eta_{safe_eta}.csv"))
                totals.append(sum(float(row["runs"]) for row in rows))
            print(f"  {network}: min_runs={min(totals):.0f}, max_runs={max(totals):.0f}")


if __name__ == "__main__":
    main()
