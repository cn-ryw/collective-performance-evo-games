# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Reproduction of: *"Collective Performance Induced by Social and Individual Learning in Any Population Structure: An Evolutionary Game Approach"* (IEEETAI 2026).

The paper studies how social vs. individual learning affects collective decision-making in evolutionary games on different network topologies. The project implements both **analytical theory** (weak-selection approximation via coalescence times) and **Monte Carlo simulation** (fixation probability estimation).

## Python Environment

The project uses a bundled CPython runtime with vendored dependencies (no virtualenv or pip required):

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" <script>.py
```

Dependencies (in `.venv_lib/`): numpy, scipy, networkx, matplotlib.

## Key Commands

**Run all tests:**
```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m pytest tests -q
```

**Static theory generation** (Figures 2, 3, 4 theory curves):
```powershell
$env:PYTHONPATH = "..."
& ".../python.exe" scripts/run_static_theory_paper.py
```

**Static simulation batch accumulation:**
```powershell
# One batch per network for a specific figure:
& ".../python.exe" scripts/run_static_simulation_batches.py --network all --figure figure2 --batch-runs 200 --batches 1
# Targeted accumulation to a run floor:
& ".../python.exe" scripts/run_static_until_runs.py --network regular --figure figure2 --target-runs 3000
```

**Rebuild summaries and figures after simulation:**
```powershell
& ".../python.exe" scripts/build_static_simulation_summary.py --network all --figure all
& ".../python.exe" scripts/render_static_paper_figures.py --network all
```

**Check accumulated simulation progress:**
```powershell
& ".../python.exe" scripts/report_static_progress.py
```

**Dynamic Figure 5:**
```powershell
& ".../python.exe" scripts/run_dynamic_reproduction.py --mode final --runs <target_runs>
```

**Smoke test (quick end-to-end check):**
```powershell
& ".../python.exe" scripts/run_smoke.py
```

## Architecture

```
src/paper_repro/          ← library (all logic lives here)
scripts/                  ← CLI entrypoints; import from paper_repro
tests/                    ← pytest; import from paper_repro
results/                  ← CSVs (theory, simulation summaries, batches)
results/batches/          ← authoritative simulation source data
results/cache/            ← cached theory intermediates (τ₂, τ₃)
figures/                  ← rendered PNG/SVG outputs
```

### Core data flow

1. **networks.py** builds a `Network` (frozen dataclass: `graph`, `adjacency`, `degree_vector`). Three static topologies: regular ring (k=4), Newman-Watts (k=4, p=0.1), Barabasi-Albert (m0=3, m=3). The dynamic experiment uses a square lattice + BA pair.

2. **theory.py** computes fixation probability analytically via weak-selection theory:
   - Solves for coalescence times τ₂ (pair) and τ₃ (triple) with sparse linear systems (direct solver for ≤20k states, iterative Krylov for larger)
   - Exploits translation symmetry for the regular ring (closed-form ring-distance lookup instead of full state space)
   - Caches τ₂/τ₃ tensors in `results/cache/` keyed by adjacency hash + parameters
   - Derives `f_A(η)` from moments via `compute_theory_curve()`

3. **dynamics.py** implements Monte Carlo fixation probability estimation:
   - Two social-learning rules: `RULE_PRIMARY` (relative neighbor-option difference) and `RULE_BENCHMARK` (absolute deviation from half-degree)
   - `simulate_fixation_batch_counts()` returns raw counts for resumable batch accumulation
   - `simulate_dynamic_curve()` alternates between square lattice and BA network every g steps

4. **config.py**: `ReproParams` (frozen dataclass) — all numerical parameters including n=100, β=0.001, δ_A=11.0, δ_B=1.0, η grid [0.0..1.0], solver tolerances. `params_for_mode("debug"|"final")` scales run counts for quick checks vs. paper-scale execution.

5. **plotting.py**: Matplotlib Agg backend, `plot_figure()` renders one SVG + one PNG per figure.

6. **io_utils.py**: `write_csv()` / `read_csv()` for result files; `stable_hash()` for cache keys (SHA-1 of sorted JSON payload).

### Simulation result layering (source of truth)

1. `results/batches/*.csv` — authoritative raw counts from Monte Carlo batches
2. `results/figure*_simulation.csv` — summaries derived from batch files
3. `figures/figure*.png` / `figures/figure*.svg` — rendered from theory + simulation CSVs

Interruptions during long-running simulation may advance batch files without refreshing summaries/figures. After interruption, rebuild summaries and re-render.

### Analytical shortcuts

The regular ring (k=4 periodic lattice) has translation symmetry that reduces the τ₂ state space from O(N²) to O(N) and τ₃ from O(N³) to O(N²) via `_solve_tau2_regular_ring()` and `_solve_tau3_regular_ring()`. The generic-path linear system becomes unwieldy for N=100 (τ₃ has ~170k states), so the symmetry-optimized path is essential for paper-scale theory on the regular ring.

## File conventions

- All source files use `from __future__ import annotations` and f-string formatting
- Frozen dataclasses for immutable data (parameters, moments, networks)
- Scripts bootstrap via `scripts/_bootstrap.py`; tests via `tests/_bootstrap.py` — both add `.venv_lib` and `src` to sys.path

## Current Status (2026-05-12)

- Theory: fully implemented and correct for Figures 2-4
- Simulation: algorithmically correct, ~300k total runs accumulated (~0.5% of paper target)
- SW quality: 4 code fixes applied, 19 tests passing, MC error bars + dedup added
- Paper-scale reproduction requires ~66M simulation runs (estimated weeks-months of compute)
- See `docs/assessment.md` for full evaluation report
