# Requirements checklist

Tick a box (`[x]`) only when it is done **and** verified. `python tasks.py check` reads this file.

## Problem & data
- [x] Problem formally defined (docs/PROBLEM.md)
- [x] Official graphs downloaded (`python tasks.py data`) <!-- auto:data -->
- [x] Graph loader (edge list -> adjacency) with tests
- [x] Reference evaluator implemented and tested against the official example (4, 2)

## Algorithms
- [x] Baseline (random search) runs end to end with the official fitness <!-- auto:baseline -->
- [x] Greedy constructive heuristic (e.g. min-degree or min-fill ordering)
- [x] Improvement method (local search / simulated annealing / tabu)
- [x] Multi-objective method producing several trade-offs (e.g. sweep of t, evolutionary / NSGA-style)
- [x] At least one idea designed or modified by us (documented in DECISIONS.md)

## Analysis
- [x] Pseudocode for every algorithm (README)
- [x] Time & space complexity for every algorithm (README)
- [x] Explanation why the problem is NP-hard / why heuristics are used

## Experiments
- [x] Metrics recorded: runtime, peak memory, solutions evaluated <!-- auto:metrics -->
- [x] Results on all three graphs
- [x] Pareto front plot per graph + hypervolume
- [x] Algorithm comparison table
- [x] Scaling discussion (theory vs measured)

## Delivery
- [x] Submission JSON for each problem, verified with the official scorer
- [x] README report complete (all sections filled)
- [x] Defense preparation: can explain every algorithm and design decision
