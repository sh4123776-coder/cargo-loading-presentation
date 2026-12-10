# Cargo loading presentation and benchmark archive

Start with the [slide index](slide-index.csv), the [exact OPL instance inventory](instances.csv) or the [team presentation](outputs/Fret%20a%C3%A9rien%20-%20Pr%C3%A9sentation%20%C3%A9quipe.pptx). The archive also includes the HTML presentation, the nine-slide Canva source excerpt and the comparison dashboards. [Canva sections 4 and 5](https://www.canva.com/d/vuhp8wvHkylQqSe).

## Datasets and instances in the presentation

| Slides | Series | Instances and changes | Inputs and evidence |
|---|---|---|---|
| 3–27 | S0, baseline | Four cargoes, three holds, 68 t offered, 34 t of hold weight capacity, 30% per-cargo minimum and equal weight utilization across holds. Includes the optimal loading plan, alternate optimal plan, sensitivity results and the original GA's baseline and timed replay. | [OPL manifests](genetic-algorithm/opl/), [baseline solver log](local-runs/cplex/S0-with-balance.log), [original GA outputs](genetic-algorithm/GA_with_balance/results/), [timed replay](outputs/S0-timed-replay/) |
| 29–30 | Team variants | S1 adds two cargoes (six total), S2 adds two more (eight total). Neuf adds C1's 18 t as a ninth cargo and is infeasible. S3 and S4 change all hold weight and volume limits by +20% and −20% respectively on the four-cargo manifest. S5 uses the six-cargo manifest with changed weight and volume limits. | [Team manifests and CPLEX output](local-runs/academic-all-300s/), [nine-cargo case](local-runs/variation-manifeste/), [GA replays](outputs/balanced-200gen/small-cases/team/) |
| 31 | Upstream variants, revision 00a33c5 | S1 reduces hold weight, S2 reduces hold volume, S3 reduces offered quantities, S4 increases volume per tonne, S5 raises the minimum to 45%, S6 changes the weight-balance ratio. All start from the four-cargo S0. S1 and S2 fail feasibility. | [Exact inputs, source snapshot and solver logs](provenance/upstream-00a33c5/), [GA replays](outputs/balanced-200gen/small-cases/github/) |
| 32 and 34 | Balanced scale tests, 30% minimum | S6 through S15 contain 1,000, 2,000, 4,000, 8,000, 16,000, 32,000, 64,000, 128,000, 256,000 and 512,000 cargoes. Each larger manifest preserves earlier cargoes. Weight and volume limits scale with total offered weight. | [Comparison CSV](outputs/balanced-200gen/comparison.csv), [per-case manifests, solutions, logs and figures](outputs/balanced-200gen/) |
| 33 | Minimum-load sweep | At each of the seven sizes from 1,000 to 64,000 cargoes, test 0%, 15%, 30% and 45% minimum. This gives 28 configurations, including the seven shared 30% baseline cases. | [Sweep inputs and results](outputs/minimum-load-sweep/), [all generation histories](outputs/minimum-load-sweep/Historiques%20-%2028%20essais.zip) |

S-numbers are local to their series. For example, upstream S6 has four cargoes and changes the balance ratio. Scale-test S6 has 1,000 cargoes. The CSV lists paths and SHA-256 digests so repeated files and distinct instances can be identified.

## Algorithms and code

| Method | Role | Code |
|---|---|---|
| IBM ILOG CPLEX via OPL | Continuous linear program for profit maximization. The baseline includes reduced costs, shadow prices and sensitivity ranges. Scale tests use automatic method selection and a 900 s elapsed time limit. CPLEX reaches the limit without a feasible plan on S15. | [OPL formulation](genetic-algorithm/opl/CargoLoading.mod), [benchmark runner](genetic-algorithm/benchmark_academic.py) |
| Original balanced genetic algorithm | Baseline and small cases. Population 100, 200 generations, seed 42, tournament of three, two elites, crossover 80%, mutation 10%. Feasible candidates are generated using SciPy's HiGHS LP solver. | [Team source](genetic-algorithm/GA_with_balance/), [upstream variant](provenance/upstream-00a33c5/GA_with_balance/), [replay scripts](provenance/slide-build/) |
| Adapted balanced genetic algorithm | Scale and minimum-load tests. Population 8, 200 generations, seed 123, tournament of three, one elite, crossover 80%, mutation 20%. Uses randomized cargo priorities and proportional allocations to the three holds. | [GA and scale runner](genetic-algorithm/stress_balanced.py), [manifest generator](genetic-algorithm/benchmark_scaling.py), [minimum sweep](genetic-algorithm/benchmark_minimum_load.py) |
| Independent LP check and bound certificate | HiGHS checks the alternate S0 optimum. The scale benchmark can certify an optimum when a verified allocation attains the relaxed profit upper bound. S15's reported GA gap uses this independent optimum. | [Independent LP](genetic-algorithm/benchmark_scaling.py), [upper bound and feasible allocation](genetic-algorithm/benchmark_academic.py), [S15 evidence](outputs/balanced-200gen/S15/) |

The original S0 timing cited in the presentation is CPU time. The instrumented baseline replay and the scale comparison use elapsed time. Check the column names and run provenance before combining times.

## Additional project files

- [Assignment and source presentations](references/) contain the original PDF, the team's starting PowerPoint and the HTML design reference.
- [Slide authoring and provenance](provenance/) contains available build and replay scripts, the frozen upstream scenarios, and screenshot and illustration assets. The PowerPoint files preserve the exact embedded assets used in the slides. Build scripts are archived Windows working scripts and may refer to the original workspace or temporary paths. They are not a portable one-command slide build.
- [Original GA scale reruns](outputs/original-ga/) preserve completed, pending and memory-limited scenarios as of the archive snapshot.
- [Population sweep](outputs/ga-population-sweep/) preserves the 8-, 16- and 32-plan experiment and per-generation data from the comparison later removed from the final deck.
- [Historical benchmarks](local-runs/) and [timing reruns](outputs/ga-timing-reruns/) include earlier scaling and license checks, with the original settings and results.
- To run the code, use Python with NumPy, SciPy, pandas and matplotlib. The OPL runs require a separate IBM ILOG CPLEX Optimization Studio installation. Windows PowerPoint authoring scripts additionally use PowerPoint and pywin32.

Primary upstream code: [elve011/genetic-algorithm](https://github.com/elve011/genetic-algorithm). The archive contains the project revisions and local changes used during the work.
