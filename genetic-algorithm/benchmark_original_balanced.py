"""Run the repository's balanced GA unmodified on saved OPL manifests."""
import csv
import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from time import perf_counter

import numpy as np


BASE = Path(__file__).resolve().parent
ORIGINAL = BASE / "GA_with_balance"
OUTPUT = BASE.parent / "outputs" / "original-ga"


def read_manifest(path):
    source = path.read_text()
    dataset = {"name": path.stem}
    for key, field in {
        "W": "weightCapacity", "V": "volumeCapacity", "D": "available",
        "VOL": "volumePerTonne", "PROFIT": "profit",
    }.items():
        values = re.search(r"^" + field + r" = \[([^\]]+)\];", source, re.M)[1]
        dataset[key] = np.fromstring(values, sep=",")
    dataset["min_percentage"] = float(re.search(r"minimumFraction = ([^;]+);", source)[1])
    return dataset


def run(path, probe):
    data = read_manifest(path)
    n = len(data["D"])
    pct = round(data["min_percentage"] * 100)
    folder = OUTPUT / ("capacity-probes" if probe else "runs") / f"{n}-{pct}"
    folder.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ORIGINAL))
    import datasets
    # Bind this manifest before the original config derives its dimensions and sets its seed.
    datasets.DATASETS[path.stem] = data
    spec = importlib.util.spec_from_file_location("config", ORIGINAL / "config.py")
    config = importlib.util.module_from_spec(spec)
    sys.modules["config"] = config
    source = (ORIGINAL / "config.py").read_text(encoding="utf-8")
    source, count = re.subn(r'^SELECTED_DATASET = "[^"]+"', "SELECTED_DATASET = " + repr(path.stem), source, flags=re.M)
    assert count == 1
    exec(compile(source, str(ORIGINAL / "config.py"), "exec"), config.__dict__)
    import operators
    import main
    if probe:
        start = perf_counter()
        plan = operators.generate_feasible_chromosome()
        seconds = perf_counter() - start
        assert operators.is_feasible(plan)
        result = {"cargoes": n, "one_lp_elapsed_s": seconds, "complete_generations": 0}
        (folder / "probe.json").write_text(json.dumps(result, indent=2))
        print(result, flush=True)
        return
    main.RESULTS_DIR = str(folder)
    assert (config.POPULATION_SIZE, config.GENERATIONS, config.RANDOM_SEED) == (100, 200, 42)
    original_count = main.count_feasible_individuals
    generation_times = []
    def count_and_timestamp(population):
        count = original_count(population)
        generation_times.append(perf_counter() - start)
        return count
    main.count_feasible_individuals = count_and_timestamp
    start = perf_counter()
    result = main.run_genetic_algorithm()
    history = result["best_history"]
    assert len(history) == 200 and len(generation_times) == 202
    x = result["best_solution"]
    assert main.is_feasible(x) and np.isclose(x.sum(axis=0) @ data["PROFIT"], result["best_profit"], rtol=1e-12)
    with (folder / "generations.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("generation", "elapsed_s", "best_so_far_profit"))
        writer.writerows(zip(range(1, 201), generation_times[1:-1], history))
    row = dict(cargoes=n, minimum_pct=pct, generations=200, population=100, seed=42,
               profit=result["best_profit"], elapsed_s=result["wall_time"], cpu_s=result["cpu_time"],
               manifest=str(path.resolve()))
    temp = folder / "result.tmp"
    temp.write_text(json.dumps(row, indent=2))
    os.replace(temp, folder / "result.json")


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--probe" in sys.argv[2:])
