"""Compare academic CPLEX and the GA on all previously tested cargo datasets."""

import argparse
from contextlib import redirect_stdout
import os
from pathlib import Path
import re
from shutil import copy2
import subprocess
import sys
from time import perf_counter

import numpy as np
import pandas as pd

from benchmark_academic import reference_bound, relative_gap, timed_cplex, timed_ga, verify_allocation
from benchmark_scaling import make_dataset
from config import POPULATION_SIZE, RANDOM_SEED
from datasets import DATASETS
from main import run_genetic_algorithm


SCALED_SIZES = (32, 128, 256, 333, 334, 2_000, 8_000, 16_000, 32_000, 64_000, 128_000, 256_000)
DEFAULT_LIMIT = 300
REPO = Path(__file__).resolve().parent


def datasets():
    for dataset, data in DATASETS.items():
        for balance in (False, True):
            mode = "with-balance" if balance else "without-balance"
            yield f"{dataset}-{mode}", dataset, "Assignment", balance, data
    for count in SCALED_SIZES:
        name = f"N{count:06d}"
        yield name, name, "Scaled", False, make_dataset(count)


def run_cplex(oplrun, output, limit):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for case_name, dataset, family, balance, data in datasets():
        case = output / case_name
        case.mkdir()
        count = len(data["cargoes"])
        print(f"CPLEX | {case_name} | {count:,} cargoes", flush=True)
        result = timed_cplex(oplrun, case, data, limit, balance=balance)
        bound = result["cplex_profit"] if result["cplex_status"] == "Optimal" else None
        reference_exact = bound is not None
        reference_method = "CPLEX optimal" if reference_exact else "Unavailable"
        if family == "Scaled":
            bound, allocation, _ = reference_bound(data)
            reference_exact = allocation is not None
            reference_method = "Weight bound attained" if reference_exact else "Weight upper bound"
            if allocation is not None:
                np.save(case / "reference-allocation.npy", allocation)
            if result["cplex_status"] == "Optimal" and reference_exact:
                if not np.isclose(result["cplex_profit"], bound, rtol=0, atol=1e-4):
                    raise RuntimeError(f"CPLEX and the reference disagree for {case_name}")
            if not reference_exact and result["cplex_status"] == "Optimal":
                bound = result["cplex_profit"]
                reference_exact = True
                reference_method = "CPLEX optimal"
        rows.append({
            "case": case_name, "dataset": dataset, "family": family, "balance": balance,
            "cargoes": count, "compartments": 3, "variables": 3 * count,
            "constraints": 2 * count + 6 + 2 * balance, "limit_s": limit,
            **result, "reference_profit": bound, "reference_exact": reference_exact,
            "reference_method": reference_method,
        })
        pd.DataFrame(rows).to_csv(output / "cplex.csv", index=False)
        print(f"  {result['cplex_status']} in {result['cplex_solver_wall_s']:.3f} s; "
              f"profit={result['cplex_profit']}", flush=True)


def balanced_ga(dataset, case, data, limit):
    work = case / "ga"
    work.mkdir(exist_ok=True)
    for source in (REPO / "GA_with_balance").glob("*.py"):
        copy2(source, work)
    config = work / "config.py"
    text, changed = re.subn(r'^SELECTED_DATASET\s*=\s*"S[0-5]"$',
                            f'SELECTED_DATASET = "{dataset}"', config.read_text(encoding="utf-8"),
                            flags=re.M)
    if changed != 1:
        raise RuntimeError("Expected one dataset selector for the balanced GA")
    config.write_text(text, encoding="utf-8")
    with (case / "ga.log").open("w", encoding="utf-8") as log:
        subprocess.run([sys.executable, "-u", "main.py"], cwd=work, stdout=log,
                       stderr=subprocess.STDOUT, check=True, timeout=limit,
                       env={**os.environ, "PYTHONUTF8": "1"})
    results = work / "results"
    ga = pd.read_csv(results / f"{dataset}_results.csv").iloc[0]
    if ga["Dataset"] != dataset or not ga["Feasible"]:
        raise RuntimeError(f"Balanced GA failed to produce a feasible allocation for {dataset}")
    profit = verify_allocation(np.load(results / f"{dataset}_best_solution.npy"), data, balance=True)
    if not np.isclose(profit, ga["Best Profit"], rtol=0, atol=1e-6):
        raise RuntimeError(f"Balanced GA profit failed validation for {dataset}")
    return {"ga_profile": "Original balanced", "ga_start": "LP-generated population", "ga_seed": 42,
            "ga_population": 100, "ga_generations": 200, "ga_initial_profit": None,
            "ga_wall_s": ga["Wall Time"], "ga_profit": profit, "ga_stop": "Generation limit"}


