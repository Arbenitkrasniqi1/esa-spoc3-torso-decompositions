"""Run every optimiser on every problem instance with the official ESA fitness; save metrics + submissions."""

from __future__ import annotations

import argparse
import random
from typing import Dict, List, Tuple

from vsi.esa import write_submission
from vsi.experiment import run_experiments
from vsi.pareto import hypervolume, pareto_filter, select_best

from algorithms import ALGORITHMS
from esa_problem import CHALLENGE, PROBLEM_IDS, load_udp


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=float, default=10.0, help="seconds per optimiser per problem")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--problems", nargs="*", default=PROBLEM_IDS, choices=PROBLEM_IDS)
    args = parser.parse_args(argv)

    instances = {}
    for p in args.problems:
        try:
            instances[p] = load_udp(p)
        except (ImportError, SystemExit) as exc:
            print(f"skipping {p}: {exc}")
    if not instances:
        raise SystemExit("No official problem could be loaded: run `python tasks.py data` and install "
                         "requirements-official.txt.")

    def wrap(name, algo):
        def run(udp, meter):
            return algo(udp, args.budget, meter, random.Random(args.seed))
        return run

    # Cumulative archive of best non-dominated solutions per problem across all algorithms
    cumulative_best: Dict[str, List[Tuple[Tuple[float, float], List[int]]]] = {p: [] for p in instances}

    def score(inst_name, udp, vectors):
        if not vectors:
            return {"fitness": None, "solutions": 0, "hv": 0.0}

        n_nodes = int(udp.n_nodes) if hasattr(udp, "n_nodes") else len(vectors[0]) - 1
        ref = (501.0, float(n_nodes))

        # Deduplicate and validate decision vector structure before official verification
        clean_vectors: List[List[int]] = []
        seen = set()
        for x in vectors:
            vec = [int(val) for val in x]
            key = tuple(vec)
            if key in seen or len(vec) != n_nodes + 1:
                continue
            perm, t = vec[:-1], vec[-1]
            if len(set(perm)) != n_nodes or min(perm) != 0 or max(perm) != n_nodes - 1 or not (0 <= t < n_nodes):
                continue
            seen.add(key)
            clean_vectors.append(vec)

        if not clean_vectors:
            return {"fitness": None, "solutions": 0, "hv": 0.0}

        fits = [[float(v) for v in udp.fitness(x)] for x in clean_vectors]
        valid_pairs = [((f[0], f[1]), vec) for f, vec in zip(fits, clean_vectors) if f[0] <= 500]
        if not valid_pairs:
            return {"fitness": None, "solutions": 0, "hv": 0.0}

        valid_front = pareto_filter(valid_pairs)
        algo_hv = round(hypervolume([pt for pt, _ in valid_front], ref), 1)

        # Update cumulative best Pareto front for this problem instance without overwriting stronger results
        if inst_name != "None" and inst_name in cumulative_best:
            cumulative_best[inst_name] = pareto_filter(cumulative_best[inst_name] + valid_front)
            best_submission_pairs = select_best(cumulative_best[inst_name], 20, ref)

            if best_submission_pairs:
                final_submission_vectors = [vec for _, vec in best_submission_pairs]
                write_submission(
                    CHALLENGE,
                    inst_name,
                    final_submission_vectors[0] if len(final_submission_vectors) == 1 else final_submission_vectors,
                    f"results/submission_{inst_name}.json",
                )

        if len(fits[0]) >= 2 and getattr(udp, "get_nobj", lambda: 1)() >= 2:  # multi-objective
            return {
                "fitness": min(pt[0] for pt, _ in valid_front),
                "solutions": len(valid_front),
                "hv": algo_hv,
                "_front": [[pt[0], pt[1]] for pt, _ in valid_front],
            }
        return {"fitness": min(fits)[0], "solutions": len(valid_front), "hv": algo_hv}

    run_experiments({name: wrap(name, algo) for name, algo in ALGORITHMS.items()}, instances, score)


if __name__ == "__main__":
    main()
