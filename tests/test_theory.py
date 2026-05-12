import numpy as np
import pytest

from _bootstrap import ROOT  # noqa: F401
from paper_repro.config import ReproParams
from paper_repro.dynamics import RULE_BENCHMARK, RULE_PRIMARY
from paper_repro.networks import make_regular_ring
from paper_repro.theory import (
    _estimate_theory_moments_uncached,
    compute_theory_curve,
    estimate_theory_moments,
    pair_recurrence_residual,
    triple_recurrence_residual,
)


@pytest.mark.parametrize("rule", [RULE_PRIMARY, RULE_BENCHMARK])
def test_moments_are_finite(rule: str) -> None:
    params = ReproParams(n=10, seed=9)
    network = make_regular_ring(n=10, k=4)
    moments = estimate_theory_moments(network, params, rule=rule)
    assert np.isfinite(moments.y1)
    assert np.isfinite(moments.y2)
    assert moments.tau2.shape == (10, 10)
    assert moments.tau3.shape == (10, 10, 10)


def test_theory_curve_has_expected_fields() -> None:
    params = ReproParams(n=10, eta_grid=(0.0, 0.5, 1.0), seed=9)
    network = make_regular_ring(n=10, k=4)
    rows = compute_theory_curve(network, params.eta_grid, RULE_PRIMARY, params)
    assert len(rows) == 3
    for row in rows:
        assert "f_a" in row
        assert "f_additive" in row
        assert 0.0 <= row["f_a"] <= 1.0


def test_eta_one_social_theory_is_near_half() -> None:
    params = ReproParams(n=10, eta_grid=(1.0,), seed=9)
    network = make_regular_ring(n=10, k=4)
    row = compute_theory_curve(network, params.eta_grid, RULE_PRIMARY, params)[0]
    assert abs(row["f_as"] - 0.5) < 1e-3


def test_regular_n100_theory_leaves_half_plateau() -> None:
    params = ReproParams(n=100, eta_grid=(0.0, 0.5, 1.0), seed=9)
    network = make_regular_ring(n=100, k=4)
    rows = compute_theory_curve(network, params.eta_grid, RULE_PRIMARY, params)
    assert rows[0]["f_a"] > 0.6
    assert rows[1]["f_a"] > 0.5
    assert abs(rows[2]["f_a"] - 0.5) < 1e-9


def test_pair_and_triple_recurrence_residuals_are_small() -> None:
    params = ReproParams(n=8, seed=9)
    network = make_regular_ring(n=8, k=4)
    moments = _estimate_theory_moments_uncached(network, params, rule=RULE_PRIMARY, force_generic=True)
    assert pair_recurrence_residual(network, moments.tau2) < 1e-7
    assert triple_recurrence_residual(network, moments.tau3) < 1e-7


def test_regular_ring_compressed_and_generic_match_on_small_graph() -> None:
    params = ReproParams(n=10, seed=9)
    network = make_regular_ring(n=10, k=4)
    compressed = _estimate_theory_moments_uncached(network, params, rule=RULE_PRIMARY, force_generic=False)
    generic = _estimate_theory_moments_uncached(network, params, rule=RULE_PRIMARY, force_generic=True)
    assert np.allclose(compressed.tau2, generic.tau2, atol=1e-7)
    assert np.allclose(compressed.tau3, generic.tau3, atol=1e-7)
    assert abs(compressed.y1 - generic.y1) < 1e-7
    assert abs(compressed.y2 - generic.y2) < 1e-7
