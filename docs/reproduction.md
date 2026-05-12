# Reproduction Guide

## Paper
This project reproduces the paper:

`Collective Performance Induced by Social and Individual Learning in Any Population Structure: An Evolutionary Game Approach`

## What Is Implemented
- Static-network theory for Figures 2, 3, and 4
- Static-network Monte Carlo workflow for Figures 2 and 4
- Dynamic-network Monte Carlo workflow for Figure 5
- Result caching, batch accumulation, summary generation, and figure rendering

## Current Completion Status
At the current state of the repository:

- The static theory pipeline is implemented and produces paper-scale theory CSVs.
- The static simulation pipeline is implemented and can continue accumulating runs without losing past work.
- The static simulation curves are still sample-limited and have not yet fully converged to smooth paper-quality traces.
- The dynamic network experiment is still on an earlier small-sample result and requires a final long-run pass.

This means the repository is suitable for submission as a reproducible framework and partial reproduction, but it should not yet be described as a fully completed paper reproduction unless the remaining long-run simulations are finished.

## Environment
The project uses the local workspace dependency directory plus the bundled Python runtime:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m pytest tests -q
```

## Core Files
- [src/paper_repro/theory.py](/e:/阮景/科研/群体决策与博弈/src/paper_repro/theory.py)
- [src/paper_repro/dynamics.py](/e:/阮景/科研/群体决策与博弈/src/paper_repro/dynamics.py)
- [src/paper_repro/networks.py](/e:/阮景/科研/群体决策与博弈/src/paper_repro/networks.py)
- [scripts/run_static_theory_paper.py](/e:/阮景/科研/群体决策与博弈/scripts/run_static_theory_paper.py)
- [scripts/run_static_simulation_batches.py](/e:/阮景/科研/群体决策与博弈/scripts/run_static_simulation_batches.py)
- [scripts/build_static_simulation_summary.py](/e:/阮景/科研/群体决策与博弈/scripts/build_static_simulation_summary.py)
- [scripts/render_static_paper_figures.py](/e:/阮景/科研/群体决策与博弈/scripts/render_static_paper_figures.py)
- [scripts/run_static_until_runs.py](/e:/阮景/科研/群体决策与博弈/scripts/run_static_until_runs.py)
- [scripts/run_dynamic_reproduction.py](/e:/阮景/科研/群体决策与博弈/scripts/run_dynamic_reproduction.py)
- [scripts/report_static_progress.py](/e:/阮景/科研/群体决策与博弈/scripts/report_static_progress.py)

## Source of Truth for Results
There are three result layers:

1. `results/batches/`
   This is the authoritative source for static simulation accumulation.
2. `results/figure*_simulation.csv`
   These are summaries derived from the batch files.
3. `figures/figure*.png` and `figures/figure*.svg`
   These are rendered from the current theory and simulation CSVs.

If a long-running simulation is interrupted, the batch files may already contain new data even when the summary CSVs and figures have not yet been refreshed.

## Static Theory Workflow
Run:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\run_static_theory_paper.py
```

This updates:
- `results/figure2_*_theory.csv`
- `results/figure3_*_theory.csv`
- `results/figure4_*_theory.csv`

## Static Simulation Workflow
### One-off batch accumulation
Run one round of batches:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\run_static_simulation_batches.py --network all --figure figure2 --batch-runs 200 --batches 1
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\run_static_simulation_batches.py --network all --figure figure4 --batch-runs 100 --batches 1
```

### Targeted accumulation to a run floor
Use the automation driver:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\run_static_until_runs.py --network regular --figure figure2 --target-runs 3000
```

The driver may be interrupted by session time limits. If that happens, the batch files may still have advanced even if the summary CSVs have not yet been regenerated.

### Recover after interruption
After any interruption, always do:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\build_static_simulation_summary.py --network all --figure all
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\render_static_paper_figures.py --network all
```

### Check accumulated progress
Run:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\report_static_progress.py
```

## Dynamic Workflow
The dynamic experiment is still not at the final paper-scale run budget.

Run:

```powershell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
& "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts\run_dynamic_reproduction.py --mode final --runs <your_target_runs>
```

Recommended practice:
- run dynamic separately from static long-runs
- increase `runs` in stages
- inspect `results/figure5_g_100.csv` and `results/figure5_g_inf.csv` after each stage

## Delivery Guidance
At handoff time, the safest wording is:

- “Theoretical reproduction is implemented.”
- “Static simulation reproduction is implemented and accumulating toward convergence.”
- “Dynamic simulation workflow is implemented but still requires final large-sample execution.”

Do not claim the paper is fully reproduced unless:
- the static curves are sufficiently smooth and aligned with theory
- the dynamic Figure 5 has been rerun at a convincing sample budget
