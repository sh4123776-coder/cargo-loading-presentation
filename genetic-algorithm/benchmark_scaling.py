"""Compare the existing GA and installed CPLEX on the same growing cargo LPs."""

import argparse
from contextlib import redirect_stdout
from pathlib import Path
import re
import subprocess
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, eye, hstack, kron, vstack

from datasets import DATASETS
from fitness import evaluate_individual
from main import run_genetic_algorithm
from opl.export_datasets import OPL, write_dat


SIZES = (4, 32, 128, 256, 333, 334)
DATA_SEED = 20261208


def make_dataset(count):
    if count == 4:
        return DATASETS["S0"]

    # Drawing rows keeps the smaller instances as prefixes of the larger ones.
    sample = np.random.default_rng(DATA_SEED).random((count, 3))
    available = np.floor(10 + 15 * sample[:, 0])
    volume = np.floor(360 + 350 * sample[:, 1])
    profit = np.round(175 + 0.28 * volume + 90 * (sample[:, 2] - 0.5))
    original = DATASETS["S0"]
    scale = available.sum() / original["available"].sum()
    return {
        "name": f"Scaled cargo LP ({count} cargoes)",
        "compartments": original["compartments"],
        "cargoes": [f"C{i}" for i in range(1, count + 1)],
        "available": available,
        "volume_per_ton": volume,
        "profit": profit,
        "weight_capacity": np.round(original["weight_capacity"] * scale, 6),
        "volume_capacity": np.round(original["volume_capacity"] * scale, 6),
        "min_percentage": original["min_percentage"],
    }


def run_cplex(oplrun, case_dir, name, data):
    instance = case_dir / f"{name}.dat"
    write_dat(instance, name, data)
    started = perf_counter()
    solve = subprocess.run(
        [oplrun, str(OPL / "CargoLoading.mod"), str(instance), str(OPL / "without-balance.dat")],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
    )
    wall = perf_counter() - started
    log = case_dir / "cplex.log"
    log.write_text(solve.stdout, encoding="utf-8")
    if re.search(r"(?:CPLEX\s+Error\s+1016|CPLEX\s+code\s*=\s*1016)", solve.stdout, re.I):
        return "Community Edition limit (1016)", None, None, None, wall

    summary = re.search(rf"^SUMMARY,{name},0,([^,]+),([^\n]+)$", solve.stdout, re.M)
    solver_wall = re.search(r"^Solver wall seconds: ([^\n]+)$", solve.stdout, re.M)
    if solve.returncode != 0 or not summary or not solver_wall:
        raise RuntimeError(f"Unexpected CPLEX result. See {log}")
    return "Optimal", float(summary[1]), float(summary[2]), float(solver_wall[1]), wall


def verify_profit(matrix, data):
    result = evaluate_individual(matrix, data)
    violation = max(float(result[key].max()) for key in (
        "weight_violation", "volume_violation", "availability_violation", "minimum_violation",
    ))
    if not np.isfinite(matrix).all() or matrix.min() < -1e-7 or violation > 1e-6:
        raise RuntimeError(f"Invalid cargo allocation (maximum constraint violation {violation:g})")
    return result["profit"]


def reference_optimum(data):
    """Solve the same continuous LP independently using SciPy/HiGHS."""
    count = len(data["cargoes"])
    compartments = len(data["compartments"])
    compartment_id = eye(compartments, format="csr")
    weight = kron(compartment_id, csr_matrix(np.ones((1, count))), format="csr")
    volume = kron(compartment_id, csr_matrix(data["volume_per_ton"][None, :]), format="csr")
    cargo = hstack([eye(count, format="csr")] * compartments, format="csr")
    started = perf_counter()
    result = linprog(
        -np.tile(data["profit"], compartments),
        A_ub=vstack([weight, volume, cargo, -cargo], format="csr"),
        b_ub=np.concatenate([data["weight_capacity"], data["volume_capacity"], data["available"],
                             -data["min_percentage"] * data["available"]]),
        method="highs",
    )
    wall = perf_counter() - started
    if not result.success:
        raise RuntimeError(f"HiGHS reference failed: {result.message}")
    matrix = result.x.reshape(compartments, count)
    return verify_profit(matrix, data), wall, matrix


