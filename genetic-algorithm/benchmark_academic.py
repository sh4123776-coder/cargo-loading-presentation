"""Scale the continuous cargo model until academic CPLEX reaches a wall-time limit."""

import argparse
from pathlib import Path
import re
import subprocess
from time import perf_counter

import numpy as np
import pandas as pd

from benchmark_scaling import make_dataset
from constraints import local_search
from main import create_next_generation, evaluate_population, generate_population
from opl.export_datasets import OPL, write_dat


SIZES = (334, 2_000, 8_000, 16_000, 32_000, 64_000, 128_000, 256_000)
STATUSES = {1: "Optimal", 11: "Time limit"}


def verify_allocation(matrix, data, *, balance=False):
    available = data["available"]
    weight = data["weight_capacity"]
    volume = data["volume_capacity"]
    if matrix.shape != (len(weight), len(available)) or not np.isfinite(matrix).all():
        raise ValueError("Invalid cargo allocation dimensions or values")
    shipped = matrix.sum(axis=0)
    if (matrix.min() < -1e-7 or np.any(shipped - available > 1e-6)
            or np.any(data["min_percentage"] * available - shipped > 1e-6)
            or np.any(matrix.sum(axis=1) - weight > 1e-5)
            or np.any(matrix @ data["volume_per_ton"] - volume > 1e-3)):
        raise ValueError("Allocation fails the cargo LP constraints")
    if balance:
        load_fractions = matrix.sum(axis=1) / weight
        if not np.allclose(load_fractions, load_fractions[0], rtol=0, atol=1e-7):
            raise ValueError("Allocation fails the aircraft balance constraints")
    return float(shipped @ data["profit"])


def greedy_quantities(capacity, available_in_order):
    """Fill a single weight capacity using the supplied cargo priority order."""
    used_before = np.cumsum(available_in_order) - available_in_order
    return np.clip(capacity - used_before, 0, available_in_order)


def reference_bound(data):
    """Relax compartment and volume limits, then check a packing of the bound's cargo totals."""
    started = perf_counter()
    available = data["available"]
    weight = data["weight_capacity"]
    shipped = data["min_percentage"] * available
    profit_order = np.argsort(-data["profit"], kind="stable")
    shipped[profit_order] += greedy_quantities(
        weight.sum() - shipped.sum(), (available - shipped)[profit_order],
    )
    upper_bound = float(shipped @ data["profit"])

    # Fill the middle compartment with the least bulky tonnes. Split the
    # remaining cargo between front and back in proportion to weight capacity.
    volume_order = np.argsort(data["volume_per_ton"], kind="stable")
    middle = np.empty_like(shipped)
    middle[volume_order] = greedy_quantities(weight[1], shipped[volume_order])
    rest = shipped - middle
    front = rest * (weight[0] / (weight[0] + weight[2]))
    matrix = np.array([front, middle, rest - front])
    try:
        feasible_profit = verify_allocation(matrix, data)
    except ValueError:
        matrix = None
    else:
        if not np.isclose(feasible_profit, upper_bound, rtol=0, atol=1e-4):
            raise RuntimeError("Feasible reference and relaxation objective differ")
    return upper_bound, matrix, perf_counter() - started


