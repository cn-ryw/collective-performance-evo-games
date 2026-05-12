import numpy as np
import pytest

from _bootstrap import ROOT  # noqa: F401
from paper_repro.config import ReproParams
from paper_repro.dynamics import (
    RULE_BENCHMARK,
    RULE_PRIMARY,
    individual_learning_probability,
    is_absorbing,
    simulate_fixation_probabilities,
    social_learning_probability,
    update_state_once,
)
from paper_repro.networks import make_regular_ring


@pytest.fixture()
def dynamics_setup():
    params = ReproParams(n=12, simulation_runs=6, simulation_batch_size=3, max_steps_per_run=4000, seed=11)
    network = make_regular_ring(n=12, k=4)
    state = np.array([1, 0] * 6, dtype=int)
    return params, network, state


def test_individual_learning_probability_in_range(dynamics_setup) -> None:
    params, _, _ = dynamics_setup
    value = individual_learning_probability(0, 1, params)
    assert 0.0 <= value <= 1.0


@pytest.mark.parametrize("rule", [RULE_PRIMARY, RULE_BENCHMARK])
def test_social_learning_probabilities_in_range(dynamics_setup, rule: str) -> None:
    params, network, state = dynamics_setup
    value = social_learning_probability(
        network.adjacency,
        state,
        i=0,
        j=1,
        params=params,
        rule=rule,
    )
    assert 0.0 <= value <= 1.0


def test_absorbing_detection() -> None:
    assert is_absorbing(np.ones(8, dtype=int))
    assert not is_absorbing(np.array([0, 1, 1, 1], dtype=int))


def test_single_update_preserves_binary_state(dynamics_setup) -> None:
    params, network, state = dynamics_setup
    rng = np.random.default_rng(3)
    next_state = update_state_once(
        adjacency=network.adjacency,
        state=state,
        eta=0.5,
        rule=RULE_PRIMARY,
        rng=rng,
        params=params,
    )
    assert set(next_state.tolist()) <= {0, 1}


def test_fixation_probabilities_have_valid_range(dynamics_setup) -> None:
    params, network, _ = dynamics_setup
    result = simulate_fixation_probabilities(
        network=network,
        eta=0.5,
        rule=RULE_PRIMARY,
        params=params,
        runs=6,
        seed=42,
    )
    assert 0.0 <= result["rho_a"] <= 1.0
    assert 0.0 <= result["rho_b"] <= 1.0
    assert 0.0 <= result["f_a"] <= 1.0
