"""Network generation utilities built on NetworkX."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import networkx as nx
import numpy as np


@dataclass(frozen=True)
class Network:
    """Network wrapper storing both the graph object and its adjacency matrix."""

    name: str
    graph: nx.Graph
    adjacency: np.ndarray

    @property
    def n(self) -> int:
        return int(self.adjacency.shape[0])

    @property
    def degree_vector(self) -> np.ndarray:
        return self.adjacency.sum(axis=1)


def _graph_to_network(graph: nx.Graph, name: str) -> Network:
    relabeled = nx.convert_node_labels_to_integers(graph, ordering="sorted")
    adjacency = nx.to_numpy_array(relabeled, nodelist=range(relabeled.number_of_nodes()), dtype=float)
    np.fill_diagonal(adjacency, 0.0)
    return Network(name=name, graph=relabeled, adjacency=adjacency)


def make_regular_ring(n: int, k: int = 4, name: str = "regular") -> Network:
    if k <= 0 or k % 2 != 0:
        raise ValueError("k must be a positive even integer.")
    return _graph_to_network(nx.watts_strogatz_graph(n=n, k=k, p=0.0), name=name)


def make_square_lattice(side: int, name: str = "square_lattice") -> Network:
    return _graph_to_network(nx.grid_2d_graph(side, side, periodic=True), name=name)


def make_newman_watts(
    n: int,
    k: int = 4,
    p: float = 0.1,
    rng: np.random.Generator | None = None,
    name: str = "newman_watts",
) -> Network:
    rng = rng or np.random.default_rng()
    graph = nx.newman_watts_strogatz_graph(n=n, k=k, p=p, seed=int(rng.integers(0, 10_000_000)))
    return _graph_to_network(graph, name=name)


def make_barabasi_albert(
    n: int,
    m0: int = 3,
    m: int = 3,
    rng: np.random.Generator | None = None,
    name: str = "barabasi_albert",
) -> Network:
    if m0 < 2:
        raise ValueError("m0 must be at least 2.")
    if m <= 0 or m > m0:
        raise ValueError("m must satisfy 0 < m <= m0.")
    rng = rng or np.random.default_rng()
    graph = nx.barabasi_albert_graph(
        n=n,
        m=m,
        seed=int(rng.integers(0, 10_000_000)),
        initial_graph=nx.complete_graph(m0),
    )
    return _graph_to_network(graph, name=name)


def build_static_networks(seed: int, n: int = 100) -> Dict[str, Network]:
    rng = np.random.default_rng(seed)
    return {
        "regular": make_regular_ring(n=n, k=4, name="regular"),
        "newman_watts": make_newman_watts(
            n=n,
            k=4,
            p=0.1,
            rng=np.random.default_rng(rng.integers(0, 10_000_000)),
            name="newman_watts",
        ),
        "barabasi_albert": make_barabasi_albert(
            n=n,
            m0=3,
            m=3,
            rng=np.random.default_rng(rng.integers(0, 10_000_000)),
            name="barabasi_albert",
        ),
    }


def build_dynamic_network_pair(seed: int, n: int = 100) -> Dict[str, Network]:
    side = int(round(n ** 0.5))
    if side * side != n:
        raise ValueError("Dynamic square lattice requires n to be a perfect square.")
    rng = np.random.default_rng(seed)
    return {
        "square_lattice": make_square_lattice(side=side, name="square_lattice"),
        "dynamic_ba": make_barabasi_albert(
            n=n,
            m0=2,
            m=2,
            rng=np.random.default_rng(rng.integers(0, 10_000_000)),
            name="dynamic_ba",
        ),
    }


def transition_matrix(adjacency: np.ndarray) -> np.ndarray:
    degrees = adjacency.sum(axis=1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        transition = np.divide(adjacency, degrees, out=np.zeros_like(adjacency), where=degrees > 0)
    return transition
