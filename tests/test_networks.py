import numpy as np
import pytest

from _bootstrap import ROOT  # noqa: F401
from paper_repro.networks import (
    build_dynamic_network_pair,
    build_static_networks,
    make_barabasi_albert,
    make_regular_ring,
    make_square_lattice,
    transition_matrix,
)


def test_regular_ring_has_uniform_degree() -> None:
    network = make_regular_ring(n=12, k=4)
    assert np.allclose(network.degree_vector, 4.0)


def test_square_lattice_has_degree_four() -> None:
    network = make_square_lattice(side=4)
    assert network.n == 16
    assert np.allclose(network.degree_vector, 4.0)


def test_barabasi_albert_is_symmetric() -> None:
    network = make_barabasi_albert(n=20, m0=3, m=2, rng=np.random.default_rng(7))
    assert np.allclose(network.adjacency, network.adjacency.T)


def test_transition_rows_sum_to_one() -> None:
    network = make_regular_ring(n=12, k=4)
    transition = transition_matrix(network.adjacency)
    assert np.allclose(transition.sum(axis=1), 1.0)


def test_build_helpers_return_expected_keys() -> None:
    static_networks = build_static_networks(seed=1, n=20)
    dynamic_networks = build_dynamic_network_pair(seed=1, n=16)
    assert set(static_networks) == {"regular", "newman_watts", "barabasi_albert"}
    assert set(dynamic_networks) == {"square_lattice", "dynamic_ba"}
