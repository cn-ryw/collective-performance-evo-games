# Collective Performance in Evolutionary Games

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/numpy-2.4-013243.svg)](https://numpy.org/)
[![SciPy](https://img.shields.io/badge/scipy-latest-8CAAE6.svg)](https://scipy.org/)
[![NetworkX](https://img.shields.io/badge/networkx-latest-2C3E50.svg)](https://networkx.org/)
[![Tests](https://img.shields.io/badge/tests-19%20passed-success.svg)](tests/)
[![Status](https://img.shields.io/badge/reproduction-S1%20stage-yellow.svg)](docs/assessment.md)

Reproduction framework for *"Collective Performance Induced by Social and Individual Learning in Any Population Structure: An Evolutionary Game Approach"* (IEEETAI 2026).

---

## Overview

This project investigates how the balance between **social learning** (copying neighbors) and **individual learning** (evaluating options directly) shapes collective decision-making in networked populations. The key question: *under what conditions does a group converge on the superior option?*

We implement two complementary approaches:

| Approach | Method | Output |
|----------|--------|--------|
| **Analytical theory** | Weak-selection coalescence (τ₂, τ₃ moments) | Figures 2–4 theory curves |
| **Monte Carlo simulation** | Moran process with batch accumulation | Figures 2, 4, 5 simulation curves |

Three network topologies are studied: **regular ring**, **Newman-Watts small-world**, and **Barabasi-Albert scale-free**.

## Quick Start

### Prerequisites

- Python 3.12+ with `numpy`, `scipy`, `networkx`, `matplotlib`
- Dependencies are vendored in `.venv_lib/` — no `pip install` needed

### Setup

```powershell
# Set environment (Windows PowerShell)
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"

# Or use the bundled runtime:
$pythonExe = "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
```

### Run the smoke test (30 seconds)

```powershell
& $pythonExe scripts/run_smoke.py
```

### Run all tests

```powershell
& $pythonExe -m pytest tests -q
```

## Usage

### 1. Generate theory curves

```powershell
& $pythonExe scripts/run_static_theory_paper.py
```

Writes `results/figure*_*_theory.csv` for Figures 2–4.

### 2. Accumulate simulation batches

```powershell
# Single batch: regular network, Figure 2, 200 runs per η
& $pythonExe scripts/run_static_simulation_batches.py `
    --network regular --figure figure2 --batch-runs 200 --batches 1

# Targeted accumulation to 10,000 runs per η
& $pythonExe scripts/run_static_until_runs.py `
    --network regular --figure figure2 --target-runs 10000
```

### 3. Rebuild summaries and figures

```powershell
& $pythonExe scripts/build_static_simulation_summary.py --network all --figure all
& $pythonExe scripts/render_static_paper_figures.py --network all
```

### 4. Check progress

```powershell
& $pythonExe scripts/report_static_progress.py
```

## Project Structure

```
├── src/paper_repro/           # Core library
│   ├── theory.py              # Weak-selection coalescence theory
│   ├── dynamics.py            # Monte Carlo simulation engine
│   ├── networks.py            # Network topology generators
│   ├── config.py              # Parameters (ReproParams dataclass)
│   ├── plotting.py            # Publication-style figure rendering
│   └── io_utils.py            # CSV I/O + cache keys
├── scripts/                   # CLI entrypoints
│   ├── run_static_theory_paper.py
│   ├── run_static_simulation_batches.py
│   ├── run_static_until_runs.py
│   ├── build_static_simulation_summary.py
│   ├── render_static_paper_figures.py
│   └── report_static_progress.py
├── tests/                     # pytest (19 tests)
├── results/                   # Theory + simulation CSVs
├── figures/                   # SVG + PNG outputs
└── docs/
    ├── reproduction.md        # Detailed operations guide
    └── assessment.md          # Reproduction evaluation report
```

## Key Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| `n` | 100 | Population size |
| `β` | 0.001 | Selection intensity |
| `δ_A` | 11.0 | Payoff for option A |
| `δ_B` | 1.0 | Payoff for option B |
| `η` | 0.0–1.0 | Social learning preference |
| Paper runs/η | 1,000,000 | Target for publication quality |

## Reproduction Status

| Component | Status | Progress |
|-----------|--------|----------|
| Theory (Figs 2–4) | :white_check_mark: Complete | 100% |
| Simulation (Fig 2) | :hourglass: Accumulating | ~0.3% |
| Simulation (Fig 4) | :hourglass: Accumulating | ~0.1% |
| Simulation (Fig 5) | :x: Not started | 0% |

> **Current verdict**: The framework is algorithmically correct, but the simulation data is far from paper scale (~66M runs needed). See [`docs/assessment.md`](docs/assessment.md) for the full evaluation.

## Technical Highlights

- **Symmetry-accelerated theory**: For the regular ring, translation symmetry reduces the τ₃ state space from O(N³) to O(N²), making N=100 analytically tractable
- **Resumable simulation**: Batch results are persisted as CSV rows, allowing interrupted runs to resume without data loss
- **MC error bars**: Standard errors are propagated through the fixation probability estimator and visualized as shaded bands
- **Immutable design**: All parameters and network data use frozen dataclasses for safety

## References

Sun S, Wang X, Sanalitro D, et al. *Agile and Cooperative Aerial Manipulation of a Cable-Suspended Load*. Science Robotics, 2025.
