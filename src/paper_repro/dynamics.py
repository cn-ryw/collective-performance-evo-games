"""Simulation routines for the evolutionary learning process."""

from __future__ import annotations

import math
from typing import Dict, Iterable, List

import numpy as np

from .config import ReproParams
from .networks import Network, transition_matrix


RULE_PRIMARY = "primary"
RULE_BENCHMARK = "benchmark"


def logistic(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def option_score(option: int, params: ReproParams) -> float:
    return params.delta_a if option == 1 else params.delta_b


def individual_learning_probability(si: int, sj: int, params: ReproParams) -> float:
    return logistic(params.beta * (option_score(sj, params) - option_score(si, params)))


def _neighbor_counts(adjacency: np.ndarray, state: np.ndarray, i: int) -> Dict[int, float]:
    weights = adjacency[i]
    count_a = float(weights[state == 1].sum())
    count_b = float(weights[state == 0].sum())
    return {1: count_a, 0: count_b}


def social_learning_probability(
    adjacency: np.ndarray,
    state: np.ndarray,
    i: int,
    j: int,
    params: ReproParams,
    rule: str,
) -> float:
    counts = _neighbor_counts(adjacency, state, i)
    degree = float(adjacency[i].sum())
    if degree <= 0:
        return 0.0
    neighbor_option = int(state[j])
    focal_option = int(state[i])
    if rule == RULE_PRIMARY:
        diff = (counts[neighbor_option] - counts[focal_option]) / degree
        return logistic(params.beta * diff)
    if rule == RULE_BENCHMARK:
        diff = counts[neighbor_option] - degree / 2.0
        return logistic(params.beta * diff)
    raise ValueError(f"Unknown social-learning rule: {rule}")


def is_absorbing(state: np.ndarray) -> bool:
    return bool(np.all(state == state[0]))


def choose_neighbor(probabilities: np.ndarray, rng: np.random.Generator) -> int:
    indices = np.flatnonzero(probabilities > 0)
    if len(indices) == 0:
        raise ValueError("Focal node has no available neighbors.")
    weights = probabilities[indices]
    weights = weights / weights.sum()
    return int(rng.choice(indices, p=weights))


def update_state_once(
    adjacency: np.ndarray,
    state: np.ndarray,
    eta: float,
    rule: str,
    rng: np.random.Generator,
    params: ReproParams,
) -> np.ndarray:
    n = len(state)
    transition = transition_matrix(adjacency)
    focal = int(rng.integers(0, n))
    neighbor = choose_neighbor(transition[focal], rng)
    next_state = state.copy()
    if rng.random() < eta:
        copy_probability = social_learning_probability(adjacency, state, focal, neighbor, params, rule)
    else:
        copy_probability = individual_learning_probability(int(state[focal]), int(state[neighbor]), params)
    if rng.random() < copy_probability:
        next_state[focal] = state[neighbor]
    return next_state


def simulate_until_absorption(
    adjacency: np.ndarray,
    initial_state: np.ndarray,
    eta: float,
    rule: str,
    rng: np.random.Generator,
    params: ReproParams,
    max_steps: int | None = None,
) -> int:
    max_steps = max_steps or params.max_steps_per_run
    state = initial_state.astype(int).copy()
    for _ in range(max_steps):
        if is_absorbing(state):
            return int(state[0])
        state = update_state_once(adjacency, state, eta, rule, rng, params)
    return int(round(state.mean()))


def single_mutant_state(n: int, mutant_option: int, mutant_idx: int) -> np.ndarray:
    state = np.full(n, 1 - mutant_option, dtype=int)
    state[mutant_idx] = mutant_option
    return state


def simulate_fixation_probabilities(
    network: Network,
    eta: float,
    rule: str,
    params: ReproParams,
    runs: int | None = None,
    seed: int | None = None,
) -> Dict[str, float]:
    runs = runs or params.simulation_runs
    rng = np.random.default_rng(seed if seed is not None else params.seed)
    fixation_a = 0
    fixation_b = 0
    for run_idx in range(runs):
        mutant_idx_a = int(rng.integers(0, network.n))
        outcome_a = simulate_until_absorption(
            network.adjacency,
            single_mutant_state(network.n, mutant_option=1, mutant_idx=mutant_idx_a),
            eta=eta,
            rule=rule,
            rng=np.random.default_rng(rng.integers(0, 10_000_000) + run_idx),
            params=params,
        )
        fixation_a += int(outcome_a == 1)
        mutant_idx_b = int(rng.integers(0, network.n))
        outcome_b = simulate_until_absorption(
            network.adjacency,
            single_mutant_state(network.n, mutant_option=0, mutant_idx=mutant_idx_b),
            eta=eta,
            rule=rule,
            rng=np.random.default_rng(rng.integers(0, 10_000_000) + run_idx + runs),
            params=params,
        )
        fixation_b += int(outcome_b == 0)
    rho_a = fixation_a / float(runs)
    rho_b = fixation_b / float(runs)
    se_rho_a = math.sqrt(rho_a * (1.0 - rho_a) / float(runs)) if runs > 0 else 0.0
    se_rho_b = math.sqrt(rho_b * (1.0 - rho_b) / float(runs)) if runs > 0 else 0.0
    rho_sum = rho_a + rho_b
    if rho_sum > 0:
        f_a = rho_a / rho_sum
        se_fa_num = (rho_b * se_rho_a) ** 2 + (rho_a * se_rho_b) ** 2
        se_fa = math.sqrt(se_fa_num) / (rho_sum ** 2)
    else:
        f_a = 0.5
        se_fa = 0.0
    return {
        "rho_a": rho_a,
        "rho_b": rho_b,
        "se_rho_a": float(se_rho_a),
        "se_rho_b": float(se_rho_b),
        "f_a": f_a,
        "se_f_a": float(se_fa),
        "runs": float(runs),
        "eta": float(eta),
        "network": network.name,
        "rule": rule,
    }


def simulate_fixation_probabilities_batched(
    network: Network,
    eta: float,
    rule: str,
    params: ReproParams,
    runs: int | None = None,
    seed: int | None = None,
) -> Dict[str, float]:
    """Estimate fixation probabilities by accumulating multiple smaller batches."""

    total_runs = runs or params.simulation_runs
    batch_size = min(params.simulation_batch_size, total_runs)
    base_seed = params.seed if seed is None else seed
    completed = 0
    fixation_a = 0.0
    fixation_b = 0.0
    while completed < total_runs:
        current_runs = min(batch_size, total_runs - completed)
        batch = simulate_fixation_probabilities(
            network=network,
            eta=eta,
            rule=rule,
            params=params,
            runs=current_runs,
            seed=base_seed + completed * 37,
        )
        fixation_a += batch["rho_a"] * current_runs
        fixation_b += batch["rho_b"] * current_runs
        completed += current_runs
    rho_a = fixation_a / float(total_runs)
    rho_b = fixation_b / float(total_runs)
    se_rho_a = math.sqrt(rho_a * (1.0 - rho_a) / float(total_runs)) if total_runs > 0 else 0.0
    se_rho_b = math.sqrt(rho_b * (1.0 - rho_b) / float(total_runs)) if total_runs > 0 else 0.0
    rho_sum = rho_a + rho_b
    if rho_sum > 0:
        f_a = rho_a / rho_sum
        se_fa_num = (rho_b * se_rho_a) ** 2 + (rho_a * se_rho_b) ** 2
        se_fa = math.sqrt(se_fa_num) / (rho_sum ** 2)
    else:
        f_a = 0.5
        se_fa = 0.0
    return {
        "rho_a": rho_a,
        "rho_b": rho_b,
        "se_rho_a": float(se_rho_a),
        "se_rho_b": float(se_rho_b),
        "f_a": f_a,
        "se_f_a": float(se_fa),
        "runs": float(total_runs),
        "eta": float(eta),
        "network": network.name,
        "rule": rule,
    }


def simulate_fixation_batch_counts(
    network: Network,
    eta: float,
    rule: str,
    params: ReproParams,
    runs: int,
    seed: int,
) -> Dict[str, float]:
    """Run a single simulation batch and return raw fixation counts."""

    rng = np.random.default_rng(seed)
    fixation_a = 0
    fixation_b = 0
    for run_idx in range(runs):
        mutant_idx_a = int(rng.integers(0, network.n))
        outcome_a = simulate_until_absorption(
            network.adjacency,
            single_mutant_state(network.n, mutant_option=1, mutant_idx=mutant_idx_a),
            eta=eta,
            rule=rule,
            rng=np.random.default_rng(rng.integers(0, 10_000_000) + run_idx),
            params=params,
        )
        fixation_a += int(outcome_a == 1)
        mutant_idx_b = int(rng.integers(0, network.n))
        outcome_b = simulate_until_absorption(
            network.adjacency,
            single_mutant_state(network.n, mutant_option=0, mutant_idx=mutant_idx_b),
            eta=eta,
            rule=rule,
            rng=np.random.default_rng(rng.integers(0, 10_000_000) + run_idx + runs),
            params=params,
        )
        fixation_b += int(outcome_b == 0)
    return {
        "fixation_a_count": float(fixation_a),
        "fixation_b_count": float(fixation_b),
        "runs": float(runs),
        "eta": float(eta),
        "network": network.name,
        "rule": rule,
    }


def simulate_curve(
    network: Network,
    eta_grid: Iterable[float],
    rule: str,
    params: ReproParams,
    runs: int | None = None,
    seed: int | None = None,
) -> List[Dict[str, float]]:
    base_seed = params.seed if seed is None else seed
    rows = []
    for index, eta in enumerate(eta_grid):
        rows.append(
            simulate_fixation_probabilities_batched(
                network=network,
                eta=float(eta),
                rule=rule,
                params=params,
                runs=runs,
                seed=base_seed + index * 9973,
            )
        )
    return rows


def simulate_dynamic_curve(
    eta_grid: Iterable[float],
    g: float,
    params: ReproParams,
    networks: Dict[str, Network],
    runs: int | None = None,
    seed: int | None = None,
    rule: str = RULE_PRIMARY,
) -> List[Dict[str, float]]:
    runs = runs or params.dynamic_runs
    base_seed = params.seed if seed is None else seed
    rows: List[Dict[str, float]] = []
    square = networks["square_lattice"]
    scale_free = networks["dynamic_ba"]
    for eta_index, eta in enumerate(eta_grid):
        rng = np.random.default_rng(base_seed + eta_index * 1223)
        fixation_a = 0.0
        fixation_b = 0.0
        completed = 0
        batch_size = min(params.simulation_batch_size, runs)
        while completed < runs:
            current_runs = min(batch_size, runs - completed)
            batch_fixation_a = 0
            batch_fixation_b = 0
            for run_idx in range(current_runs):
                current_seed = int(rng.integers(0, 10_000_000))
                current_rng = np.random.default_rng(current_seed)
                start_with_a = single_mutant_state(params.n, 1, int(current_rng.integers(0, params.n)))
                start_with_b = single_mutant_state(params.n, 0, int(current_rng.integers(0, params.n)))
                batch_fixation_a += int(
                    _simulate_dynamic_absorption(
                        initial_state=start_with_a,
                        eta=float(eta),
                        g=g,
                        params=params,
                        rng=np.random.default_rng(current_seed + 1),
                        square=square,
                        scale_free=scale_free,
                        rule=rule,
                    )
                    == 1
                )
                batch_fixation_b += int(
                    _simulate_dynamic_absorption(
                        initial_state=start_with_b,
                        eta=float(eta),
                        g=g,
                        params=params,
                        rng=np.random.default_rng(current_seed + 2),
                        square=square,
                        scale_free=scale_free,
                        rule=rule,
                    )
                    == 0
                )
            fixation_a += batch_fixation_a
            fixation_b += batch_fixation_b
            completed += current_runs
        rho_a = fixation_a / float(runs)
        rho_b = fixation_b / float(runs)
        f_a = rho_a / (rho_a + rho_b) if (rho_a + rho_b) > 0 else 0.5
        rows.append(
            {
                "eta": float(eta),
                "rho_a": rho_a,
                "rho_b": rho_b,
                "f_a": f_a,
                "g": float(g),
                "rule": rule,
                "network": "dynamic_pair",
            }
        )
    return rows


def _simulate_dynamic_absorption(
    initial_state: np.ndarray,
    eta: float,
    g: float,
    params: ReproParams,
    rng: np.random.Generator,
    square: Network,
    scale_free: Network,
    rule: str,
) -> int:
    state = initial_state.copy()
    current = square if rng.random() < 0.5 else scale_free
    for step in range(params.max_steps_per_run):
        if is_absorbing(state):
            return int(state[0])
        state = update_state_once(current.adjacency, state, eta, rule, rng, params)
        if math.isfinite(g) and g > 0 and (step + 1) % int(g) == 0:
            current = square if rng.random() < 0.5 else scale_free
    return int(round(state.mean()))
