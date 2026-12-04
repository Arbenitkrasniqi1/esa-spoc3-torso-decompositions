import pytest
from pathlib import Path
from graph import load_graph, evaluate_order


def test_load_graph():
    easy_path = Path("data/spoc3/torso/easy.gr")
    if not easy_path.exists():
        easy_path = Path("data/easy.gr")
    g = load_graph(easy_path)
    assert len(g) == 1357
    # Verify symmetry
    for u in list(g.keys())[:50]:
        for v in g[u]:
            assert u in g[v]


def test_official_example_torso():
    """Worked example from official ESA SpOC 3 specification:

    Edges: 0-1, 0-2, 1-6, 2-8, 3-8, 3-9, 4-5, 4-6, 4-7
    x = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7,  6]  (last value is t = 6)
    Torso: [6, 8, 9, 7], size = 4, width = 2.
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
    t = 6
    torso_size, width = evaluate_order(g, order, t)
    assert torso_size == 4
    assert width == 2


def test_invalid_permutation():
    g = {0: {1}, 1: {0}}
    with pytest.raises(ValueError):
        evaluate_order(g, [0, 0], 1)
    with pytest.raises(ValueError):
        evaluate_order(g, [0, 1], 2)  # t must be < n
