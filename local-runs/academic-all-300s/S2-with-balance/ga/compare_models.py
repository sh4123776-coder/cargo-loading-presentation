
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from datasets import DATASETS

# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

# GA WITHOUT BALANCE
WITHOUT_BALANCE_DIR = os.path.join(
    PROJECT_DIR, "results"
)

# GA WITH BALANCE
WITH_BALANCE_DIR = os.path.join(
    BASE_DIR, "results"
)

PLOTS_DIR = os.path.join(BASE_DIR, "plots")
OUTPUT_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(PLOTS_DIR, exist_ok=True)

DATASET_NAMES = ["S0", "S1", "S2", "S3", "S4", "S5"]

# CPLEX optimum obtained for S0
CPLEX_OPTIMUM = 11900.0


# ============================================================
# 2. CALCULATE PROFIT FROM BEST_SOLUTION.CSV
# ============================================================

def calculate_profit_from_solution(solution_file, dataset):

    if not os.path.isfile(solution_file):
        raise FileNotFoundError(solution_file)

    solution = pd.read_csv(
        solution_file,
        index_col=0
    )

    solution.columns = solution.columns.astype(str).str.strip()

    cargo_profits = DATASETS[dataset]["PROFIT"]

    # Ensure all values are numerical
    quantities = solution.apply(
        pd.to_numeric,
        errors="coerce"
    ).fillna(0)

    if quantities.shape[1] != len(cargo_profits):
        raise ValueError(
            f"Cargo number mismatch in {solution_file}"
        )

    profit = np.sum(
        quantities.to_numpy() * cargo_profits
    )

    return float(profit)


# ============================================================
# 3. LOAD GA WITHOUT BALANCE PROFITS
# ============================================================

def load_without_balance():

    profits = {}

    print("\n" + "=" * 60)
    print("GA WITHOUT BALANCE")
    print("=" * 60)

    for dataset in DATASET_NAMES:

        solution_file = os.path.join(
            WITHOUT_BALANCE_DIR,
            dataset,
            "best_solution.csv"
        )

        profit = calculate_profit_from_solution(
            solution_file,
            dataset
        )

        profits[dataset] = profit

        print(
            f"{dataset} | Profit = {profit:.4f} $"
        )

    return profits


# ============================================================
# 4. LOAD GA WITH BALANCE PROFITS
# ============================================================

def load_with_balance():

    profits = {}

    print("\n" + "=" * 60)
    print("GA WITH BALANCE")
    print("=" * 60)

    for dataset in DATASET_NAMES:

        result_file = os.path.join(
            WITH_BALANCE_DIR,
            f"{dataset}_results.csv"
        )

        if not os.path.isfile(result_file):
            raise FileNotFoundError(result_file)

        df = pd.read_csv(result_file)
        df.columns = df.columns.str.strip()

        profit_col = next(
            (
                col for col in df.columns
                if col.strip().lower() in [
                    "best profit",
                    "profit",
                    "best_profit"
                ]
            ),
            None
        )

        if profit_col is None:
            raise ValueError(
                f"Profit column not found in {result_file}. "
                f"Available columns: {df.columns.tolist()}"
            )

        values = pd.to_numeric(
            df[profit_col],
            errors="coerce"
        ).dropna()

        if values.empty:
            raise ValueError(
                f"No valid profit in {result_file}"
            )

        profit = float(values.max())

        profits[dataset] = profit

        print(
            f"{dataset} | Profit = {profit:.4f} $"
        )

    return profits


# ============================================================
# 5. LOAD BOTH MODELS
# ============================================================

print("\n" + "=" * 70)
print("       GENETIC ALGORITHM MODELS COMPARISON")
print("=" * 70)

without_balance = load_without_balance()
with_balance = load_with_balance()


# ============================================================
# 6. BUILD COMPARISON TABLE
# ============================================================

comparison = pd.DataFrame(index=DATASET_NAMES)

comparison["GA Without Balance"] = [
    without_balance[d] for d in DATASET_NAMES
]

comparison["GA With Balance"] = [
    with_balance[d] for d in DATASET_NAMES
]

comparison["CPLEX Reference"] = CPLEX_OPTIMUM

# Absolute gaps
comparison["Gap Without Balance"] = (
    CPLEX_OPTIMUM - comparison["GA Without Balance"]
)

comparison["Gap With Balance"] = (
    CPLEX_OPTIMUM - comparison["GA With Balance"]
)

# Percentage gaps
comparison["Gap Without Balance (%)"] = (
    comparison["Gap Without Balance"] /
    CPLEX_OPTIMUM * 100
)

comparison["Gap With Balance (%)"] = (
    comparison["Gap With Balance"] /
    CPLEX_OPTIMUM * 100
)

# Difference between GA models
comparison["Profit Difference"] = (
    comparison["GA With Balance"] -
    comparison["GA Without Balance"]
)


# ============================================================
# 7. SAVE COMPARISON RESULTS
# ============================================================

output_file = os.path.join(
    OUTPUT_DIR,
    "final_models_comparison.csv"
)

comparison.to_csv(
    output_file,
    index_label="Dataset"
)

print("\n" + "=" * 70)
print("FINAL COMPARISON TABLE")
print("=" * 70)

print(comparison.round(4).to_string())

print("\nCSV saved:", output_file)


# ============================================================
# 8. GRAPH COLORS
# ============================================================

COLOR_WITHOUT = "#2878B5"
COLOR_WITH = "#16A085"
COLOR_CPLEX = "#444444"

