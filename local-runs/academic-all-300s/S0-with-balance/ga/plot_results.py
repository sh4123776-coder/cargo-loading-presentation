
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
# 1. LOAD RESULTS
# ==========================================

print("\n======================================")
print("     LOADING EXPERIMENTAL RESULTS")
print("======================================")

all_results = []

for dataset in DATASETS:

    filepath = os.path.join(
        RESULTS_DIR,
        f"{dataset}_results.csv"
    )

    if os.path.exists(filepath):

        df = pd.read_csv(filepath)
        all_results.append(df)

        print(f"{dataset}: loaded successfully")

    else:
        print(f"WARNING: {filepath} not found")


if not all_results:
    raise FileNotFoundError(
        "No results CSV files found."
    )


results = pd.concat(
    all_results,
    ignore_index=True
)

# Keep datasets in the correct order
results["Dataset"] = pd.Categorical(
    results["Dataset"],
    categories=DATASETS,
    ordered=True
)

results = results.sort_values("Dataset").reset_index(drop=True)

# Save combined results
results.to_csv(
    os.path.join(
        RESULTS_DIR,
        "all_datasets_results.csv"
    ),
    index=False
)

print("\nCOMBINED EXPERIMENTAL RESULTS")
print(results.to_string(index=False))


# ==========================================
# 2. GENERAL PLOT FUNCTION
# ==========================================

def create_bar_chart(
    values,
    labels,
    title,
    ylabel,
    filename,
    reference=None,
    decimals=2
):

    x = np.arange(len(labels))

    plt.figure(figsize=(10, 6))

    bars = plt.bar(
        x,
        values,
        width=0.6,
        edgecolor="black"
    )

    plt.xticks(x, labels, fontsize=10)

    plt.xlabel("Dataset", fontsize=12)

    plt.ylabel(ylabel, fontsize=12)

    plt.title(title, fontsize=14)

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.4
    )

    # Values above bars
    for bar, value in zip(bars, values):

        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:,.{decimals}f}",
            ha="center",
            va="bottom",
            fontsize=9
        )

    # Optional reference line
    if reference is not None:

        plt.axhline(
            y=reference,
            linestyle=":",
            linewidth=2,
            label=f"CPLEX optimum = ${reference:,.0f}"
        )

        plt.legend()

    plt.tight_layout()

    output_path = os.path.join(
        PLOTS_DIR,
        filename
    )

    plt.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    plt.close()

    print(f"Diagram saved: {output_path}")


# ==========================================
# 3. PROFIT COMPARISON
# ==========================================

create_bar_chart(
    values=results["Best Profit"].to_numpy(),
    labels=results["Dataset"].astype(str).to_list(),
    title="Best Profit Comparison Across Datasets",
    ylabel="Best Profit ($)",
    filename="comparison_profit.png",
    reference=11900 if "S0" in results["Dataset"].astype(str).values else None,
    decimals=2
)


# ==========================================
# 4. CPU TIME COMPARISON
# ==========================================

if "CPU Time" in results.columns:

    create_bar_chart(
        values=results["CPU Time"].to_numpy(),
        labels=results["Dataset"].astype(str).to_list(),
        title="CPU Time Comparison Across Datasets",
        ylabel="CPU Time (seconds)",
        filename="comparison_cpu_time.png",
        decimals=4
    )

else:

    print("CPU Time column not found.")


# ==========================================
# 5. WALL TIME COMPARISON
# ==========================================

if "Wall Time" in results.columns:

    create_bar_chart(
        values=results["Wall Time"].to_numpy(),
        labels=results["Dataset"].astype(str).to_list(),
        title="Wall Time Comparison Across Datasets",
        ylabel="Wall Time (seconds)",
        filename="comparison_wall_time.png",
        decimals=4
    )

else:

    print("WARNING: Wall Time column not found in CSV.")


# ==========================================
# 6. NUMBER OF CARGOES
# ==========================================

if "Number of Cargoes" in results.columns:

    create_bar_chart(
        values=results["Number of Cargoes"].to_numpy(),
        labels=results["Dataset"].astype(str).to_list(),
        title="Number of Cargoes Across Datasets",
        ylabel="Number of Cargoes",
        filename="comparison_number_cargoes.png",
        decimals=0
    )

else:

    print("Number of Cargoes column not found.")


# ==========================================
# 7. COMPLETION
# ==========================================

print("\n======================================")
print(" ALL COMPARISON DIAGRAMS GENERATED")
print("======================================")

print("\nOutput folder:", PLOTS_DIR)
