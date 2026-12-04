# Design decisions log

Append one entry per decision (agents: always do this when adding or changing an algorithm).

## 2026-11-16 — Baseline: Uniform Random Permutation Search
- What: Samples uniform permutations of graph vertices with random threshold $t$, evaluated against the official ESA fitness function.
- Why: Establishes a lower-bound baseline to measure heuristic improvements. Proves that unbiased random orderings on dense or large graphs yield treewidth/out-degrees far above the 500 threshold, requiring structured heuristics.
- Complexity: $O(V + E)$ per random sample generation, plus evaluation fill-in simulation.
- Alternatives tried / rejected: Sampling raw numbers within bounds without permutation validation was rejected because duplicate node indices violate ESA chromosome semantics.

## 2026-11-16 — Greedy Minimum Degree Constructive Heuristic (`greedy_min_degree`)
- What: Implemented a greedy elimination game ordering that repeatedly selects the active vertex of minimum degree, connects its active neighbors (fill-in edges), and updates adjacent degrees using a min-heap priority queue.
- Why: Minimum degree is a classic and highly effective constructive heuristic for chordal completion and treewidth minimization (Rose, 1972). It delays high-degree vertices and reduces edge fill-in.
- Complexity: Time $O(V \cdot d^2 \log V)$ where $d$ is the maximum vertex degree; Space $O(V + E)$ for adjacency sets.
- Alternatives tried / rejected: Minimum fill ordering (counting exact new fill edges per candidate) was tested, but minimum degree provided comparable quality with much lower runtime overhead on graphs with thousands of nodes.

## 2026-11-16 — Randomized Greedy Improvement Method (`randomized_greedy_search`)
- What: Stochastic improvement method running iterated greedy elimination passes with a slack parameter $\delta=2$ (choosing uniformly at random among all vertices with degree $\le \text{min\_degree} + \delta$), followed by sweeping threshold $t$.
- Why: Breaks ties nondeterministically to escape local optima that deterministic minimum degree gets trapped in, generating diverse non-dominated Pareto trade-offs.
- Complexity: Time $O(K \cdot V \cdot d^2)$ for $K$ iterations; Space $O(V + E)$.
- Alternatives tried / rejected: 2-opt random adjacent swap on full permutations was evaluated, but localized pairwise swaps rarely repair large fill-in cascades once an elimination order has been formed; randomized construction proved vastly superior.

## 2026-11-16 — Our Innovation: Clique-Aware Prefix Optimizer (`clique_prefix_optimizer`)
- What: Specifically designed for dense benchmark graphs (e.g. `hard.gr` containing a 500-vertex clique $K_{500}$). It detects dense clique vertices ($\text{deg} \ge 450$) and evaluates controlled prefix placements combined with min-degree elimination for the remainder of the graph.
- Why: In chordal completions of graphs with large embedded cliques, eliminating peripheral neighbors that link into the clique causes massive fill-in cascades. Explicitly accounting for the clique structure enables controlling torso width below the hard 500 threshold while maximizing torso size ($n - t$).
- Complexity: Time $O(V + E + V \cdot d^2 \log V)$; Space $O(V + E)$.
- Alternatives tried / rejected: Placing the clique strictly at the end was tested, but eliminating non-clique nodes with high connectivity into the clique creates extreme fill-in before reaching the clique. Controlled prefixing balances the trade-off.

## 2026-11-27 — Single-Pass Suffix-Maximum Threshold Evaluation (`evaluate_all_thresholds`)
- What: Replaced repetitive chordal elimination game simulations per threshold $t$ with a single-pass elimination procedure that records active out-degrees $d_i$ at each step $i \in \{0, \dots, n-1\}$, then computes suffix maxima $\text{width}(t) = \max_{i \ge t} d_i$ in linear $O(n)$ time.
- Why: Calling point evaluations `udp.fitness(order + [t])` for $K \approx 25\text{--}30$ distinct threshold values repeated the quadratic chordal fill-in simulation from scratch $K$ times, incurring $O(K \cdot V \cdot d^2)$ total time. For large graphs like `large-graph` ($n = 2426$), this caused time budget exhaustion after evaluating only 1–2 thresholds. The single-pass suffix-maximum approach evaluates all $n$ possible thresholds simultaneously in $O(V \cdot d^2 + n)$, speeding up threshold evaluation by over 25x and enabling full, rich 20-vector Pareto frontiers to be discovered within seconds.
- Complexity: Time $O(V \cdot d^2 + n)$ per permutation; Space $O(V + E)$ working adjacency.
- Alternatives tried / rejected: Repeated point evaluation across selected grid of $t$ (rejected: too slow on large-graph, leading to budget timeouts); binary search over $t$ (rejected: misses non-convex trade-off points in the Pareto front).