POINT_WITHOUT = "#F39C12"
POINT_WITH = "#E84393"
POINT_CPLEX = "#8E44AD"

x = np.arange(len(DATASET_NAMES))


# ============================================================
# 9. CREATE FIGURE
# ============================================================

fig, axes = plt.subplots(
    1, 2,
    figsize=(16, 6)
)

fig.suptitle(
    "Comparison of Genetic Algorithms with CPLEX Reference",
    fontsize=16,
    fontweight="bold"
)


# ============================================================
# GRAPH 1: PROFIT COMPARISON
# ============================================================

ax = axes[0]

ax.plot(
    x,
    comparison["GA Without Balance"],
    color=COLOR_WITHOUT,
    linewidth=2.5,
    label="GA Without Balance"
)

ax.scatter(
    x,
    comparison["GA Without Balance"],
    color=POINT_WITHOUT,
    edgecolor="black",
    s=90,
    zorder=3
)

ax.plot(
    x,
    comparison["GA With Balance"],
    color=COLOR_WITH,
    linewidth=2.5,
    label="GA With Balance"
)

ax.scatter(
    x,
    comparison["GA With Balance"],
    color=POINT_WITH,
    edgecolor="black",
    s=90,
    zorder=3
)

ax.axhline(
    y=CPLEX_OPTIMUM,
    color=COLOR_CPLEX,
    linestyle="--",
    linewidth=2,
    label="CPLEX S0 Reference ($11,900)"
)

ax.scatter(
    x,
    [CPLEX_OPTIMUM] * len(DATASET_NAMES),
    color=POINT_CPLEX,
    marker="D",
    edgecolor="black",
    s=65,
    zorder=4
)

ax.set_title(
    "Profit Comparison",
    fontsize=13,
    fontweight="bold"
)

ax.set_xlabel("Datasets")
ax.set_ylabel("Profit ($)")

ax.set_xticks(x)
ax.set_xticklabels(DATASET_NAMES)

ax.grid(
    True,
    linestyle="--",
    alpha=0.35
)

ax.legend(fontsize=8)


# ============================================================
# GRAPH 2: PROFIT GAP COMPARISON
# ============================================================

ax = axes[1]

width = 0.35

bars1 = ax.bar(
    x - width / 2,
    comparison["Gap Without Balance (%)"],
    width,
    color=COLOR_WITHOUT,
    edgecolor="black",
    label="GA Without Balance"
)

bars2 = ax.bar(
    x + width / 2,
    comparison["Gap With Balance (%)"],
    width,
    color=COLOR_WITH,
    edgecolor="black",
    label="GA With Balance"
)

ax.axhline(
    0,
    color="black",
    linewidth=0.8
)

ax.set_title(
    "Relative Profit Gap from CPLEX",
    fontsize=13,
    fontweight="bold"
)

ax.set_xlabel("Datasets")
ax.set_ylabel("Profit Gap (%)")

ax.set_xticks(x)
ax.set_xticklabels(DATASET_NAMES)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.35
)

ax.legend(fontsize=8)

# Add percentage labels
for bars in [bars1, bars2]:

    for bar in bars:

        height = bar.get_height()

        offset = 3 if height >= 0 else -12

        ax.annotate(
            f"{height:.2f}%",
            xy=(
                bar.get_x() + bar.get_width() / 2,
                height
            ),
            xytext=(0, offset),
            textcoords="offset points",
            ha="center",
            fontsize=8
        )


# ============================================================
# 10. SAVE FIGURES
# ============================================================

plt.tight_layout(
    rect=[0, 0, 1, 0.91]
)

final_plot = os.path.join(
    PLOTS_DIR,
    "FINAL_GA_MODELS_COMPARISON.png"
)

plt.savefig(
    final_plot,
    dpi=300,
    bbox_inches="tight"
)

# Separate profit graph
fig_profit, ax = plt.subplots(figsize=(10, 6))

ax.plot(
    x,
    comparison["GA Without Balance"],
    color=COLOR_WITHOUT,
    linewidth=2.5,
    marker="o",
    markersize=8,
    markerfacecolor=POINT_WITHOUT,
    markeredgecolor="black",
    label="GA Without Balance"
)

ax.plot(
    x,
    comparison["GA With Balance"],
    color=COLOR_WITH,
    linewidth=2.5,
    marker="s",
    markersize=8,
    markerfacecolor=POINT_WITH,
    markeredgecolor="black",
    label="GA With Balance"
)

ax.axhline(
    CPLEX_OPTIMUM,
    color=COLOR_CPLEX,
    linestyle="--",
    linewidth=2,
    label="CPLEX S0 Reference = $11,900"
)

ax.set_title(
    "Profit Comparison: GA Models vs CPLEX",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Datasets")
ax.set_ylabel("Profit ($)")

ax.set_xticks(x)
ax.set_xticklabels(DATASET_NAMES)

ax.grid(
    True,
    linestyle="--",
    alpha=0.35
)

ax.legend()

fig_profit.tight_layout()

profit_plot = os.path.join(
    PLOTS_DIR,
    "PROFIT_COMPARISON.png"
)

fig_profit.savefig(
    profit_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# ============================================================
# 11. FINAL MESSAGE
# ============================================================

print("\n" + "=" * 70)
print("COMPARISON COMPLETED SUCCESSFULLY")
print("=" * 70)

print("\nGenerated files:")
print("1.", output_file)
print("2.", final_plot)
print("3.", profit_plot)

print("\nCPLEX S0 reference:", CPLEX_OPTIMUM, "$")
print("Datasets compared:", ", ".join(DATASET_NAMES))
