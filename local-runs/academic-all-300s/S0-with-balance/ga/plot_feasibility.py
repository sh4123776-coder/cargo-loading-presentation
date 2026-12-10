
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ==========================================
# CONFIGURATION
# ==========================================

RESULTS_DIR = "results"
PLOTS_DIR = "plots"

DATASETS = ["S0", "S1", "S2", "S3", "S4", "S5"]

os.makedirs(PLOTS_DIR, exist_ok=True)


# ==========================================
# 1. LOAD FEASIBILITY RESULTS
# ==========================================

print("\n======================================")
print("       LOADING FEASIBILITY DATA")
print("======================================")

all_data = []

for dataset in DATASETS:

    filepath = os.path.join(
        RESULTS_DIR,
        f"{dataset}_feasibility.csv"
    )

    if os.path.exists(filepath):

        df = pd.read_csv(filepath)
        all_data.append(df)

        print(f"{dataset}: loaded successfully")

    else:

        print(f"WARNING: {filepath} not found")


if not all_data:

    raise FileNotFoundError(
        "No feasibility CSV files found. Run main.py for each dataset first."
    )


results = pd.concat(
    all_data,
    ignore_index=True
)

results["Dataset"] = pd.Categorical(
    results["Dataset"],
    categories=DATASETS,
    ordered=True
)

results = results.sort_values("Dataset").reset_index(drop=True)


print("\nFEASIBILITY RESULTS")
print(results.to_string(index=False))


# ==========================================
# 2. FEASIBLE / INFEASIBLE POPULATION
# ==========================================

x = np.arange(len(results))

width = 0.35

plt.figure(figsize=(10, 6))

bars1 = plt.bar(
    x - width / 2,
    results["Feasible Individuals"],
    width,
    label="Feasible Individuals",
    edgecolor="black"
)

bars2 = plt.bar(
    x + width / 2,
    results["Infeasible Individuals"],
    width,
    label="Infeasible Individuals",
    edgecolor="black"
)

plt.xticks(
    x,
    results["Dataset"].astype(str),
    fontsize=10
)

plt.xlabel("Dataset", fontsize=12)

plt.ylabel("Number of Individuals", fontsize=12)

plt.title(
    "Population Feasibility Across Datasets",
    fontsize=14
)

plt.grid(
    axis="y",
    linestyle="--",
    alpha=0.4
)

plt.legend()


# Add values above bars
for bars in [bars1, bars2]:

    for bar in bars:

        height = bar.get_height()

        plt.text(
            bar.get_x() + bar.get_width() / 2,
            height,
            f"{int(height)}",
            ha="center",
            va="bottom",
            fontsize=9
        )


plt.tight_layout()

plt.savefig(
    os.path.join(
        PLOTS_DIR,
        "population_feasibility.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ==========================================
# 3. FEASIBILITY RATE COMPARISON
# ==========================================

plt.figure(figsize=(10, 6))

bars = plt.bar(
    x,
    results["Feasibility Rate (%)"],
    width=0.6,
    edgecolor="black"
)

plt.xticks(
    x,
    results["Dataset"].astype(str),
    fontsize=10
)

plt.xlabel("Dataset", fontsize=12)

plt.ylabel("Feasibility Rate (%)", fontsize=12)

plt.title(
    "Final Population Feasibility Rate",
    fontsize=14
)

plt.ylim(0, 110)

plt.grid(
    axis="y",
    linestyle="--",
    alpha=0.4
)

for bar, value in zip(
    bars,
    results["Feasibility Rate (%)"]
):

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{value:.2f}%",
        ha="center",
        va="bottom",
        fontsize=9
    )


plt.tight_layout()

plt.savefig(
    os.path.join(
        PLOTS_DIR,
        "feasibility_rate.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ==========================================
# 4. COMPLETION
# ==========================================

print("\n======================================")
print(" FEASIBILITY DIAGRAMS GENERATED")
print("======================================")

print("\nOutput folder:", PLOTS_DIR)
