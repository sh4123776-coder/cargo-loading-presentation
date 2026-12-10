
import os
import pandas as pd

from datasets import DATASETS, validate_dataset
from main import run_genetic_algorithm


# ==========================================
# 1. EXPERIMENT CONFIGURATION
# ==========================================

RESULTS_FOLDER = "results"

os.makedirs(RESULTS_FOLDER, exist_ok=True)

all_results = []


# ==========================================
# 2. RUN ALL DATASETS
# ==========================================

print("\n" + "=" * 60)
print("GENETIC ALGORITHM - EXPERIMENTS ON ALL DATASETS")
print("=" * 60)

for dataset_id, dataset in DATASETS.items():

    print("\n\n")
    print("#" * 60)
    print("STARTING DATASET:", dataset_id)
    print("#" * 60)

    # Validate dataset
    validate_dataset(dataset)

    # Run genetic algorithm
    result = run_genetic_algorithm(
        dataset=dataset,
        dataset_id=dataset_id,
        output_root=RESULTS_FOLDER,
        verbose=False
    )

    all_results.append(result)


# ==========================================
# 3. SAVE EXPERIMENT RESULTS
# ==========================================

results_df = pd.DataFrame(all_results)

results_df.to_csv(
    "experiment_results.csv",
    index=False
)


# ==========================================
# 4. DISPLAY COMPARATIVE RESULTS
# ==========================================

print("\n\n")
print("=" * 75)
print("FINAL COMPARISON OF ALL DATASETS")
print("=" * 75)

columns_to_display = [
    "Dataset",
    "Number_Cargoes",
    "Best_Profit",
    "Feasible",
    "CPU_Time",
    "Wall_Time"
]

print(
    results_df[columns_to_display].round(4).to_string(index=False)
)

print("\nExperiment results saved in experiment_results.csv")

print("\nAll datasets processed successfully.")
