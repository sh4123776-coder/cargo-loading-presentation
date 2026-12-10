# Balanced Genetic Algorithm: S0-S6

From this directory, run the complete baseline and six perturbation scenarios:

```powershell
python main.py
```

The runner executes each scenario independently, then rebuilds the result table
and CPLEX comparison plots. To run one scenario only:

```powershell
$env:GA_DATASET = "S3"
python main.py --scenario S3
```

`results/` contains the per-scenario GA outputs, `all_scenarios_results.csv`,
the CPLEX reference data, and the merged comparison. `plots/` contains the
profit and CPU-time comparisons.

Scenarios S1 and S2 are infeasible under the minimum-cargo and balance
constraints; they are checked and reported without attempting to run the GA.
The CPLEX profit references and CPU times are recorded in
`results/cplex_results.csv`. The supplied CPU measurements are included in the
comparison table and CPU-time charts.

The scenarios are:

| Scenario | Perturbation | CPLEX CPU (s) |
| --- | --- | ---: |
| S0 | Original baseline | 0.046875 |
| S1 | Weight capacities `[5, 8, 6]` | 0.031250 |
| S2 | Volume capacities `[3000, 4000, 3000]` | 0.015625 |
| S3 | Cargo availability `[8, 6, 10, 5]` | 0.031250 |
| S4 | Cargo volume per tonne `[700, 850, 750, 600]` | 0.062500 |
| S5 | Minimum transported percentage `45%` | 0.078125 |
| S6 | Balance coefficients `[10, 12, 6]` | 0.031250 |

## Interactive dashboard

Install the project dependencies and start the dashboard from this directory:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

The dashboard uses a warm, muted palette and a compact sidebar for navigation.
The overview compares all seven scenarios, with advanced profit-gap and CPU
charts. The interactive guide explains the purpose of S0–S6 and lets you
select a scenario to inspect its results and charts. Select S0–S6 in the
sidebar to open its own page with scenario parameters, GA/CPLEX results, and
the GA loading solution when feasible.
Profit and CPU charts place GA and CPLEX in separate panels, with CPU values
shown on each bar. Infeasible scenarios show their CPLEX time and mark the GA
time as not launched. Run `python main.py` first to create the scenario results.
