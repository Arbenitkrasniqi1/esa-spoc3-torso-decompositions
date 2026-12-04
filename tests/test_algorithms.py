"""Correctness and contract tests for Torso Decomposition algorithms and single-pass evaluation."""

import random
from typing import List, Tuple
import pytest
from vsi.measure import Meter

from graph import evaluate_order, evaluate_all_thresholds, extract_pareto_points_from_widths, suffix_max_widths
from algorithms import ALGORITHMS, random_search, greedy_min_degree, randomized_greedy_search, clique_prefix_optimizer


def test_evaluate_all_thresholds_official_example():
    """Verify single-pass evaluation matches official ESA worked example.

    Edges: 0-1, 0-2, 1-6, 2-8, 3-8, 3-9, 4-5, 4-6, 4-7
    order = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7]
    t = 6 -> Torso size = 4, Torso width = 2.
    """
    g = {
        0: {1, 2},
        1: {0, 6},
        2: {0, 8},
        3: {8, 9},
        4: {5, 6, 7},
        5: {4},
        6: {1, 4},
        7: {4},
        8: {2, 3},
        9: {3},
    }
    order = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7]
    is_valid, widths = evaluate_all_thresholds(g, order, max_tw=500)
    assert is_valid is True
    assert len(widths) == 10

    # For every t in [0, 9], single-pass width must exactly equal evaluate_order
    for t in range(10):
        expected_size, expected_width = evaluate_order(g, order, t, max_tw=500)
        assert widths[t] == expected_width
        assert (len(g) - t) == expected_size

    # Official t=6 verification
    assert widths[6] == 2
    assert (len(g) - 6) == 4


def test_evaluate_all_thresholds_cycle_graph():
    """Verify single-pass suffix maxima on a synthetic cycle graph C_8."""
    n = 8
    g = {i: {(i - 1) % n, (i + 1) % n} for i in range(n)}
    order = list(range(n))

    is_valid, widths = evaluate_all_thresholds(g, order, max_tw=500)
    assert is_valid is True
    assert len(widths) == n

    for t in range(n):
        _, expected_w = evaluate_order(g, order, t, max_tw=500)
        assert widths[t] == expected_w


def test_evaluate_all_thresholds_cutoff_and_dense():
    """Verify max_tw cutoff and dense fill-in parity with evaluate_order."""
    # K_6 clique: every vertex has degree 5, elimination game keeps max degree 5
    n = 6
    g = {i: {j for j in range(n) if j != i} for i in range(n)}
    order = list(range(n))

    ok_low, widths_low = evaluate_all_thresholds(g, order, max_tw=4)
    assert ok_low is False
    assert widths_low == [5] * n

    ok_high, widths_high = evaluate_all_thresholds(g, order, max_tw=10)
    assert ok_high is True
    for t in range(n):
        _, expected_w = evaluate_order(g, order, t, max_tw=10)
        assert widths_high[t] == expected_w


def test_extract_pareto_points_from_widths():
    """Verify non-dominated extraction from suffix-maximum widths."""
    order = [0, 1, 2, 3, 4]
    widths = [4, 3, 3, 2, 1]  # at t=0 w=4; t=1 w=3; t=2 w=3 (dominated by t=1); t=3 w=2; t=4 w=1
    pts = extract_pareto_points_from_widths(order, widths, max_tw=500)
    # Expected non-dominated thresholds: t=0 (w=4), t=1 (w=3), t=3 (w=2), t=4 (w=1)
    extracted_t = [vec[-1] for _, vec in pts]
    assert extracted_t == [0, 1, 3, 4]


def test_suffix_max_widths():
    """Verify O(n) suffix_max_widths matches backward running maximum."""
    assert suffix_max_widths([2, 5, 1, 4, 2]) == [5, 5, 4, 4, 2]
    assert suffix_max_widths([1, 2, 3]) == [3, 3, 3]


class SyntheticUDP:
    """Mock UDP for contract testing algorithms without downloading large datasets."""

    def __init__(self, n: int = 12):
        self.n_nodes = n
        # Simple connected chain with a few cross-edges
        self.adj = {i: set() for i in range(n)}
        for i in range(n - 1):
            self.adj[i].add(i + 1)
            self.adj[i + 1].add(i)
        self.adj[0].add(2)
        self.adj[2].add(0)

    def get_bounds(self) -> Tuple[List[float], List[float]]:
        return [0.0] * (self.n_nodes + 1), [float(self.n_nodes - 1)] * (self.n_nodes + 1)

    def get_nobj(self) -> int:
        return 2

    def fitness(self, x: List[int]) -> List[int]:
        perm, t = x[:-1], x[-1]
        if len(perm) != self.n_nodes or len(set(perm)) != self.n_nodes:
            return [501, self.n_nodes]
        _, w = evaluate_order(self.adj, perm, t, max_tw=500)
        return [w, t]


@pytest.mark.parametrize("algo_name", list(ALGORITHMS.keys()))
def test_algorithms_produce_valid_decision_vectors(algo_name):
    """Verify each registered algorithm produces valid, well-formed decision vectors."""
    udp = SyntheticUDP(n=12)
    algo = ALGORITHMS[algo_name]

    with Meter() as meter:
        vectors = algo(udp, budget_seconds=0.5, meter=meter, rng=random.Random(42))

    assert isinstance(vectors, list)
    # Algorithms should produce at least 1 valid vector
    assert len(vectors) > 0
    assert len(vectors) <= 20

    seen = set()
    for x in vectors:
        assert len(x) == 13  # n + 1
        perm, t = x[:-1], x[-1]
        assert sorted(perm) == list(range(12))  # valid permutation
        assert 0 <= t < 12                      # valid threshold
        # No duplicates
        tuple_x = tuple(x)
        assert tuple_x not in seen
        seen.add(tuple_x)
