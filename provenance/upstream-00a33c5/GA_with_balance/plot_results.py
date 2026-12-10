import os

import pandas as pd

from datasets import DATASETS
from config import RESULTS_DIR


def build_results_table():
    rows = []
    for scenario in DATASETS:
        result_path = os.path.join(RESULTS_DIR, f"{scenario}_results.csv")
        if not os.path.isfile(result_path):
            raise FileNotFoundError(
                f"Missing GA output for {scenario}: {result_path}"
            )
        scenario_results = pd.read_csv(result_path)
        if len(scenario_results) != 1:
            raise ValueError(f"{result_path} must contain exactly one result row.")
        rows.append(scenario_results.iloc[0])

    results = pd.DataFrame(rows).reset_index(drop=True)
    if results["Dataset"].tolist() != list(DATASETS):
        raise ValueError("GA result rows are missing or incorrectly ordered.")

    output_path = os.path.join(RESULTS_DIR, "all_scenarios_results.csv")
    results.to_csv(output_path, index=False)
    print(f"Combined S0-S6 results saved: {output_path}")
    print(results.to_string(index=False))
    return results


if __name__ == "__main__":
    build_results_table()
