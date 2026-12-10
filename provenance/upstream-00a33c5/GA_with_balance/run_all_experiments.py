import os
import subprocess
import sys
from pathlib import Path

from datasets import DATASETS


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
PLOTS_DIR = BASE_DIR / "plots"


def _remove_previous_outputs():
    RESULTS_DIR.mkdir(exist_ok=True)
    PLOTS_DIR.mkdir(exist_ok=True)

    for path in RESULTS_DIR.iterdir():
        if path.is_file() and path.name != "cplex_results.csv":
            path.unlink()

    for path in PLOTS_DIR.iterdir():
        if path.is_file() and path.suffix.lower() == ".png":
            path.unlink()


def _run_script(script_name, environment):
    subprocess.run(
        [sys.executable, str(BASE_DIR / script_name)],
        cwd=BASE_DIR,
        env=environment,
        check=True,
    )


def run_all_scenarios():
    _remove_previous_outputs()

    for scenario in DATASETS:
        print(f"\n{'=' * 68}\nRunning balanced GA for {scenario}\n{'=' * 68}", flush=True)
        environment = os.environ.copy()
        environment["GA_DATASET"] = scenario
        subprocess.run(
            [
                sys.executable,
                str(BASE_DIR / "main.py"),
                "--scenario",
                scenario,
            ],
            cwd=BASE_DIR,
            env=environment,
            check=True,
        )

    environment = os.environ.copy()
    environment["GA_DATASET"] = "S0"
    _run_script("plot_results.py", environment)
    _run_script("compare_cplex.py", environment)

    print("\nAll S0-S6 balanced-GA scenarios and comparisons completed.")


if __name__ == "__main__":
    run_all_scenarios()
