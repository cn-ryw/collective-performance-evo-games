"""Configuration objects for the reproduction project."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Tuple


DEFAULT_ETA_GRID: Tuple[float, ...] = tuple(round(step / 10, 1) for step in range(11))
ModeName = Literal["debug", "final"]


@dataclass(frozen=True)
class ReproParams:
    """Runtime parameters shared by simulation and theory modules."""

    n: int = 100
    beta: float = 0.001
    delta_a: float = 11.0
    delta_b: float = 1.0
    eta_grid: Tuple[float, ...] = DEFAULT_ETA_GRID
    simulation_runs: int = 60
    dynamic_runs: int = 60
    simulation_batch_size: int = 20
    theory_solver_tol: float = 1e-9
    theory_solver_maxiter: int = 400
    max_steps_per_run: int = 15000
    dynamic_g_values: Tuple[float, ...] = (100.0, float("inf"))
    seed: int = 20260511

    @property
    def merit_gap(self) -> float:
        return self.delta_a - self.delta_b


def params_for_mode(mode: ModeName, seed: int | None = None) -> ReproParams:
    """Return run parameters tuned for either quick checks or full reproduction."""

    seed = DEFAULT_PARAMS.seed if seed is None else seed
    if mode == "debug":
        return ReproParams(
            n=25,
            simulation_runs=12,
            dynamic_runs=12,
            simulation_batch_size=6,
            theory_solver_tol=1e-8,
            theory_solver_maxiter=120,
            max_steps_per_run=6000,
            seed=seed,
        )
    if mode == "final":
        return ReproParams(
            simulation_runs=1_000_000,
            dynamic_runs=1_000_000,
            simulation_batch_size=10_000,
            theory_solver_tol=1e-10,
            theory_solver_maxiter=800,
            max_steps_per_run=20000,
            seed=seed,
        )
    raise ValueError(f"Unsupported mode: {mode}")


DEFAULT_PARAMS = ReproParams()


PAPER_PARAMS = ReproParams(
    n=100,
    beta=0.001,
    delta_a=11.0,
    delta_b=1.0,
    eta_grid=DEFAULT_ETA_GRID,
    simulation_runs=1_000_000,
    dynamic_runs=1_000_000,
    simulation_batch_size=10_000,
    theory_solver_tol=1e-10,
    theory_solver_maxiter=800,
    max_steps_per_run=20000,
    dynamic_g_values=(100.0, float("inf")),
    seed=20260511,
)
