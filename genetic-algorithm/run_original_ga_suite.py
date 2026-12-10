"""Sequential, resumable replay of the presentation cases with the original GA."""
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
from ctypes import wintypes


REPO = Path(__file__).resolve().parent
OUT = REPO.parent / "outputs"
DEST = OUT / "original-ga"


def free_commit():
    class Memory(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
            (name, ctypes.c_ulonglong) for name in
            ("totalPhysical", "availablePhysical", "totalPage", "availablePage",
             "totalVirtual", "availableVirtual", "extended")]
    memory = Memory()
    memory.length = ctypes.sizeof(memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise ctypes.WinError()
    return memory.availablePage


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_progress(rows):
    tmp = DEST / "comparison.tmp"
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, DEST / "comparison.csv")


def main():
    DEST.mkdir(exist_ok=True)
    cases = {}
    for r in read_rows(OUT / "balanced-200gen/comparison.csv"):
        name = r["case"]
        cases[int(r["cargoes"]), 30] = (name, OUT / f"balanced-200gen/{name}/{name}.dat",
            r["cplex_status"], r["cplex_profit"], r["cplex_solver_wall_s"])
    for r in read_rows(OUT / "minimum-load-sweep/comparison.csv"):
        name = r["case"]
        pct = int(r["minimum_pct"])
        cases.setdefault((int(r["cargoes"]), pct), (name,
            OUT / f"minimum-load-sweep/minimum-{pct:02}/{name}/{name}.dat",
            r["cplex_status"], r["cplex_optimum"], r["cplex_s"]))
    rows = []
    for (n, pct), (name, path, status, opt, secs) in sorted(cases.items(), key=lambda item:
            (item[0] != (8000, 30) if "--prioritize-s9" in sys.argv else False,
             item[0][0], item[0][1] != 30, item[0][1])):
        # np.array(A_ub) coexists with the original list of dense rows.
        minimum_bytes = 2 * 8 * (2*n+6) * 3*n
        rows.append(dict(dataset=name, cargoes=n, minimum_pct=pct, cplex_status=status,
            cplex_profit=opt, cplex_elapsed_s=secs, ga_status="queued",
            ga_profit="", ga_elapsed_s="", ga_cpu_s="", generations="", gap_pct="",
            matrix_build_min_GB=round(minimum_bytes/1e9, 3), manifest=str(path)))
        if minimum_bytes > free_commit() and not (DEST / "runs" / f"{n}-{pct}" / "result.json").exists():
            rows[-1]["ga_status"] = "matrix exceeds available commit (preflight)"
    write_progress(rows)
    for r in rows:
        if r["ga_status"] != "queued":
            continue
        folder = DEST / "runs" / f"{r['cargoes']}-{r['minimum_pct']}"
        folder.mkdir(parents=True, exist_ok=True)
        result = folder / "result.json"
        if not result.exists():
            r["ga_status"] = "running"
            write_progress(rows)
            with (folder / "ga.log").open("w", encoding="utf-8") as log:
                proc = subprocess.run([sys.executable, "-u", str(REPO / "benchmark_original_balanced.py"),
                    r["manifest"]], stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            if proc.returncode or not result.exists():
                r["ga_status"] = "execution failed (see ga.log)"
                write_progress(rows)
                continue
        record = json.loads(result.read_text())
        assert record["generations"]==200 and record["population"]==100
        r.update(ga_status="completed", ga_profit=record["profit"], ga_elapsed_s=record["elapsed_s"],
            ga_cpu_s=record["cpu_s"], generations=200)
        if r["cplex_status"] == "Optimal":
            r["gap_pct"] = 100*(1-record["profit"]/float(r["cplex_profit"]))
        write_progress(rows)
        if (r["cargoes"], r["minimum_pct"]) == (8000, 30):
            saved = json.loads((OUT / "balanced-200gen/S9/result.json").read_text())
            comparison = [
                ("CPLEX", saved["cplex_profit"], saved["cplex_solver_wall_s"], 0, ""),
                ("Adapted GA", saved["ga_profit"], saved["ga_elapsed_s"], saved["ga_gap_pct"], saved["generations"]),
                ("Original GA", record["profit"], record["elapsed_s"], r["gap_pct"], record["generations"]),
            ]
            target = DEST / "S9-comparison.csv"
            tmp = target.with_suffix(".tmp")
            with tmp.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(("method", "profit", "elapsed_s", "gap_pct", "generations"))
                writer.writerows(comparison)
            os.replace(tmp, target)


if __name__ == "__main__":
    main()
