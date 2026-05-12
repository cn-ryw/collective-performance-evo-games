# Paper Reproduction Project

This repository contains the reproduction workflow for the paper:

`Collective Performance Induced by Social and Individual Learning in Any Population Structure: An Evolutionary Game Approach`

## Current Status
- Theory reproduction for static Figures 2, 3, and 4 is implemented and numerically usable.
- Static Monte Carlo reproduction is implemented with resumable batch accumulation.
- Dynamic Figure 5 is still only available as a small-sample run and has not been pushed to the final paper-scale sample budget.

At the time of writing, the project is best described as:

- theory: reproduced for the static results
- static simulation: runnable and accumulating toward convergence
- dynamic simulation: runnable, but not yet converged at paper scale

## Directory Layout
- `src/paper_repro/`: theory, simulation, plotting, configuration, I/O
- `scripts/`: entrypoints for theory generation, batch simulation, summaries, rendering, and orchestration
- `tests/`: regression and theory checks
- `results/`: generated CSV outputs
- `results/batches/`: authoritative simulation source data
- `results/cache/`: cached theory intermediates
- `figures/`: generated PNG/SVG figures
- `docs/reproduction.md`: detailed reproduction guide

## Recommended Workflow
1. Generate or refresh paper-scale static theory.
2. Accumulate static simulation batches until the curves are stable.
3. Rebuild static summaries and figures.
4. Run dynamic Figure 5 at a larger sample budget.
5. Update documentation and assess whether the paper has been fully reproduced.

See [docs/reproduction.md](/e:/阮景/科研/群体决策与博弈/docs/reproduction.md) for the full operational guide.
