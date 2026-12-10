# Cargo loading experiments · My contribution

This repository accompanies my section on varying the data and comparing CPLEX with a genetic algorithm (GA) as the cargo manifest grows. The [team repository](https://github.com/elve011/genetic-algorithm/tree/00a33c5b66376a570f5da364037f1a78c46811a2) contains the original four-cargo case, the team's scenario datasets, and the original balanced GA.

## Why I changed the GA for the scale tests

I wanted to reach large enough instances to see how CPLEX's runtime grows compared with the time needed by a heuristic to find a feasible loading plan. The original GA uses **100 candidate loading plans per generation** and calls a linear solver repeatedly to create feasible candidates. At large sizes that combines a large search workload with a dense constraint matrix. In a trial on 8,000 cargoes, one call to generate a single feasible plan took about **8.04 seconds**. I reduced the scale-test population to **8 plans** and kept **200 generations**.

I also changed how the scale-test GA builds each candidate. It starts with the mandatory cargo quantities, ranks the remaining tonnes using profit and volume, and distributes each cargo among the holds in proportion to hold weight capacity. That enforces balance by construction and avoids the repeated LP solves. This proportional split restricts the loading patterns that the adapted GA explores. CPLEX still solves the full balanced model. The scale-test GA uses tournament selection with three candidates, one elite, 80% crossover, and 20% mutation. The [implementation](src/stress_balanced.py) defaults to eight plans and exposes the population size for the experiment below.

## Why eight plans were enough for this comparison

I reran **the same adapted GA** with 8, 16 and 32 plans on three balanced manifests. Each setting used the same three seeds (123, 124 and 125), the 30% minimum, and 200 generations. The table shows median CPU seconds and the median profit shortfall from the CPLEX optimum. This test isolates population size within the adapted GA. The 100-plan original GA also uses a different method for creating feasible plans.

| Cargoes | 8 plans CPU (s) | Profit gap | 16 plans CPU (s) | Profit gap | 32 plans CPU (s) | Profit gap |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.25 | 1.660% | 0.52 | 1.541% | 1.09 | 1.541% |
| 8,000 | 0.56 | 2.169% | 1.56 | 2.166% | 3.31 | 2.149% |
| 64,000 | 7.27 | 2.264% | 15.67 | 2.256% | 32.39 | 2.253% |

At 64,000 cargoes, 32 plans used about **4.46× the CPU time** of eight plans and reduced the median gap by **0.011 percentage points**. I kept eight plans for the main stress tests because the larger populations yielded small improvements for the extra compute in these trials. The supporting slide was removed from the final presentation. Its [elapsed-time version](outputs/ga-population-sweep/population-slide.png), [summary](outputs/ga-population-sweep/comparison.csv), and [all 27 runs](outputs/ga-population-sweep/runs.csv) are here for review. The CPU measurements in the table cover the Python GA call, including saving its run outputs. The elapsed-time column in the CSV measures the search including initialization.

## Datasets I added and what I used them for

| Experiment | What changed | Where to find the results |
|---|---|---|
| Nine-cargo feasibility check | I added one 18 t cargo to the team's eight-cargo manifest while keeping the original aircraft and 30% rule. The minimum then required 39 t for 34 t of capacity. | [Generated instance and CPLEX log](outputs/nine-cargo/) |
| Scale tests | I generated ten synthetic manifests, **S6–S15**, with 1,000, 2,000, 4,000, 8,000, 16,000, 32,000, 64,000, 128,000, 256,000 and 512,000 cargoes. The generator uses seed 20261208, keeps earlier cargoes when going up a size, and scales weight and volume limits with offered tonnage. Balance and the 30% minimum were enforced throughout. | [S6–S15 results, manifests, logs, allocations and generation histories](outputs/balanced-200gen/) |
| Minimum-load sweep | On the seven synthetic manifests from 1,000 to 64,000 cargoes, I varied the minimum to 0%, 15%, 30% and 45%. All four settings at a given size use the same cargoes and aircraft limits. | [28 configurations and recorded results](outputs/minimum-load-sweep/comparison.csv) |
| Population sweep and original GA checks | I reused the generated manifests to measure the effect of doubling the adapted population and to check the dense original GA's practical limits. The original GA results indicate run status, including unfinished and memory-limited cases. | [Population sweep](outputs/ga-population-sweep/), [original GA check status](outputs/original-ga/comparison.csv), [8,000-cargo single-plan probe](outputs/original-ga/capacity-probes/8000-30/probe.json) |

[Instances CSV](instances.csv) gives the exact paths and minimum settings. The stress-test S6 refers to 1,000 synthetic cargoes. The team's upstream scenario called S6 is a separate four-cargo case.

The [main CPLEX versus GA table](outputs/balanced-200gen/comparison.csv) reports **elapsed seconds** for both methods. At 256,000 cargoes, CPLEX proved optimality in **535.44 s** and the adapted GA finished in **29.16 s**, **2.27%** below the optimum. At 512,000 cargoes, CPLEX reached its 900 s limit without a feasible plan. The adapted GA finished in **61.26 s** with a **2.27%** gap to an optimum certified independently by matching a verified feasible allocation to a relaxed upper bound. The [S15 evidence](outputs/balanced-200gen/S15/) includes that allocation and the solver log. The profit gap is 100 × (reference optimum − GA profit) / reference optimum. The [interactive charts](outputs/Comparaison%20-%2010%20stress%20tests.html) can be downloaded and opened in a browser.

## Run the experiments

From the repository root, install the [Python dependencies](requirements.txt). Install CPLEX Optimization Studio separately for new CPLEX runs. Set OPLRUN to the path of oplrun if it is outside PATH. The GA population sweep uses the archived CPLEX optima and runs without CPLEX.

```text
python -m pip install -r requirements.txt
python src/generate_datasets.py recreated
python src/benchmark_population.py
```

The [generator](src/generate_datasets.py) writes the synthetic stress manifests and their minimum-load variants. The nine-cargo manifest is the direct edit described above and is supplied as an OPL file. The generator uses the baseline aircraft dimensions and offered total as scaling constants.

[src/stress_balanced.py](src/stress_balanced.py) runs or resumes the main series using the [OPL model](src/opl/CargoLoading.mod). Completed runs are read from the archive, so use a separate working copy without the archived run folders for a fresh campaign. [src/benchmark_minimum_load.py](src/benchmark_minimum_load.py) uses the completed 30% scale evidence and generates or loads the other minimum-load results. The published outputs include the timing replay used for the 30% curves.
