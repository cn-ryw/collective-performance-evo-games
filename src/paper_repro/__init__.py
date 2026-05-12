"""Reproduction toolkit for the IEEETAI 2026 collective decision-making paper."""

from .config import DEFAULT_PARAMS, ReproParams
from .dynamics import (
    simulate_dynamic_curve,
    simulate_fixation_probabilities,
    simulate_fixation_probabilities_batched,
)
from .plotting import plot_figure
from .theory import compute_theory_curve

__all__ = [
    "DEFAULT_PARAMS",
    "ReproParams",
    "compute_theory_curve",
    "plot_figure",
    "simulate_dynamic_curve",
    "simulate_fixation_probabilities",
    "simulate_fixation_probabilities_batched",
]
