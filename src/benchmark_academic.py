"""CPLEX runner and allocation checks used in the balanced stress tests."""
from pathlib import Path
import re
import subprocess
from time import perf_counter

import numpy as np

from opl.export_datasets import OPL, write_dat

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
