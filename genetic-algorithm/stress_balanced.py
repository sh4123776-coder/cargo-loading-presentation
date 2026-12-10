"""Sequential balanced stress sweep. Resume only from completed case records."""
import csv
import filecmp
import json
import shutil
from pathlib import Path
from time import perf_counter
from html import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from benchmark_academic import timed_cplex, verify_allocation, greedy_quantities, reference_bound
from benchmark_scaling import make_dataset
from opl.export_datasets import write_dat

ROOT = Path(__file__).resolve().parents[1] / "outputs" / "balanced-200gen"
OPLRUN = Path("C:/Program Files/IBM/ILOG/CPLEX_Studio222/opl/bin/x64_win64/oplrun.exe")
CPLEX_LIMIT = 900
GA_GENERATIONS = 200
POPULATION = 8
GA_SEED = 123
DATA_SEED = 20261208


def balanced_ga(case, data, *, population_size=POPULATION, seed=GA_SEED):
    started = perf_counter()
    rng = np.random.default_rng(seed)
    weights = data["weight_capacity"]
    proportions = weights / weights.sum()
    offered = data["available"]
    minimum = offered * data["min_percentage"]
    volumes = data["volume_per_ton"]
    earnings = data["profit"]
    remaining_weight = weights.sum() - minimum.sum()
    # A proportional split satisfies balance for any chosen cargo totals.
    volume_limit = np.min(data["volume_capacity"] / proportions)
    remaining_volume = volume_limit - minimum @ volumes
    history = []
    generation_history = []
    best = None
    best_profit = -np.inf

    def observe(plan, phase, generation):
        nonlocal best, best_profit
        profit = verify_allocation(plan, data, balance=True)
        elapsed = perf_counter() - started
        if profit > best_profit:
            best_profit = profit
            best = plan.copy()
            history.append((elapsed, profit, phase, generation))
        return profit

    def sample():
        # Randomized volume-adjusted profit priorities, then a balanced split.
        priority = earnings / (volumes / volumes.mean()) ** rng.uniform(0, 0.6)
        priority *= rng.uniform(.85, 1.15, len(offered))
        order = np.argsort(-priority, kind="stable")
        extra = (offered - minimum)[order]
        weight_fill = greedy_quantities(remaining_weight, extra)
        volume_fill = greedy_quantities(remaining_volume, extra * volumes[order]) / volumes[order]
        shipped = minimum.copy()
        shipped[order] += np.minimum(weight_fill, volume_fill)
        return proportions[:, None] * shipped

    population = []
    scores = []
    for _ in range(population_size):
        plan = sample()
        scores.append(observe(plan, "initialization", 0))
        population.append(plan)

    for generation in range(1, GA_GENERATIONS + 1):
        children = [best]
        values = [best_profit]
        while len(children) < population_size:
            def parent():
                ids = rng.choice(population_size, 3, replace=False)
                return population[max(ids, key=lambda i: scores[i])]
            left, right = parent(), parent()
            alpha = rng.random() if rng.random() < .8 else 1.0
            child = alpha * left + (1 - alpha) * right
            value = observe(child, "crossover", generation)
            if rng.random() < .2:
                immigrant = sample()
                observe(immigrant, "mutation donor", generation)
                beta = rng.uniform(.05, .25)
                child = (1 - beta) * child + beta * immigrant
                value = observe(child, "mutation", generation)
            children.append(child)
            values.append(value)
        population, scores = children, values
        generation_history.append((generation, perf_counter() - started, max(scores), best_profit))
    elapsed = perf_counter() - started
    verify_allocation(best, data, balance=True)
    np.save(case / "ga-allocation.npy", best)
    with (case / "improvements.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("elapsed_s", "profit", "phase", "generation"))
        writer.writerows(history)
    with (case / "generations.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("generation", "elapsed_s", "population_best_profit", "best_so_far_profit"))
        writer.writerows(generation_history)
    return dict(ga_profit=best_profit, ga_elapsed_s=elapsed, first_feasible_s=history[0][0],
                time_to_best_s=history[-1][0], improvements=len(history), ga_stop="200 generations completed",
                generations=generation)


def pictures(case, row):
    from playwright.sync_api import sync_playwright
    with (case / "cplex-automatic.log").open(encoding="utf8") as f:
        evidence = [line.strip() for line in f if line.startswith(
            ("Version identifier", "CPXPARAM_TimeLimit", "CPLEX status code:", "TIMED,", "main returns"))]
    status = row["cplex_status"]
    profit = row["cplex_profit"]
    objective = "No feasible profit reported" if profit is None else f"${profit:,.2f}"
    page_html = f"""<!doctype html><meta charset=utf-8><style>
    body{{background:#122936;color:#f1f6f6;margin:0;padding:45px;font:22px 'Segoe UI',sans-serif}}
    h1{{font-size:38px}} pre{{background:#09212b;padding:24px;font:19px/1.65 Consolas,monospace}}
    small{{color:#a7cfce}}</style><small>IBM ILOG CPLEX Optimization Studio Â· academic oplrun</small>
    <h1>{case.name} Â· {row['cargoes']:,} cargoes</h1>
    <p>Balanced aircraft Â· {row['variables']:,} continuous variables Â· 900-second solver limit</p>
    <h2>{status} Â· {objective}</h2>
    <p>Solver elapsed time: {row['cplex_solver_wall_s']:,.3f} seconds</p>
    <small>Recorded solver output Â· excerpt from cplex-automatic.log</small>
    <pre>{escape(chr(10).join(evidence))}</pre>"""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1140, "height": 600})
        page.set_content(page_html)
        page.screenshot(path=str(case / "cplex-result.png"), full_page=True)
        browser.close()
    with (case / "improvements.csv").open() as f:
        events = list(csv.DictReader(f))
    times = [float(r["elapsed_s"]) for r in events]
    profits = [float(r["profit"])/1e6 for r in events]
    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    ax.step(times+[row["ga_elapsed_s"]], profits+[profits[-1]], where="post", color="#14695e", label="GA best feasible profit")
    ax.scatter(times, profits, color="#14695e", s=23)
    if row["reference_profit"] is not None:
        ax.axhline(row["reference_profit"]/1e6, color="#a75422", linestyle="--", label=row["reference_method"])
    ax.set(xlim=(0, row["ga_elapsed_s"]*1.025), xlabel="Elapsed GA search time including initialization (seconds)",
           ylabel="Profit (million $)", title=f"{case.name} Â· {row['cargoes']:,} cargoes Â· balanced holds")
    ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    ax.legend(); ax.grid(alpha=.2); fig.savefig(case/"ga-progress.png", dpi=150); plt.close(fig)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = []
    i = 6
    while True:
        count = 1000 * 2**(i-6)
        case = ROOT / f"S{i}"
        case.mkdir(exist_ok=True)
        complete = case / "result.json"
        if complete.exists():
            row = json.loads(complete.read_text())
        else:
            data = make_dataset(count)
            with np.errstate(all="raise"):
                shares = data["weight_capacity"]/sum(data["weight_capacity"])
                witness = shares[:, None] * (data["min_percentage"]*data["available"])
                verify_allocation(witness, data, balance=True)
            write_dat(case/f"{case.name}.dat", case.name, data)
            print(f"{case.name}: checking CPLEX evidence for {count:,} cargoes", flush=True)
            saved = case/"cplex.json"
            previous_case = ROOT.parent / "balanced-900s" / case.name
            if not saved.exists() and (previous_case / "cplex.json").exists():
                manifest = case / f"{case.name}.dat"
                previous_row = json.loads((previous_case / "result.json").read_text())
                if (previous_row["balance"] and previous_row["limit_s"] == CPLEX_LIMIT
                        and filecmp.cmp(manifest, previous_case / manifest.name, shallow=False)):
                    for source in previous_case.glob("cplex*"):
                        if source.name != saved.name:
                            shutil.copy2(source, case / source.name)
                    shutil.copy2(previous_case / saved.name, saved)
            if not saved.exists():
                cp = timed_cplex(OPLRUN, case, data, CPLEX_LIMIT, balance=True)
                saved.write_text(json.dumps(cp))
            cp = json.loads(saved.read_text())
            print(f"{case.name}: {cp['cplex_status']} after {cp['cplex_solver_wall_s']} s; running GA", flush=True)
            ga = balanced_ga(case,data)
            ref, label = cp["cplex_profit"], "CPLEX optimum"
            if cp["cplex_status"] != "Optimal":
                ref, label = None, "No exact reference"
                bound, allocation, _ = reference_bound(data)
                if allocation is not None:
                    verify_allocation(allocation, data, balance=True)
                    ref,label = bound,"Independently certified optimum"
                    np.save(case/"reference-allocation.npy", allocation)
            row = dict(case=case.name, cargoes=count, variables=3*count, constraints=2*count+8,
                       balance=True, data_seed=DATA_SEED, ga_seed=GA_SEED, cplex_limit_s=CPLEX_LIMIT, ga_generation_limit=GA_GENERATIONS, **cp, **ga,
                       reference_profit=ref, reference_method=label,
                       ga_gap_pct=None if ref is None else 100*(ref-ga["ga_profit"])/ref)
            pictures(case,row)
            complete.write_text(json.dumps(row,indent=2))
        rows.append(row)
        with (ROOT/"comparison.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader();w.writerows(rows)
        if row["cplex_status"] == "Time limit" or count == 512_000:
            break
        i += 1

if __name__ == "__main__":
    main()
