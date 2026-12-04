"""Graph data structure and Torso Decomposition evaluator.

Loads graphs from edge lists and implements the elimination game
to evaluate torso size and width for any vertex ordering and threshold t.
Includes both point evaluation (evaluate_order) and single-pass
suffix-maximum evaluation across all thresholds (evaluate_all_thresholds).
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Set, Tuple


def load_graph(path: str | Path) -> Dict[int, Set[int]]:
    """Load an undirected graph from a text file (.gr) with edge list values.

    Args:
        path: Path to the .gr file.

    Returns:
        A dictionary mapping each node 0 .. n-1 to its set of adjacent neighbors.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Graph file does not exist: {path}")

    graph: Dict[int, Set[int]] = {}
    max_node = -1

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("c"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                try:
                    u, v = int(parts[0]), int(parts[1])
                except ValueError:
                    continue
                if u == v:
                    continue  # simple graph, ignore self-loops
                graph.setdefault(u, set()).add(v)
                graph.setdefault(v, set()).add(u)
                if u > max_node:
                    max_node = u
                if v > max_node:
                    max_node = v

    if not graph:
        raise ValueError(f"No edges found in graph file: {path}")

    # Ensure all vertices 0 .. max_node exist
    for node in range(max_node + 1):
        graph.setdefault(node, set())

    return graph


def evaluate_order(
    graph: Dict[int, Set[int]],
    order: List[int],
    t: int,
    max_tw: int = 500,
) -> Tuple[int, int]:
    """Evaluate a single decision vector (permutation order, threshold t).

    Semantics:
    1. Scan order left to right. When at vertex u, for every two active neighbors
       v, w of u that are not adjacent, add edge {v, w} (chordal fill-in).
    2. Then remove u.
    3. The torso consists of the remaining n - t vertices (order[t:]).
    4. Torso size = n - t.
    5. Torso width = maximum degree of any vertex when it is evaluated in the torso.

    Args:
        graph: Adjacency dictionary.
        order: Permutation of all vertices 0 .. n-1.
        t: Threshold (0 <= t < n).
        max_tw: Cutoff width threshold. If exceeded, returns width = max_tw + 1.

    Returns:
        (torso_size, width)
    """
    n = len(graph)
    if len(order) != n or len(set(order)) != n:
        raise ValueError(f"Order must be a valid permutation of {n} vertices.")
    if not (0 <= t < n):
        raise ValueError(f"Threshold t must be in range [0, {n-1}].")

    working = {u: set(neighbors) for u, neighbors in graph.items()}
    max_width = 0

    for step, u in enumerate(order):
        neighbors = list(working[u])
        degree = len(neighbors)

        if step >= t and degree > max_width:
            max_width = degree

        if degree > max_tw:
            return n - t, max_tw + 1

        for i in range(len(neighbors)):
            v = neighbors[i]
            for j in range(i + 1, len(neighbors)):
                w = neighbors[j]
                working[v].add(w)
                working[w].add(v)

        for v in neighbors:
            working[v].discard(u)
        working[u].clear()

    torso_size = n - t
    return torso_size, max_width


def evaluate_all_thresholds(
    graph: Dict[int, Set[int]],
    order: List[int],
    max_tw: int = 500,
) -> Tuple[bool, List[int]]:
    """Single-pass chordal elimination game evaluating width for ALL thresholds t in [0, n-1].

    Instead of simulating the elimination game repeatedly for every threshold t,
    this function runs the elimination game once, records the out-degree d_i at each
    step i, and computes the suffix maxima:
        width(t) = max_{i >= t} d_i  in O(n) time.

    Args:
        graph: Adjacency dictionary.
        order: Permutation of all vertices 0 .. n-1.
        max_tw: Cutoff width threshold (default 500).

    Returns:
        (is_valid, widths)
        - is_valid: True if full elimination width <= max_tw; False otherwise.
        - widths: List of length n where widths[t] is the torso width for threshold t.
          If invalid, all entries are max_tw + 1.
    """
    n = len(graph)
    if len(order) != n or len(set(order)) != n:
        raise ValueError(f"Order must be a valid permutation of {n} vertices.")

    working = {u: set(neighbors) for u, neighbors in graph.items()}
    degrees: List[int] = [0] * n

    for step, u in enumerate(order):
        neighbors = working[u]
        deg = len(neighbors)
        degrees[step] = deg

        if deg > max_tw:
            return False, [max_tw + 1] * n

        if deg > 1:
            for v in neighbors:
                working[v].update(neighbors)
                working[v].discard(v)
                working[v].discard(u)
        else:
            for v in neighbors:
                working[v].discard(u)
        working[u].clear()

    # Suffix maxima computation in O(n)
    return True, suffix_max_widths(degrees)


def suffix_max_widths(degrees: List[int]) -> List[int]:
    """Compute suffix maxima width(t) = max_{i >= t} degrees[i] in linear O(n) time."""
    n = len(degrees)
    widths: List[int] = [0] * n
    cur_max = 0
    for i in range(n - 1, -1, -1):
        if degrees[i] > cur_max:
            cur_max = degrees[i]
        widths[i] = cur_max
    return widths


def extract_pareto_points_from_widths(
    order: List[int],
    widths: List[int],
    max_tw: int = 500,
) -> List[Tuple[Tuple[float, float], List[int]]]:
    """Extract non-dominated (width, t) trade-offs directly from suffix-maximum widths.

    As t increases from 0 to n-1:
    - t increases (minimizing t is preferred, so higher t is worse for objective 2)
    - width(t) monotonically non-increases (minimizing width is preferred)
    A threshold t gives a non-dominated trade-off if and only if it strictly lowers
    the width compared to earlier thresholds.

    Returns:
        List of ((width, t), decision_vector) non-dominated candidates.
    """
    n = len(order)
    candidates: List[Tuple[Tuple[float, float], List[int]]] = []
    prev_width = None

    for t in range(n):
        w = widths[t]
        if w > max_tw:
            continue
        # We only record t when it strictly improves (lowers) width, plus t=0
        if prev_width is None or w < prev_width:
            candidates.append(((float(w), float(t)), order + [t]))
            prev_width = w

    return candidates
