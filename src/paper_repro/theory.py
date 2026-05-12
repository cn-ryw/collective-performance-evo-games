"""Formula-first weak-selection theory reconstruction."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
from scipy import sparse
from scipy.sparse import linalg as sparse_linalg

from .config import ReproParams
from .dynamics import RULE_BENCHMARK, RULE_PRIMARY
from .io_utils import CACHE_DIR, stable_hash
from .networks import Network, transition_matrix


@dataclass(frozen=True)
class TheoryMoments:
    tau2: np.ndarray
    tau3: np.ndarray
    y1: float
    y2: float


def _neutral_transition(transition: np.ndarray) -> np.ndarray:
    n = transition.shape[0]
    return 0.5 * np.eye(n) + 0.5 * transition


def _is_regular_ring(network: Network) -> bool:
    """Check whether the graph is the k=4 periodic ring used in the paper."""

    degrees = network.degree_vector
    if not np.allclose(degrees, 4.0):
        return False
    n = network.n
    for i in range(n):
        expected = {(i - 2) % n, (i - 1) % n, (i + 1) % n, (i + 2) % n}
        actual = set(np.flatnonzero(network.adjacency[i] > 0))
        if actual != expected:
            return False
    return True


def _ring_distance(n: int, a: int, b: int) -> int:
    return min((a - b) % n, (b - a) % n)


def _solve_tau2_regular_ring(network: Network, params: ReproParams) -> np.ndarray:
    """Exploit translation symmetry for the regular ring."""

    n = network.n
    ring_support = [(0, 0.5), (1, 0.125), (2, 0.125), (n - 1, 0.125), (n - 2, 0.125)]
    max_distance = n // 2
    matrix = sparse.lil_matrix((max_distance + 1, max_distance + 1), dtype=float)
    rhs = np.zeros(max_distance + 1, dtype=float)
    matrix[0, 0] = 1.0
    rhs[0] = 0.0
    for distance in range(1, max_distance + 1):
        matrix[distance, distance] = 1.0
        rhs[distance] = 1.0
        for move_i, coeff_i in ring_support:
            next_i = move_i % n
            next_distance = _ring_distance(n, next_i, distance)
            matrix[distance, next_distance] -= 0.5 * coeff_i
        for move_j, coeff_j in ring_support:
            next_j = (distance + move_j) % n
            next_distance = _ring_distance(n, 0, next_j)
            matrix[distance, next_distance] -= 0.5 * coeff_j
    solution = sparse_linalg.spsolve(matrix.tocsr(), rhs)
    tau2 = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            tau2[i, j] = float(solution[_ring_distance(n, i, j)])
    return tau2


def _relative_triple_signature(n: int, i: int, j: int, k: int) -> Tuple[int, int]:
    """Canonical relative-position signature for a 3-walker ring state."""

    positions = sorted({i % n, j % n, k % n})
    if len(positions) == 1:
        return (0, 0)
    candidates = []
    for anchor in positions:
        shifted = sorted(((pos - anchor) % n) for pos in positions)
        if shifted[0] != 0:
            continue
        if len(shifted) == 2:
            shifted = [0, shifted[1], shifted[1]]
        candidates.append((shifted[1], shifted[2]))
    return min(candidates)


def _solve_tau3_regular_ring(network: Network, params: ReproParams) -> np.ndarray:
    """Exploit translation symmetry for the regular ring."""

    n = network.n
    ring_support = [(0, 0.5), (1, 0.125), (2, 0.125), (n - 1, 0.125), (n - 2, 0.125)]
    state_set = {
        _relative_triple_signature(n, 0, j, k)
        for j in range(n)
        for k in range(j, n)
    }
    ordered_states = sorted(state_set)
    index_of = {state: idx for idx, state in enumerate(ordered_states)}
    rows: List[int] = []
    cols: List[int] = []
    data: List[float] = []
    rhs = np.zeros(len(ordered_states), dtype=float)

    for state in ordered_states:
        state_index = index_of[state]
        if state == (0, 0):
            rows.append(state_index)
            cols.append(state_index)
            data.append(1.0)
            continue
        rows.append(state_index)
        cols.append(state_index)
        data.append(1.0)
        rhs[state_index] = 1.0
        positions = (0, state[0], state[1])
        for move_idx in range(3):
            for delta, coefficient in ring_support:
                moved = list(positions)
                moved[move_idx] = (moved[move_idx] + delta) % n
                next_state = _relative_triple_signature(n, moved[0], moved[1], moved[2])
                rows.append(state_index)
                cols.append(index_of[next_state])
                data.append(-(coefficient / 3.0))

    matrix = sparse.coo_matrix((data, (rows, cols)), shape=(len(ordered_states), len(ordered_states)), dtype=float)
    solution = _solve_sparse_system(matrix, rhs, params)
    tau3 = np.zeros((n, n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            for k in range(n):
                signature = _relative_triple_signature(n, i, j, k)
                tau3[i, j, k] = float(solution[index_of[signature]])
    return tau3


def _transition_support(neutral_transition: np.ndarray) -> List[List[Tuple[int, float]]]:
    """Return sparse transition support for each node."""

    support: List[List[Tuple[int, float]]] = []
    for i in range(neutral_transition.shape[0]):
        indices = np.flatnonzero(neutral_transition[i] > 0.0)
        support.append([(int(j), float(neutral_transition[i, j])) for j in indices])
    return support


def _solve_sparse_system(matrix: sparse.spmatrix, rhs: np.ndarray, params: ReproParams) -> np.ndarray:
    """Solve a sparse linear system with size-aware strategy."""

    if matrix.shape[0] <= 20_000:
        return sparse_linalg.spsolve(matrix.tocsr(), rhs)
    csr = matrix.tocsr()
    preconditioner = None
    try:
        ilu = sparse_linalg.spilu(csr.tocsc(), drop_tol=1e-4, fill_factor=10)
        preconditioner = sparse_linalg.LinearOperator(csr.shape, ilu.solve)
    except Exception:
        preconditioner = None

    for solver in ("lgmres", "gmres", "bicgstab"):
        if solver == "lgmres":
            solution, info = sparse_linalg.lgmres(
                csr,
                rhs,
                M=preconditioner,
                atol=params.theory_solver_tol,
                rtol=params.theory_solver_tol,
                maxiter=params.theory_solver_maxiter,
            )
        elif solver == "gmres":
            solution, info = sparse_linalg.gmres(
                csr,
                rhs,
                M=preconditioner,
                atol=params.theory_solver_tol,
                rtol=params.theory_solver_tol,
                restart=100,
                maxiter=params.theory_solver_maxiter,
            )
        else:
            solution, info = sparse_linalg.bicgstab(
                csr,
                rhs,
                M=preconditioner,
                atol=params.theory_solver_tol,
                rtol=params.theory_solver_tol,
                maxiter=params.theory_solver_maxiter * 5,
            )
        if info == 0:
            return solution
    raise RuntimeError("Iterative theory solver did not converge with the configured solvers.")


def _solve_tau2(neutral_support: Sequence[Sequence[Tuple[int, float]]], n: int, params: ReproParams) -> np.ndarray:
    states = [(i, j) for i in range(n) for j in range(i, n)]
    index_of = {state: idx for idx, state in enumerate(states)}
    rows: List[int] = []
    cols: List[int] = []
    data: List[float] = []
    rhs = np.zeros(len(states), dtype=float)

    for state_index, (i, j) in enumerate(states):
        if i == j:
            rows.append(state_index)
            cols.append(state_index)
            data.append(1.0)
            rhs[state_index] = 0.0
            continue
        rows.append(state_index)
        cols.append(state_index)
        data.append(1.0)
        rhs[state_index] = 1.0
        for x, coefficient_i in neutral_support[i]:
            next_state = tuple(sorted((x, j)))
            rows.append(state_index)
            cols.append(index_of[next_state])
            data.append(-(0.5 * coefficient_i))
        for x, coefficient_j in neutral_support[j]:
            next_state = tuple(sorted((i, x)))
            rows.append(state_index)
            cols.append(index_of[next_state])
            data.append(-(0.5 * coefficient_j))

    matrix = sparse.coo_matrix((data, (rows, cols)), shape=(len(states), len(states)), dtype=float)
    solution = _solve_sparse_system(matrix, rhs, params)
    tau = np.zeros((n, n), dtype=float)
    for (i, j), state_index in index_of.items():
        tau[i, j] = float(solution[state_index])
        tau[j, i] = tau[i, j]
    return tau


def _solve_tau3(neutral_support: Sequence[Sequence[Tuple[int, float]]], n: int, params: ReproParams) -> np.ndarray:
    states = [(i, j, k) for i in range(n) for j in range(i, n) for k in range(j, n)]
    index_of = {state: idx for idx, state in enumerate(states)}
    rows: List[int] = []
    cols: List[int] = []
    data: List[float] = []
    rhs = np.zeros(len(states), dtype=float)

    for state_index, (i, j, k) in enumerate(states):
        if i == j == k:
            rows.append(state_index)
            cols.append(state_index)
            data.append(1.0)
            rhs[state_index] = 0.0
            continue
        rows.append(state_index)
        cols.append(state_index)
        data.append(1.0)
        rhs[state_index] = 1.0
        for x, coefficient_i in neutral_support[i]:
            next_state = tuple(sorted((x, j, k)))
            rows.append(state_index)
            cols.append(index_of[next_state])
            data.append(-(coefficient_i / 3.0))
        for x, coefficient_j in neutral_support[j]:
            next_state = tuple(sorted((i, x, k)))
            rows.append(state_index)
            cols.append(index_of[next_state])
            data.append(-(coefficient_j / 3.0))
        for x, coefficient_k in neutral_support[k]:
            next_state = tuple(sorted((i, j, x)))
            rows.append(state_index)
            cols.append(index_of[next_state])
            data.append(-(coefficient_k / 3.0))

    matrix = sparse.coo_matrix((data, (rows, cols)), shape=(len(states), len(states)), dtype=float)
    solution = _solve_sparse_system(matrix, rhs, params)
    tau = np.zeros((n, n, n), dtype=float)
    for (i, j, k), state_index in index_of.items():
        value = float(solution[state_index])
        for permuted in {
            (i, j, k),
            (i, k, j),
            (j, i, k),
            (j, k, i),
            (k, i, j),
            (k, j, i),
        }:
            tau[permuted] = value
    return tau


def _cache_path(network: Network, params: ReproParams) -> Tuple[str, str]:
    signature = stable_hash(
        {
            "theory_version": 2,
            "name": network.name,
            "n": network.n,
            "adjacency": network.adjacency.round(12).tolist(),
            "beta": params.beta,
            "delta_a": params.delta_a,
            "delta_b": params.delta_b,
        }
    )
    return signature, str(CACHE_DIR / f"theory_{signature}.npz")


def _compute_y1_y2(
    network: Network,
    params: ReproParams,
    tau2: np.ndarray,
    tau3: np.ndarray,
    rule: str,
) -> tuple[float, float]:
    """Shared y₁/y₂ moment computation used by both cached and uncached paths."""
    transition = transition_matrix(network.adjacency)
    degree_vector = network.degree_vector
    total_weight = degree_vector.sum()
    pi = degree_vector / total_weight
    n = network.n
    support = [np.flatnonzero(transition[i] > 0.0) for i in range(n)]

    y1 = 0.0
    y2 = 0.0
    for i in range(n):
        for j in support[i]:
            y1 += pi[i] * transition[i, j] * tau2[i, j]
            for k in support[i]:
                if rule == RULE_PRIMARY:
                    kernel = 4.0 * tau3[i, j, k] - 2.0 * tau3[i, i, k] - 2.0 * tau3[j, j, k] - 3.0 * tau2[i, j]
                    y2 += pi[i] * transition[i, j] * transition[i, k] * kernel
                elif rule == RULE_BENCHMARK:
                    kernel = 4.0 * tau3[i, j, k] - 4.0 * tau3[j, j, k] + 3.0 * tau2[j, k] - 6.0 * tau2[i, k]
                    y2 += (pi[i] ** 2) * transition[i, j] * transition[i, k] * kernel
                else:
                    raise ValueError(f"Unknown theory rule: {rule}")

    y1 /= 4.0 * n
    y2 /= 12.0 * n if rule == RULE_PRIMARY else 24.0 * n
    return float(y1), float(y2)


def _estimate_theory_moments_uncached(
    network: Network,
    params: ReproParams,
    rule: str = RULE_PRIMARY,
    force_generic: bool = False,
) -> TheoryMoments:
    if _is_regular_ring(network) and not force_generic:
        tau2 = _solve_tau2_regular_ring(network, params)
        tau3 = _solve_tau3_regular_ring(network, params)
    else:
        transition = transition_matrix(network.adjacency)
        neutral_transition = _neutral_transition(transition)
        neutral_support = _transition_support(neutral_transition)
        tau2 = _solve_tau2(neutral_support, network.n, params)
        tau3 = _solve_tau3(neutral_support, network.n, params)
    y1, y2 = _compute_y1_y2(network, params, tau2, tau3, rule)
    return TheoryMoments(tau2=tau2, tau3=tau3, y1=y1, y2=y2)


def estimate_theory_moments(network: Network, params: ReproParams, rule: str = RULE_PRIMARY) -> TheoryMoments:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _, cache_path = _cache_path(network, params)
    cache_file = Path(cache_path)
    if cache_file.exists():
        loaded = np.load(cache_file)
        tau2 = loaded["tau2"]
        tau3 = loaded["tau3"]
    else:
        uncached = _estimate_theory_moments_uncached(network, params, rule=rule, force_generic=False)
        tau2 = uncached.tau2
        tau3 = uncached.tau3
        np.savez_compressed(cache_file, tau2=tau2, tau3=tau3)
    y1, y2 = _compute_y1_y2(network, params, tau2, tau3, rule)
    return TheoryMoments(tau2=tau2, tau3=tau3, y1=y1, y2=y2)


def pair_recurrence_residual(network: Network, tau2: np.ndarray) -> float:
    """Maximum absolute residual of the pair coalescence recurrence."""

    transition = transition_matrix(network.adjacency)
    neutral = _neutral_transition(transition)
    max_residual = 0.0
    for i in range(network.n):
        for j in range(network.n):
            if i == j:
                max_residual = max(max_residual, abs(tau2[i, j]))
                continue
            rhs = 1.0
            rhs += 0.5 * sum(neutral[i, x] * tau2[x, j] for x in range(network.n))
            rhs += 0.5 * sum(neutral[j, x] * tau2[i, x] for x in range(network.n))
            max_residual = max(max_residual, abs(tau2[i, j] - rhs))
    return float(max_residual)


def triple_recurrence_residual(network: Network, tau3: np.ndarray) -> float:
    """Maximum absolute residual of the triple coalescence recurrence."""

    transition = transition_matrix(network.adjacency)
    neutral = _neutral_transition(transition)
    max_residual = 0.0
    for i in range(network.n):
        for j in range(network.n):
            for k in range(network.n):
                if i == j == k:
                    max_residual = max(max_residual, abs(tau3[i, j, k]))
                    continue
                rhs = 1.0
                rhs += (1.0 / 3.0) * sum(neutral[i, x] * tau3[x, j, k] for x in range(network.n))
                rhs += (1.0 / 3.0) * sum(neutral[j, x] * tau3[i, x, k] for x in range(network.n))
                rhs += (1.0 / 3.0) * sum(neutral[k, x] * tau3[i, j, x] for x in range(network.n))
                max_residual = max(max_residual, abs(tau3[i, j, k] - rhs))
    return float(max_residual)


def compute_theory_curve(
    network: Network,
    eta_grid: Iterable[float],
    rule: str,
    params: ReproParams,
) -> List[Dict[str, float]]:
    moments = estimate_theory_moments(network=network, params=params, rule=rule)
    rows: List[Dict[str, float]] = []
    for eta in eta_grid:
        scaled_term = params.beta * params.n * (((1.0 - eta) * params.merit_gap * moments.y1) + (eta * moments.y2))
        denominator_term = 2.0 * params.beta * params.n * eta * moments.y2
        numerator = 1.0 + scaled_term
        denominator = 2.0 + denominator_term
        f_a = numerator / denominator
        f_ai = (1.0 + (params.beta * params.n * params.merit_gap * moments.y1)) / 2.0
        f_as = (1.0 + (params.beta * params.n * moments.y2)) / (2.0 + (2.0 * params.beta * params.n * moments.y2))
        additive = (eta * f_as) + ((1.0 - eta) * f_ai)
        rows.append(
            {
                "eta": float(eta),
                "f_a": float(f_a),
                "f_ai": float(f_ai),
                "f_as": float(f_as),
                "f_additive": float(additive),
                "y1": float(moments.y1),
                "y2": float(moments.y2),
                "network": network.name,
                "rule": rule,
            }
        )
    return rows
