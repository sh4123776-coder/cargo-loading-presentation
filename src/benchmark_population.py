"""Compare population sizes within the adapted balanced GA."""
import csv
import json
from statistics import median
from time import process_time

from stress_balanced import ROOT, balanced_ga, make_dataset, write_dat

OUT = ROOT.parent / "ga-population-sweep"
SIZES = {"S6": 1000, "S9": 8000, "S12": 64000}
POPULATIONS = (8, 16, 32)
SEEDS = (123, 124, 125)


def main():
    OUT.mkdir(exist_ok=True)
    runs = []
    summary = []
    for case, count in SIZES.items():
        source = ROOT / case
        reference = json.loads((source / "result.json").read_text())
        assert reference["cplex_status"] == "Optimal"
        optimum = reference["cplex_profit"]
        data = make_dataset(count)
        folder = OUT / case
        folder.mkdir(exist_ok=True)
        manifest = folder / (case + ".dat")
        write_dat(manifest, case, data)
        assert manifest.read_bytes() == (source / manifest.name).read_bytes()
        for seed in SEEDS:
            for population in POPULATIONS:
                trial = folder / f"plans-{population}-seed-{seed}"
                trial.mkdir(exist_ok=True)
                cpu_start = process_time()
                result = balanced_ga(trial, data, population_size=population, seed=seed)
                cpu_seconds = process_time() - cpu_start
                assert result["generations"] == 200 and result["ga_profit"] <= optimum + .01
                if seed == 123 and population == 8:
                    assert abs(result["ga_profit"] - reference["ga_profit"]) < .01
                run = dict(dataset=case, cargoes=count, plans=population, seed=seed,
                           profit=result["ga_profit"], elapsed_s=result["ga_elapsed_s"],
                           cpu_s=cpu_seconds, gap_pct=100*(1-result["ga_profit"]/optimum))
                runs.append(run)
                print(run, flush=True)
        for population in POPULATIONS:
            group = [r for r in runs if r["dataset"] == case and r["plans"] == population]
            summary.append(dict(dataset=case, cargoes=count, plans=population, cplex_profit=optimum,
                                **{key: median(r[key] for r in group) for key in ("profit", "elapsed_s", "cpu_s", "gap_pct")}))
    for name, rows in (("runs", runs), ("comparison", summary)):
        with (OUT / (name + ".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

if __name__ == "__main__":
    main()