def assignment_ga(dataset, case, data):
    work = case / "ga"
    with (case / "ga.log").open("w", encoding="utf-8", buffering=1) as log, redirect_stdout(log):
        result = run_genetic_algorithm(data, dataset, work)
    if not result["Feasible"]:
        raise RuntimeError(f"GA produced no feasible allocation for {dataset}")
    profit = verify_allocation(np.load(work / dataset / "best_solution.npy"), data)
    if not np.isclose(profit, result["Best_Profit"], rtol=0, atol=1e-6):
        raise RuntimeError(f"GA profit failed validation for {dataset}")
    initial = pd.read_csv(work / dataset / "generation_history.csv").iloc[0]["Best_Feasible_Profit"]
    seed = RANDOM_SEED + sum(ord(char) for char in dataset)
    return {"ga_profile": "Original unbalanced", "ga_start": "Random population", "ga_seed": seed,
            "ga_population": POPULATION_SIZE, "ga_generations": result["Generations"], "ga_initial_profit": initial,
            "ga_wall_s": result["Wall_Time"], "ga_profit": profit, "ga_stop": "Generation limit"}


def run_ga(output):
    cplex = pd.read_csv(output / "cplex.csv").set_index("case")
    catalog = list(datasets())
    names = [case[0] for case in catalog]
    if list(cplex.index) != names:
        raise ValueError("The CPLEX sweep must cover the entire dataset catalog before running the GA")
    rows = []
    result_path = output / "comparison.csv"
    if result_path.exists():
        rows = pd.read_csv(result_path).to_dict("records")
        if [row["case"] for row in rows] != names[:len(rows)]:
            raise ValueError("Saved comparisons do not match this benchmark's dataset catalog")
    for case_name, dataset, family, balance, data in catalog[len(rows):]:
        case = output / case_name
        current = cplex.loc[case_name].to_dict()
        limit = current["limit_s"]
        reference = current["reference_profit"]
        print(f"GA | {case_name} | {len(data['cargoes']):,} cargoes", flush=True)
        started = perf_counter()
        if balance:
            ga = balanced_ga(dataset, case, data, limit)
        elif family == "Assignment":
            ga = assignment_ga(dataset, case, data)
        else:
            ga = timed_ga(data, case, limit, population_size=8, generations=200, seed=123,
                          greedy_start=True, patience=8)
            ga["ga_profile"] = "Scaled greedy-start"
        ga_process_wall = perf_counter() - started
        if pd.notna(reference) and ga["ga_profit"] is not None and ga["ga_profit"] > reference + 1e-4:
            raise RuntimeError(f"The feasible GA result exceeds the upper bound for {case_name}")
        rows.append({
            "case": case_name, **current, **ga, "ga_process_wall_s": ga_process_wall,
            "ga_status": "Feasible" if ga["ga_profit"] is not None else "No feasible allocation",
            "cplex_gap_pct": relative_gap(current["cplex_profit"], reference) if pd.notna(reference) else None,
            "ga_gap_pct": relative_gap(ga["ga_profit"], reference) if pd.notna(reference) else None,
        })
        staged = result_path.with_suffix(".tmp")
        pd.DataFrame(rows).to_csv(staged, index=False)
        staged.replace(result_path)
        print(f"  {rows[-1]['ga_status']} in {ga['ga_wall_s']:.3f} s; "
              f"profit={ga['ga_profit']}; {ga['ga_stop']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--oplrun", type=Path)
    parser.add_argument("--limit", type=float, default=DEFAULT_LIMIT)
    parser.add_argument("--phase", choices=("cplex", "ga", "both"), default="both")
    args = parser.parse_args()
    if not np.isfinite(args.limit) or args.limit <= 0:
        parser.error("--limit must be a positive number of seconds")
    output = args.output.resolve()
    if args.phase != "ga":
        if args.oplrun is None:
            parser.error("supply the academic --oplrun executable for the CPLEX sweep")
        run_cplex(args.oplrun.resolve(strict=True), output, args.limit)
    if args.phase != "cplex":
        run_ga(output)


if __name__ == "__main__":
    main()