def timed_cplex(oplrun, case, data, limit, method=0, *, balance=False):
    instance = case / f"{case.name}.dat"
    if not instance.exists():
        write_dat(instance, case.name, data)
    started = perf_counter()
    balance_data = OPL / ("with-balance.dat" if balance else "without-balance.dat")
    solve = subprocess.run(
        [str(oplrun), "-D", f"benchmarkTimeLimit={limit:g}", "-D", f"benchmarkLpMethod={method}",
         str(OPL / "CargoLoading.mod"), str(instance), str(balance_data)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
    )
    process_wall = perf_counter() - started
    label = {0: "automatic", 1: "primal-simplex"}[method]
    log = case / f"cplex-{label}.log"
    log.write_text(solve.stdout, encoding="utf-8")
    match = re.search(rf"^TIMED,{case.name},(\d+),([^,]+),([^\n]+)$", solve.stdout, re.M)
    if solve.returncode or not match or int(match[1]) not in STATUSES:
        raise RuntimeError(f"Unexpected CPLEX result. See {log}")
    profit = None
    if match[3] != "NA":
        matrix = np.zeros((3, len(data["cargoes"])))
        for compartment, cargo, quantity in re.findall(r"^LOAD,(\d+),(\d+),([^\n]+)$", solve.stdout, re.M):
            matrix[int(compartment) - 1, int(cargo) - 1] = float(quantity)
        profit = verify_allocation(matrix, data, balance=balance)
        if not np.isclose(profit, float(match[3]), rtol=1e-9, atol=1e-4):
            raise RuntimeError(f"CPLEX reported a different objective from its allocation. See {log}")
        np.save(case / f"cplex-{label}-allocation.npy", matrix)
    return {
        "cplex_method": label, "cplex_status": STATUSES[int(match[1])],
        "cplex_status_code": int(match[1]), "cplex_profit": profit,
        "cplex_solver_wall_s": float(match[2]), "cplex_process_wall_s": process_wall,
    }


def measure_cplex(oplrun, output, sizes, limit):
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for count in sizes:
        case = output / f"N{count:06d}"
        case.mkdir()
        data = make_dataset(count)
        bound, exact, reference_wall = reference_bound(data)
        if exact is not None:
            np.save(case / "reference-allocation.npy", exact)
        row = {"cargoes": count, "variables": 3 * count, "constraints": 2 * count + 6,
               "limit_s": limit, "upper_bound": bound, "reference_exact": exact is not None,
               "reference_wall_s": reference_wall}
        print(f"{count:,} cargoes, {3 * count:,} variables", flush=True)
        result = timed_cplex(oplrun, case, data, limit)
        results.append({**row, **result})
        pd.DataFrame(results).to_csv(output / "cplex.csv", index=False)
        print(f"  CPLEX: {result['cplex_status']} in {result['cplex_solver_wall_s']:.3f}s, "
              f"feasible profit: {result['cplex_profit']}", flush=True)
        if result["cplex_status"] == "Time limit":
            primal = timed_cplex(oplrun, case, data, limit, method=1)
            results.append({**row, **primal})
            pd.DataFrame(results).to_csv(output / "cplex.csv", index=False)
            print(f"  Primal simplex: {primal['cplex_status']} in {primal['cplex_solver_wall_s']:.3f}s, "
                  f"feasible profit: {primal['cplex_profit']}", flush=True)
            break


def timed_ga(data, case, limit, population_size, generations, seed, greedy_start, *, patience=None):
    rng = np.random.default_rng(seed)
    started = perf_counter()
    deadline = started + limit
    # Leave time to evaluate the final children and improve the best allocation.
    evolution_deadline = deadline - min(2 if patience is None else 8, limit / 5)
    population = generate_population(
        data, rng, population_size, deadline=evolution_deadline, greedy_start=greedy_start,
    )
    best = None
    best_profit = -np.inf
    initial_profit = None
    history = []
    last_improvement = 0
    for generation in range(generations + 1):
        evaluations = evaluate_population(population, data)
        for member, evaluation in zip(population, evaluations):
            if evaluation["feasible"] and evaluation["profit"] > best_profit:
                if evaluation["profit"] - best_profit > 1e-6:
                    last_improvement = generation
                best = member.copy()
                best_profit = evaluation["profit"]
        if generation == 0 and best is not None:
            initial_profit = best_profit
        history.append({"generation": generation, "wall_s": perf_counter() - started,
                        "best_profit": best_profit if best is not None else None})
        if generation == generations:
            stop = "Generation limit"
            break
        if len(population) < 4 or perf_counter() >= evolution_deadline:
            stop = "Time budget"
            break
        if patience is not None and best is not None and generation - last_improvement >= patience:
            stop = "No improvement"
            break
        population = create_next_generation(population, evaluations, data, rng, deadline=evolution_deadline)

    if best is not None:
        best = local_search(best, data, rng, iterations=500, deadline=deadline)
    wall = perf_counter() - started
    profit = verify_allocation(best, data) if best is not None else None
    label = "greedy-start" if greedy_start else "random-start"
    if best is not None:
        np.save(case / f"ga-{label}-seed-{seed}-allocation.npy", best)
    history.append({"generation": "Local search", "wall_s": wall, "best_profit": profit})
    pd.DataFrame(history).to_csv(case / f"ga-{label}-seed-{seed}-history.csv", index=False)
    return {"ga_start": label, "ga_seed": seed, "ga_population": population_size,
            "ga_generations": generation, "ga_initial_profit": initial_profit, "ga_stop": stop,
            "ga_profit": profit, "ga_wall_s": wall}


def relative_gap(profit, upper_bound):
    if pd.isna(profit):
        return None
    return max(0.0, (upper_bound - profit) / upper_bound * 100)


def compare_ga(output, population_size, generations, seed):
    cases = pd.read_csv(output / "cplex.csv")
    results = []
    for count, cplex in cases.groupby("cargoes", sort=True):
        case = output / f"N{count:06d}"
        data = make_dataset(count)
        if cplex["cplex_profit"].isna().all():
            best_cplex = cplex.iloc[0]
        else:
            best_cplex = cplex.loc[cplex["cplex_profit"].idxmax()]
        bound = best_cplex["upper_bound"]
        starts = (True, False) if cplex["cplex_status"].eq("Time limit").any() else (True,)
        for greedy_start in starts:
            print(f"{count:,} cargoes | GA {'with greedy starting member' if greedy_start else 'random start'}",
                  flush=True)
            ga = timed_ga(data, case, best_cplex["limit_s"], population_size, generations, seed, greedy_start)
            if ga["ga_profit"] is not None and ga["ga_profit"] > bound + 1e-4:
                raise RuntimeError("Validated GA objective exceeds the reference upper bound")
            ga_gap = relative_gap(ga["ga_profit"], bound)
            results.append({**best_cplex.to_dict(), "cplex_gap_pct": relative_gap(best_cplex["cplex_profit"], bound),
                            **ga, "ga_gap_pct": ga_gap})
            pd.DataFrame(results).to_csv(output / "comparison.csv", index=False)
            print(f"  GA profit: {ga['ga_profit']}; gap: {ga_gap}%; "
                  f"wall: {ga['ga_wall_s']:.3f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--oplrun", type=Path)
    parser.add_argument("--sizes", type=int, nargs="+", default=SIZES)
    parser.add_argument("--limit", type=float, default=30)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--cplex-only", action="store_true")
    mode.add_argument("--ga-only", action="store_true")
    parser.add_argument("--population", type=int, default=8)
    parser.add_argument("--generations", type=int, default=200)
    parser.add_argument("--seed", type=int, default=123)
    args = parser.parse_args()
    if not np.isfinite(args.limit) or args.limit <= 0:
        parser.error("--limit must be a positive number of seconds")
    if list(args.sizes) != sorted(set(args.sizes)) or min(args.sizes) < 4:
        parser.error("--sizes must be strictly increasing integers of at least 4")
    if args.population < 4 or args.generations < 0 or args.seed < 0:
        parser.error("use at least four individuals and nonnegative generations and seed")
    output = args.output.resolve()
    if not args.ga_only:
        if args.oplrun is None:
            parser.error("supply the academic --oplrun executable for the CPLEX sweep")
        measure_cplex(args.oplrun.resolve(strict=True), output, args.sizes, args.limit)
    if not args.cplex_only:
        compare_ga(output, args.population, args.generations, args.seed)


if __name__ == "__main__":
    main()
