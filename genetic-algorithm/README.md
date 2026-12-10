# Aircraft cargo loading

The model maximizes profit from shipping fractional tonnes of cargo in the front, middle, and back compartments. Each compartment has weight and volume limits. Each cargo has an availability limit and a 30% minimum shipment. The optional balance constraint makes each compartment use the same fraction of its own weight capacity.

## CPLEX Optimization Studio

The `opl` folder contains the `Cargo Loading` project, reconstructed locally from the Drive screenshots. Import it via **File > Import > Existing OPL projects** and select the `opl` directory. Under **Run Configurations**, choose one of the twelve configurations for S0–S5 and the two balance settings. The Scripting log shows the objective, tonnes shipped, solver CPU time, reduced costs, shadow prices, and sensitivity ranges. A reported solver CPU time of zero is below the timer's resolution. The values `2147483647` and `-2147483647` in the sensitivity columns represent unbounded endpoints.

With the installed Studio command line, run these commands from the repository root:

```powershell
oplrun -ph -p opl
oplrun -p opl 'S0 with balance'
```

S0 is the assignment's original instance. S1 and S2 add cargoes, S3 and S4 vary capacities, and S5 combines both changes. To refresh OPL data after updating the dataset dictionaries in `datasets.py` and `GA_with_balance/datasets.py`, run `./.venv/Scripts/python.exe opl/export_datasets.py` from the repository root. The exporter checks that both Python variants use matching inputs.

## Genetic algorithms

The local `.venv` uses Python 3.13 with NumPy, pandas, SciPy, and Matplotlib. The root `experiment.py` runs S0–S5 without balance. `GA_with_balance/run_all_experiments.py` selects each dataset by updating `config.py` and launches the balanced GA. The balanced GA uses SciPy/HiGHS to generate feasible candidates. Both variants write relative to their working directory, so the commands below use separate run folders to preserve the repository's saved results and configuration.

```powershell
$repo = (Get-Location).Path
$python = Join-Path $repo '.venv/Scripts/python.exe'
$runs = Join-Path (Split-Path $repo) 'local-runs'
$unbalanced = Join-Path $runs 'ga-without-balance'
$balanced = Join-Path $runs 'ga-with-balance'
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Force -Path $unbalanced, $balanced | Out-Null

Push-Location $unbalanced
& $python (Join-Path $repo 'experiment.py')
Pop-Location

Get-ChildItem (Join-Path $repo 'GA_with_balance') -Filter '*.py' | Copy-Item -Destination $balanced
Push-Location $balanced
& $python run_all_experiments.py
Pop-Location
```

The verified local runs are in the sibling `local-runs` directory. `comparison.csv` matches each GA result with the corresponding CPLEX solve. The original plotting scripts use the S0 CPLEX reference value in their comparisons, so use the new CSV for per-dataset gaps.

## Scaling benchmark

Run this from the repository root with `oplrun` on `PATH`:

```powershell
./.venv/Scripts/python.exe -u benchmark_scaling.py ../local-runs/scaling-new
```

For a shorter live demo of the two cases on either side of the cutoff, add `--sizes 333 334 --seeds 456` to the command.

The benchmark starts with S0 and uses reproducible synthetic instances for 32, 128, 256, 333, and 334 cargoes. It scales compartment capacities with total available cargo, keeps the three compartments and 30% minimum load, and uses the model without balance for both methods. It stops the size sweep after the first CPLEX Community Edition size rejection. Each size uses three GA seeds with 32 individuals and 40 generations by default. The regular `experiment.py` still defaults to 100 individuals and 200 generations.

`comparison.csv` records one row per GA run. It includes solver status, objective, feasibility, CPU and elapsed times, and the gap against the independent SciPy/HiGHS optimum. The CPLEX solver wall time measures `cplex.solve()` and process wall time measures the full `oplrun` command, including license checks and report output. GA wall time includes initialization and local search and excludes writing result files. Each case directory contains its OPL input, CPLEX log, HiGHS allocation, and GA logs, allocations, and convergence histories.

## Academic CPLEX time-limit benchmark

```powershell
./.venv/Scripts/python.exe -u benchmark_academic.py ../local-runs/academic-times-new --oplrun 'C:/Program Files/IBM/ILOG/CPLEX_Studio222/opl/bin/x64_win64/oplrun.exe'
```

This benchmark uses the same continuous, three-compartment model without balance. The 30-second CPLEX limit applies to the solver's wall clock. The size sweep stops at the first time limit with automatic LP method selection and retries that instance with primal simplex under its own 30-second limit. The comparison uses the larger feasible CPLEX objective. The process time in the CSV also includes OPL model generation and reporting.

The GA uses eight individuals, seed 123, and up to 200 generations. Its 30-second budget includes initialization, evolution, and local search. It includes one chromosome built by the existing greedy repair routine and tests a second GA run with random initialization at the cutoff. The CSV records the best initial-population profit as well as final profit. Both CPLEX and GA allocations are validated against the original constraints.

The reference upper bound comes from pooling the compartment weight capacities and relaxing the volume limits. After assigning each cargo's minimum, that relaxation is solved by filling the remaining weight in descending profit per tonne. A feasible compartment allocation that attains this upper bound certifies the original LP optimum. `reference_exact` indicates where the benchmark verified that certificate. `cplex.csv` includes each CPLEX attempt, and `comparison.csv` compares the best CPLEX attempt with each GA run.

## Five-minute comparison across all datasets

```powershell
./.venv/Scripts/python.exe -u benchmark_all.py ../local-runs/academic-all-new --oplrun 'C:/Program Files/IBM/ILOG/CPLEX_Studio222/opl/bin/x64_win64/oplrun.exe'
```

The driver runs S0–S5 with and without balance, followed by all previously benchmarked synthetic sizes from 32 to 256,000 cargoes without balance. It runs the methods serially and uses a 300-second solve limit. The assignment cases use the original GA settings. The scaled cases use seed 123, eight individuals, a greedy-repair starting allocation, and up to 200 generations. Evolution finishes early after eight consecutive generations without a gain. The GA then applies local search within the remaining budget.

The comparison records model size, wall time, objective, feasibility, solver status, GA stop reason, and the GA's gap to the reference. The CPLEX and GA solver wall times exclude result export. The process timings include additional setup, verification, and export. The raw solver logs, instance data, allocations, and GA histories are saved by case.
