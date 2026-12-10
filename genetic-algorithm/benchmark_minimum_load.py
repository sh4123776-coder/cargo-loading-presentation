"""Compare minimum shipment fractions on the existing balanced stress manifests."""
import csv
import json
from pathlib import Path

import numpy as np

from stress_balanced import ROOT, OPLRUN, CPLEX_LIMIT, balanced_ga, make_dataset, timed_cplex, verify_allocation, write_dat

OUTPUT = ROOT.parent / "minimum-load-sweep"
PERCENTAGES = (0, 15, 30, 45)


def run():
    OUTPUT.mkdir(exist_ok=True)
    rows = []
    for index in range(6, 13):
        key = f"S{index}"
        original = ROOT / key
        n = 1000 * 2 ** (index - 6)
        manifest = make_dataset(n)
        original_text = (original / f"{key}.dat").read_text(encoding="utf8")
        for percentage in PERCENTAGES:
            case = OUTPUT / f"minimum-{percentage:02}" / key
            case.mkdir(parents=True, exist_ok=True)
            data = dict(manifest, min_percentage=percentage / 100)
            target = case / f"{key}.dat"
            write_dat(target, key, data)
            assert target.read_text(encoding="utf8") == original_text.replace(
                "minimumFraction = 0.3;", f"minimumFraction = {percentage / 100:.15g};"
            )
            if percentage == 30:
                cp = json.loads((original / "cplex.json").read_text())
                history_dir = ROOT / "generation-replay" / key
                ga = json.loads((history_dir / "timing.json").read_text())
            else:
                cp_file = case / "cplex.json"
                if not cp_file.exists():
                    cp = timed_cplex(OPLRUN, case, data, CPLEX_LIMIT, balance=True)
                    cp_file.write_text(json.dumps(cp, indent=2))
                cp = json.loads(cp_file.read_text())
                history_dir = case
                ga_file = case / "ga.json"
                if not ga_file.exists():
                    ga_file.write_text(json.dumps(balanced_ga(case, data), indent=2))
                ga = json.loads(ga_file.read_text())
            with (history_dir / "generations.csv").open() as f:
                points = list(csv.DictReader(f))
            with (history_dir / "improvements.csv").open() as f:
                events = list(csv.DictReader(f))
            initial = max(float(e["profit"]) for e in events if int(e["generation"]) == 0)
            first = float(points[0]["best_so_far_profit"])
            best = ga["ga_profit"]
            opt = cp["cplex_profit"] if cp["cplex_status"] == "Optimal" else None
            assert [int(p["generation"]) for p in points] == list(range(1, 201))
            assert np.isclose(best, verify_allocation(np.load(history_dir/"ga-allocation.npy"), data, balance=True))
            assert all(float(a["best_so_far_profit"]) <= float(b["best_so_far_profit"]) for a,b in zip(points,points[1:]))
            assert opt is None or best <= opt + 0.1
            row = dict(case=key, cargoes=n, minimum_pct=percentage, generations=ga["generations"],
                       cplex_status=cp["cplex_status"], cplex_optimum=opt, cplex_s=cp["cplex_solver_wall_s"],
                       ga_initial_population=initial, ga_gen1=first, ga_gen200=best, ga_s=ga["ga_elapsed_s"],
                       gap_gen1_pct=100*(1-first/opt) if opt else None,
                       gap_gen200_pct=100*(1-best/opt) if opt else None,
                       distinct_profits_cents=len({round(float(e["profit"]),2) for e in events}),
                       history_dir=str(history_dir.relative_to(OUTPUT.parent)))
            rows.append(row)
            with (OUTPUT / "comparison.csv").open("w", newline="") as f:
                writer=csv.DictWriter(f, fieldnames=row.keys());writer.writeheader();writer.writerows(rows)
            print(key,percentage,cp["cplex_status"],row["gap_gen1_pct"],row["gap_gen200_pct"],flush=True)


if __name__ == "__main__":
    run()