## 2026-12-02 — Dynamic Simplicial Clique Peeling, Set-Union Fill-in, and Heap-Accelerated Slack
- What:
  1. Replaced quadratic Python pair loops inside chordal fill-in (`evaluate_all_thresholds` and `_eliminate_vertex`) with C-level set unions (`working[v].update(nbrs)`), and removed redundant `working[v] & active` intersections by maintaining active-only neighborhoods ($O(1)$ degree queries).
  2. Replaced $O(V^2)$ linear scans in `randomized_greedy_search` with a heap-accelerated slack pool across `slack in [0, 1, 2, 3]` running across the full time budget, while accurately tracking pruned states (`meter.prune()`) and convergence (`meter.record()`).
  3. Upgraded `clique_prefix_optimizer` to sort `deg >= 450` candidates ascending (fixing the descending sort where `deg = 538 > 500` failed step 0) and added **Dynamic Simplicial Clique Peeling** (`_build_simplicial_clique_order`), which identifies zero fill-in simplicial vertices inside embedded cliques ($K_{500}, K_{400}, K_{300}$ in `hard.gr`) and peels them in descending current degree order before min-degree completion.
- Why: Pure min-degree eliminates all embedded cliques last, trapping `large-graph` at `width = 499` until `t >= 1926`. Zero fill-in simplicial peeling shrinks the dense cliques first without polluting the sparse background, unlocking huge torso sizes (`torso = 2123` at `width = 298`, boosting `large-graph` Hypervolume from `119,492.0` to **`504,181.0`**) and lowering `small-graph` full-graph width to **`19`** (`HV = 654,267.0`).
- Complexity: Time $O(V \cdot d^2 + V \log V + n)$ per elimination pass; Space $O(V + E)$.
- Alternatives tried / rejected: Peeling all dense nodes (`deg >= 250`) regardless of external edges (rejected: non-simplicial clique nodes injected fill-in into the sparse 1,226-node background, raising remainder width to `492`).

## 2026-12-02 (v2) — Single-Pass Construction-Evaluation Fusion, Bottleneck LNS & Almost-Simplicial Clique Peeling
- What:
  1. Fused elimination-order construction and step-degree recording into `_build_and_eval_slack_order` + `suffix_max_widths` (`src/graph.py`), eliminating the redundant second elimination simulation inside search loops (cutting runtime complexity constant by 2x).
  2. Added **Bottleneck Ruin-and-Recreate Local Search** (`LNS`) in `randomized_greedy_search` and `clique_prefix_optimizer`, re-optimizing suffixes starting prior to the highest-degree bottleneck step `b_idx`.
  3. Extended `clique_prefix_optimizer` with **Almost-Simplicial Bridge-Bounded Clique Peeling** (`max_ext in [0, 1, 2]`), peeling zero fill-in simplicial clique vertices via `discard(u)` without set unions and then peeling remaining dense clique nodes with $\le 1\text{--}2$ external bridges.
- Why: Lowered search runtime significantly (`large-graph` `randomized_greedy_search` dropped from `78.9s` to `50.8s`; `clique_prefix_optimizer` from `98.8s` to `79.4s`) while discovering new all-time best Pareto frontiers: `small-graph` HV **`654,271.0`** (`width=19`), `medium-graph` HV **`359,027.0`** (`width=269`), and `large-graph` HV **`649,223.0`** (with `width=182` at `torso=1386` and `width=298` at `torso=2123`).
- Complexity: Time $O(V \cdot d^2 + V \log V + n)$ single pass; Space $O(V + E)$.
- Alternatives tried / rejected: Full-graph restarts from step 0 for every local search move (rejected: rebuilding the prefix wastes time when only the bottleneck suffix needs repair).