def benchmark(args):
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for count in args.sizes:
        name = f"N{count:04d}"
        case_dir = output / name
        case_dir.mkdir()
        data = make_dataset(count)
        status, cplex_profit, cpu, wall, process_wall = run_cplex(args.oplrun, case_dir, name, data)
        optimum, reference_wall, allocation = reference_optimum(data)
        np.save(case_dir / "highs_optimal.npy", allocation)
        if cplex_profit is not None and not np.isclose(cplex_profit, optimum, rtol=1e-8, atol=1e-6):
            raise RuntimeError(f"CPLEX and HiGHS disagree for {name}")
        print(f"{name} | CPLEX: {status} | HiGHS optimum: ${optimum:,.2f}", flush=True)

        for seed in args.seeds:
            run_id = f"seed-{seed}"
            log_path = case_dir / f"{run_id}.log"
            with log_path.open("w", encoding="utf-8", buffering=1) as log, redirect_stdout(log):
                ga = run_genetic_algorithm(
                    data, run_id, case_dir, population_size=args.population,
                    generations=args.generations, seed=seed,
                )
            solution_dir = case_dir / run_id
            if not ga["Feasible"]:
                raise RuntimeError(f"GA found no feasible allocation for {name}, seed {seed}")
            ga_profit = verify_profit(np.load(solution_dir / "best_solution.npy"), data)
            if not np.isclose(ga_profit, ga["Best_Profit"], rtol=0, atol=1e-6) or ga_profit > optimum + 1e-6:
                raise RuntimeError(f"Inconsistent GA objective for {name}, seed {seed}")
            initial_profit = pd.read_csv(solution_dir / "generation_history.csv").iloc[0]["Best_Feasible_Profit"]
            gap = max(0.0, (optimum - ga_profit) / optimum * 100)
            results.append({
                "cargoes": count, "variables": 3 * count, "constraints": 2 * count + 6,
                "cplex_status": status, "cplex_profit": cplex_profit, "cplex_solver_cpu_s": cpu,
                "cplex_solver_wall_s": wall, "cplex_process_wall_s": process_wall,
                "highs_optimum": optimum, "highs_wall_s": reference_wall, "ga_seed": seed,
                "ga_population": args.population, "ga_generations": args.generations,
                "ga_initial_profit": initial_profit, "ga_profit": ga_profit, "ga_gap_pct": gap,
                "ga_feasible": True, "ga_cpu_s": ga["CPU_Time"], "ga_wall_s": ga["Wall_Time"],
            })
            pd.DataFrame(results).to_csv(output / "comparison.csv", index=False)
            print(f"  GA seed {seed}: ${ga_profit:,.2f}, gap {gap:.3f}%, {ga['Wall_Time']:.3f} s wall",
                  flush=True)

        if status != "Optimal":
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for datasets, logs, and results")
    parser.add_argument("--sizes", nargs="+", type=int, default=SIZES)
    parser.add_argument("--seeds", nargs="+", type=int, default=(123, 456, 789))
    parser.add_argument("--population", type=int, default=32)
    parser.add_argument("--generations", type=int, default=40)
    parser.add_argument("--oplrun", default="oplrun")
    args = parser.parse_args()
    if list(args.sizes) != sorted(set(args.sizes)) or min(args.sizes) < 4:
        parser.error("sizes must be strictly increasing integers of at least 4")
    if len(set(args.seeds)) != len(args.seeds) or min(args.seeds) < 0:
        parser.error("seeds must be unique nonnegative integers")
    if args.population < 4 or args.generations < 0:
        parser.error("use at least four individuals and a nonnegative generation count")
    benchmark(args)


if __name__ == "__main__":
    main()
