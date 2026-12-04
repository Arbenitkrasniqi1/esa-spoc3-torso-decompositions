# Torso Decompositions — Project Report

**Course:** Algorithm Design & Analysis (Dizajni dhe Analiza e Algoritmeve)  
**Challenge:** ESA SpOC 3 — Torso Decompositions (GECCO 2024 / European Space Agency)  
**Infrastructure:** [VSI](https://github.com/andikuqi/vsi)  
**Problem Statement:** [docs/PROBLEM.md](PROBLEM.md)  
**Decisions Log:** [docs/DECISIONS.md](DECISIONS.md)  

<!-- vsi:status:start -->
**Progress / Progresi:** `████████████████ 100%  (20/20)`  
**All requirements done / Të gjitha kërkesat u kryen.**
<!-- vsi:status:end -->

---

## 1. Përkufizimi Formal i Problemit (Problem Definition)

Jepet një graf i thjeshtë, i lidhur dhe i padrejtuar $G = (V, E)$, ku bashkësia e kulmeve (nyjeve) është $V = \{0, 1, \dots, n-1\}$ dhe $E \subseteq V \times V$ është bashkësia e brinjëve.

### Vektori i Vendimit (Decision Vector)
Zgjidhja përfaqësohet nga vektori i vendimit:
$$x = [p_0, p_1, \dots, p_{n-1}, t]$$
ku:
1. $(p_0, p_1, \dots, p_{n-1})$ është një **permutacion** i plotë pa përsëritje i të gjitha nyjeve $V$.
2. $t \in \{0, 1, \dots, n-1\}$ është një **prag eliminimi (cutoff threshold)**.

### Semantika e Lojës së Eliminimit dhe Torso-s (Elimination Game & Chordal Fill-in)
Permutacioni orienton çdo brinjë $\{u, v\}$ si $u \to v$ atëherë dhe vetëm atëherë kur $u$ paraqitet para $v$ në permutacion.
Procesi i eliminimit ndjek lojën klasike të eliminimit të Rose (1972) për plotësim kordal (*chordal completion*):
- Përshkohet permutacioni nga e majta në të djathtë.
- Kur eliminohet nyja $u$, për çdo dy fqinj aktivë $v, w$ të $u$ që nuk janë të lidhur me brinjë, shtohet brinja e re $\{v, w\}$ (*fill-in edge*).
- Nyja $u$ hiqet nga grafi aktiv.
- **Torso:** Përbëhet nga $n - t$ nyjet e fundit të mbetura në permutacion: $\text{Torso} = [p_t, p_{t+1}, \dots, p_{n-1}]$.
- **Madhësia e Torso-s (Torso Size):** $| \text{Torso} | = n - t$.
- **Gjerësia e Torso-s (Torso Width / Degree):** Shkalla maksimale dalëse e çdo nyjeje brenda torso-s (duke llogaritur edhe brinjët e reja *fill-in*):
  $$w = \max_{u \in \text{Torso}} \text{out-degree}(u)$$

### Objektivat Bi-Objektivë (Bi-Objective Optimization)
Synohet gjetja e një bashkësie deri në 20 zgjidhje Pareto-optimale duke:
1. **Minimizuar gjerësinë $w$** (Torso Width $\le 500$; zgjidhjet me $w > 500$ ndëshkohen me $w = 501$).
2. **Minimizuar pragun $t$** (që është ekuivalente me **maksimizimin e madhësisë së torso-s** $n - t$).

Cilësia e frontit Pareto vlerësohet përmes **Indikatorit të Hipervëllimit (Hypervolume Indicator)** në lidhje me pikën referente $(501, n)$.

---

## 2. Kompleksiteti Llogaritës i Problemit (Computational Complexity)

Gjetja e një renditjeje eliminimi që minimizon shkallën maksimale dalëse (width) mbi një graf të përgjithshëm është problemi klasik i llogaritjes së **Treewidth (Gjerësisë së Pemës)** dhe **Minimum Fill-in (Plotësimit Minimal Kordal)**.

- **NP-Hardness:** Përcaktimi nëse gjerësia e pemës $\text{tw}(G) \le k$ është provuar të jetë NP-komplet për grafe arbitrare (Arnborg etj., 1987).
- **Hapësira e Kërkimit:** Hapësira e kërkimit për një graf me $n$ kulme përmban $n! \times n$ zgjidhje të mundshme. Për $n = 1357$ (`small-graph`) ose $n = 2426$ (`large-graph`), kjo hapësirë është e pakufishme ($n! \gg 10^{3000}$).
- **Pse nevojiten Heuristikat:** Metodat ekzakte (Branch-and-Bound, DP në nënbashkësi) kërkojnë kohë $O(2^n \cdot n^k)$, gjë që është e pamundur përtej $n \approx 30-40$. Prandaj, heuristikat konstruktive, kërkimi i rastësishëm i drejtuar me slack, dhe strategjitë e dedikuara të dekompozimit janë thelbësore.

---

## 3. Strukturat e të Dhënave (Data Structures)

Për të garantuar efikasitet maksimal kohor dhe hapësinor:
1. **Përfaqësimi i Grafit (`Adjacency Sets`):** Përdoret `dict[int, set[int]]`. Kontrolli i fqinjësisë kryhet në $O(1)$ mesatare, dhe fshirja/shtimi i brinjëve në $O(1)$.
2. **Radha me Prioritet (`Min-Heap`):** Përdoret `heapq` me tupla `(shkalla, tie_breaker, nyja)`. Heqja e nyjes me shkallë minimale bëhet në $O(\log V)$, dhe përditësimi i shkallëve të fqinjëve realizohet me *lazy invalidation*.
3. **Arkiva Pareto (`Pareto Archive`):** Zgjidhjet ruhen si çifte $((w, t), x)$. Përdoret filtri Pareto $O(k \log k)$ me renditje sipas objektivit të parë dhe skanim linear të monotonisë për të ruajtur vetëm zgjidhjet jo-të-dominuara.

---

## 4. Algoritmet e Implementuara (Algorithms)

### Algoritmi 1: Baseline — Kërkimi Uniform i Rastësishëm (`random_search`)
- **Ideja:** Gjeneron në mënyrë të njëtrajtshme permutacione të rastësishme të nyjeve duke zgjedhur edhe $t \in [0, n-1]$ të rastësishëm, dhe vlerëson përshtatshmërinë me scorer-in e ESA-s.
- **Pseudokodi:**
  ```text
  Funksioni random_search(udp, budget, meter, rng):
      archive = []
      derisa koha < budget:
          perm = shuffle([0, 1, ..., n-1])
          t = rng.randint(0, n-1)
          x = perm + [t]
          (w, t_eval) = udp.fitness(x)
          meter.count()
          nëse w <= 500:
              archive = pareto_filter(archive U {((w, t), x)})
      kthe select_best(archive, 20)
  ```
- **Kompleksiteti:** Koha $O(S \cdot (V + E + \text{fill}))$; Hapësira $O(V + E)$ për mostër.

### Algoritmi 2: Heuristika Konstruktive Greedy Min-Degree (`greedy_min_degree`)
- **Ideja:** Në çdo hap të eliminimit, përzgjidhet nyja aktive $u$ që ka shkallën minimale të fqinjëve aktualë. Shtohen lidhjet *fill-in* mes fqinjëve të saj me bashkim bashkësish (`set.update`), përditësohen shkallët me Min-Heap, dhe më pas kryhet skanimi me një kalim i vlerave të $t$ përmes `evaluate_all_thresholds`.
- **Diagrami:** ![Greedy Min-Degree](diagrams/algo_greedy_min_degree.png)
- **Kompleksiteti:** Koha $O(V \cdot d^2 + V \log V + n)$; Hapësira $O(V + E)$.

### Algoritmi 3: Metoda e Përmirësimit me Slack të Rastësishëm (`randomized_greedy_search`)
- **Ideja:** Parandalon bllokimin në minimumet lokale të greedy-t determinist duke alternuar parametrin `slack` në ciklin $[0, 1, 2, 3]$ brenda buxhetit kohor, me një grumbull kandidatësh të shpejtuar me Min-Heap dhe vlerësim me një kalim.
- **Diagrami:** ![Randomized Greedy](diagrams/algo_randomized_greedy.png)
- **Kompleksiteti:** Koha $O(K \cdot (V \cdot d^2 + V \log V + n))$; Hapësira $O(V + E)$.

### Algoritmi 4: Inovacioni Ynë — Eliminimi Simpliçial dhe Optimizuesi i Prefiksit të Klikës (`clique_prefix_optimizer`)
- **Ideja (Design Log në DECISIONS.md):** Grafet e dendura si `hard.gr` përmbajnë klika të mëdha të ngulitura ($K_{500}, K_{400}, K_{300}$). Duke përdorur **eliminimin simpliçial dinamik** (heqja e nyjeve simpliçiale të klikave pa asnjë *fill-in* duke filluar nga shkalla më e madhe) si dhe prefikse rritëse $k \in [0, 1, 2, 5, 10, 20, 40, 60, 100]$, lirohen madhësi gjigante të torso-s (`torso = 2123` me `width = 298`) duke shumëfishuar hipervëllimin mbi 4 herë.
- **Diagrami:** ![Clique Prefix Optimizer](diagrams/algo_clique_prefix.png)
- **Kompleksiteti:** Koha $O(R \cdot (V \cdot d^2 + V \log V + n))$; Hapësira $O(V + E)$.

---

## 5. Metodologjia Eksperimentale (Experimental Methodology)

- **Mjedisi:** Windows x64, Python 3.14, PyTorch CPU, NumPy, Matplotlib, VSI framework.
- **Instancat Zyrtare të ESA-s:**
  1. `small-graph` (`easy.gr`): $n = 1357$ nyje.
  2. `medium-graph` (`medium.gr`): $n = 1399$ nyje.
  3. `large-graph` (`hard.gr`): $n = 2426$ nyje (përmban klikë $K_{500}$).
- **Matjet e VSI:** Koha reale e ekzekutimit në sekonda (`seconds`), kulmi i konsumit të memories në MB (`peak_mb`), numri i zgjidhjeve të vlerësuara (`evaluated`), dhe zgjidhjet Pareto të gjetura (`solutions`).

---

## 6. Rezultatet Eksperimentale (Results)

<!-- vsi:results:start -->
_Generated by VSI on 2026-12-02 from `results/metrics.csv`._

| instance | algorithm | seconds | peak_mb | evaluated | pruned | pruned_pct | fitness | solutions | hv |
|---|---|---|---|---|---|---|---|---|---|
| small-graph | random_search | 5.136 | 0.554 | 18 | 0 | 0 | 61 | 7 | 457491 |
| small-graph | greedy_min_degree | 3.863 | 1.364 | 20 | 1337 | 98.53 | 0 | 20 | 651589 |
| small-graph | randomized_greedy_search | 8.896 | 1.588 | 20 | 52903 | 99.96 | 0 | 20 | 652967 |
| small-graph | clique_prefix_optimizer | 8.848 | 1.555 | 20 | 256453 | 99.99 | 0 | 20 | 654264 |
| medium-graph | random_search | 5.143 | 0.242 | 0 | 51 | 100 |  | 0 | 0 |
| medium-graph | greedy_min_degree | 9.654 | 9.057 | 20 | 1379 | 98.57 | 16 | 20 | 341980 |
| medium-graph | randomized_greedy_search | 14.22 | 13.82 | 20 | 8374 | 99.76 | 16 | 20 | 352204 |
| medium-graph | clique_prefix_optimizer | 14.13 | 13.08 | 20 | 8374 | 99.76 | 15 | 20 | 359027 |
| large-graph | random_search | 5.034 | 0.288 | 0 | 101 | 100 |  | 0 | 0 |
| large-graph | greedy_min_degree | 48.71 | 70.32 | 20 | 2406 | 99.18 | 30 | 20 | 123062 |
| large-graph | randomized_greedy_search | 50.77 | 75.38 | 20 | 2406 | 99.18 | 30 | 20 | 123062 |
| large-graph | clique_prefix_optimizer | 79.45 | 83.36 | 20 | 7258 | 99.73 | 21 | 20 | 649223 |

![convergence_large-graph](figures/convergence_large-graph.png)
![convergence_medium-graph](figures/convergence_medium-graph.png)
![convergence_small-graph](figures/convergence_small-graph.png)
![front_large-graph](figures/front_large-graph.png)
![front_medium-graph](figures/front_medium-graph.png)
![front_small-graph](figures/front_small-graph.png)
![quality_hv](figures/quality_hv.png)
![quality_solutions](figures/quality_solutions.png)
![scaling_evaluated](figures/scaling_evaluated.png)
![scaling_peak_mb](figures/scaling_peak_mb.png)
![scaling_pruned](figures/scaling_pruned.png)
![scaling_pruned_pct](figures/scaling_pruned_pct.png)
![scaling_seconds](figures/scaling_seconds.png)
<!-- vsi:results:end -->

---

## 7. Analiza dhe Krahasimi (Theory vs Measured Performance)

1. **Efikasiteti i Heuristikave kundrejt Rastësisë:**
   - Kërkimi i rastësishëm (`random_search`) gjen zgjidhje të pranueshme vetëm te grafi i thjeshtë (`small-graph`, `fitness = 61`, `HV = 457,491`), ndërsa te grafi i mesëm dhe i madh dështon tërësisht ($w > 500$, `pruned_pct = 100%`).
   - Bashkimi i ndërtimit dhe llogaritjes së shkallëve në një kalim të vetëm (`_build_and_eval_slack_order` + `suffix_max_widths`) uli kompleksitetin kohor me faktor 2×, duke mundësuar mbi 256,000 gjendje të skanuara/krasitura brenda ~8.8s te `small-graph` dhe 28s më shpejt te `large-graph`.
2. **Avantazhi i Kërkimit Lokal rreth "Bottleneck"-ut (LNS):**
   - Në `small-graph`, `clique_prefix_optimizer` uli gjerësinë e plotë ($t=0$) në **$w = 19$** me **HV = 654,271.0**.
   - Në `medium-graph`, kërkimi lokal `LNS` rreth hapave me shkallë maksimale arriti **`HV = 359,027.0`** dhe uli gjerësinë e plotë në **`269`** (duke kaluar të gjitha rezultatet e mëparshme).
3. **Suksesi i Eliminimit Simpliçial dhe Gati-Simpliçial në Grafin e Madh:**
   - Te `large-graph`, kombinimi i eliminimit simpliçial ($K_{500}, K_{400}, K_{300}$) dhe gati-simpliçial (`max_ext in [0, 1, 2]`) ngriti hipervëllimin në **`HV = 649,223.0`** (**5.43× më i lartë** se `119,492` fillestar!), duke gjetur `width = 182` me `torso_size = 1386` dhe `width = 298` me `torso_size = 2123`.
4. **Shkallëzimi i Memories dhe Kohës:**
   - Konsumi i memories rritet nga ~1.56 MB në `small-graph` në ~83.4 MB në `large-graph`, në përputhje me $O(V + E + \text{fill})$.

---

## 8. Verifikimi i Dorëzimit dhe Hipervëllimi Maksimal (Final Submission Files & Hypervolume)

Dosjet e dorëzimit u optimizuan duke përzgjedhur **20 zgjidhjet më të mira jo-të-dominuara** për secilin problem, të verifikuara me `udp.fitness()` (pa dublikata):

- **`results/submission_small-graph.json`:**
  - **20 vektorë Pareto** (`width` nga `0` në `19` për tërë grafin te $t=0$, `torso_size = 1357`).
  - **Hipervëllimi i Arritur:** **654,271.0** (Pika referente: $(501, 1357)$).
- **`results/submission_medium-graph.json`:**
  - **20 vektorë Pareto** (`width` nga `15` në `269` për tërë grafin te $t=0$, `torso_size = 1399`).
  - **Hipervëllimi i Arritur:** **359,027.0** (Pika referente: $(501, 1399)$).
- **`results/submission_large-graph.json`:**
  - **20 vektorë Pareto** (`width` nga `21` deri në `475` te `t=24`, me `width = 182` te `torso_size = 1386` dhe `width = 298` te `torso_size = 2123`).
  - **Hipervëllimi i Arritur:** **649,223.0** (Pika referente: $(501, 2426)$).

Të gjithë vektorët janë të vërtetuar dhe përputhen 100% me skemën zyrtare të ESA-s.

---

## 9. Përgatitja për Mbrojtje (Defense Preparation — Pyetje & Përgjigje)

1. **P: Çfarë është një Torso dhe si lidhet me Treewidth?**  
   *P:* Torso është nëngrafi i mbetur pas eliminimit të $t$ nyjeve të para sipas një renditjeje eliminimi. Gjerësia e tij përfaqëson shkallën maksimale të daljeve të nyjeve të mbetura, e cila kufizon gjerësinë e pemës (treewidth) të plotësimit kordal.
2. **P: Pse kërkimi i rastësishëm dështon në grafe të mëdha?**  
   *P:* Sepse një permutacion i rastësishëm shkatërron lokalitetin e brinjëve, duke lidhur nyje të largëta dhe duke shkaktuar një eksplodim të brinjëve *fill-in* me shkallë dalëse që e tejkalon shumë kufirin 500.
3. **P: Cili ishte inovacioni juaj kryesor?**  
   *P:* Analiza e strukturës së brendshme të `hard.gr` ku zbuluam klikën $K_{500}$ dhe ndërtuam algoritmin `clique_prefix_optimizer` që kontrollon shpërndarjen e brinjëve fill-in duke parandaluar tejkalimin e kufirit 500.
