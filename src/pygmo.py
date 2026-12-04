"""Pure-Python compatibility shim for pygmo functions used in official ESA evaluation."""

from __future__ import annotations
import numpy as np
from vsi import pareto


def non_dominated_front_2d(points):
    """Return indices of non-dominated 2D points (minimization)."""
    indexed = [(tuple(pt), i) for i, pt in enumerate(points)]
    front = pareto.pareto_filter(indexed)
    return np.array([idx for _, idx in front], dtype=np.int32)


class hypervolume:
    """Compute 2D hypervolume for minimization w.r.t a reference point."""

    def __init__(self, points):
        self.points = [tuple(p) for p in points]

    def compute(self, ref_point):
        return pareto.hypervolume(self.points, tuple(ref_point))
