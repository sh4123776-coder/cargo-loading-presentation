
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# 1. CONFIGURATION
# ==========================================

RESULTS_DIR = "results"
PLOTS_DIR = "plots"

GA_FILE = os.path.join(
    RESULTS_DIR,
    "all_datasets_results.csv"
)

os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(PLOTS_DIR, exist_ok=True)

DATASETS = ["S0", "S1", "S2", "S3", "S4", "S5"]

CPLEX_OPTIMUM = 11900.0

# ==========================================
# 2. LOAD GA RESULTS
# ==========================================

print("\n==============================================")
print("       LOADING GENETIC ALGORITHM RESULTS")
print("==============================================")

if not os.path.exists(GA_FILE):
    raise FileNotFoundError(
        "all_datasets_results.csv not found. "
        "Run plot_results.py first."
    )

ga = pd.read_csv(GA_FILE)

if not {"Dataset", "Best Profit"}.issubset(ga.columns):
    raise ValueError(
        "CSV must contain Dataset and Best Profit columns."
    )

ga = ga[["Dataset", "Best Profit"]].copy()

ga.rename(
    columns={"Best Profit": "GA Profit"},
    inplace=True
)

# ==========================================
# 3. SELECT AND ORDER DATASETS
# ==========================================

comparison = ga[
    ga["Dataset"].isin(DATASETS)
].copy()

comparison["Dataset"] = pd.Categorical(
    comparison["Dataset"],
    categories=DATASETS,
    ordered=True
)

comparison = comparison.sort_values(
    "Dataset"
).reset_index(drop=True)

if len(comparison) != 6:
    raise ValueError(
        "The GA results file must contain all six datasets: "
        "S0, S1, S2, S3, S4 and S5."
    )

# ==========================================
# 4. ADD CPLEX REFERENCE
# ==========================================

comparison["CPLEX Profit"] = CPLEX_OPTIMUM

# ==========================================
# 5. CALCULATE PERFORMANCE INDICATORS
# ==========================================

comparison["Absolute Gap"] = (
    CPLEX_OPTIMUM - comparison["GA Profit"]
)

comparison["Relative Gap (%)"] = (
    comparison["Absolute Gap"] /
    CPLEX_OPTIMUM * 100
)

comparison["GA Performance (%)"] = (
    comparison["GA Profit"] /
    CPLEX_OPTIMUM * 100
)

# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

print("\n==============================================")
print("          GA WITH BALANCE vs CPLEX")
print("==============================================")

print(
    comparison.round(4).to_string(index=False)
)

# ==========================================
# 7. SAVE COMPARISON TABLE
# ==========================================

comparison.to_csv(
    os.path.join(
        RESULTS_DIR,
        "ga_cplex_comparison.csv"
    ),
    index=False
)

# ==========================================
# 8. PROFIT COMPARISON CURVE
# ==========================================

x = np.arange(len(DATASETS))

fig, ax = plt.subplots(figsize=(13, 7))

# GA curve
ax.plot(
    x,
    comparison["GA Profit"],
    color="#2563EB",
    linewidth=2.8,
    linestyle="-",
    label="Genetic Algorithm with Balance",
    zorder=2
)

# GA points
ax.scatter(
    x,
    comparison["GA Profit"],
    color="#F97316",
    edgecolors="white",
    linewidths=1.5,
    s=115,
    marker="o",
    label="GA Results",
    zorder=3
)

# CPLEX horizontal reference
ax.axhline(
    y=CPLEX_OPTIMUM,
    color="#16A34A",
    linestyle="--",
    linewidth=2.5,
    label="CPLEX Optimal Profit = $11,900",
    zorder=1
)

# CPLEX reference points
ax.scatter(
    x,
    [CPLEX_OPTIMUM] * len(DATASETS),
    color="#7C3AED",
    edgecolors="white",
    linewidths=1.5,
    s=105,
    marker="D",
    label="CPLEX Reference",
    zorder=4
)

# GA value annotations
for i in range(len(comparison)):

    ga_value = comparison.loc[i, "GA Profit"]

    ax.annotate(
        f"${ga_value:,.2f}",
        (i, ga_value),
        xytext=(0, 12),
        textcoords="offset points",
        ha="center",
        fontsize=9,
        color="#1D4ED8",
        fontweight="bold"
    )

# CPLEX annotation
ax.text(
    0.98,
    CPLEX_OPTIMUM,
    "  CPLEX = $11,900",
    transform=ax.get_yaxis_transform(),
    ha="right",
    va="bottom",
    fontsize=10,
    color="#15803D",
    fontweight="bold"
)

# Axis formatting
ax.set_xticks(x)
ax.set_xticklabels(DATASETS, fontsize=11)

ax.set_xlabel(
    "Datasets",
    fontsize=12,
    fontweight="bold"
)

ax.set_ylabel(
    "Profit ($)",
    fontsize=12,
    fontweight="bold"
)

ax.set_title(
    "Genetic Algorithm vs CPLEX Optimal Profit",
    fontsize=15,
    fontweight="bold",
    pad=18
)

# Grid
ax.grid(
    True,
    linestyle=":",
    linewidth=0.8,
    alpha=0.4
)

# Legend
ax.legend(
    loc="best",
    frameon=True,
    fontsize=10
)

plt.tight_layout()

plt.savefig(
    os.path.join(
        PLOTS_DIR,
        "GA_vs_CPLEX_All_Datasets.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.show()
plt.close()

# ==========================================
# 9. RELATIVE GAP COMPARISON
# ==========================================

fig, ax = plt.subplots(figsize=(11, 6))

bars = ax.bar(
    DATASETS,
    comparison["Relative Gap (%)"],
    width=0.55,
    color=[
        "#3B82F6",
        "#F97316",
        "#10B981",
        "#8B5CF6",
        "#EC4899",
        "#EAB308"
    ],
    edgecolor="#374151",
    linewidth=0.8
)

ax.set_xlabel(
    "Datasets",
    fontsize=12,
    fontweight="bold"
)

ax.set_ylabel(
    "Relative Gap (%)",
    fontsize=12,
    fontweight="bold"
)

ax.set_title(
    "Relative Gap Between GA and CPLEX Reference",
    fontsize=14,
    fontweight="bold",
    pad=15
)

ax.grid(
    axis="y",
    linestyle=":",
    alpha=0.4
)

for bar, value in zip(
    bars,
    comparison["Relative Gap (%)"]
):

    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{value:.2f}%",
        ha="center",
        va="bottom",
        fontsize=9,
        fontweight="bold"
    )

plt.tight_layout()

plt.savefig(
    os.path.join(
        PLOTS_DIR,
        "GA_CPLEX_Relative_Gap.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

plt.show()
plt.close()

# ==========================================
# 10. FINAL SUMMARY
# ==========================================

print("\n==============================================")
print("                FINAL SUMMARY")
print("==============================================")

print(f"CPLEX reference profit : ${CPLEX_OPTIMUM:,.2f}")

print(
    f"Average GA profit      : "
    f"${comparison['GA Profit'].mean():,.2f}"
)

print(
    f"Average GA performance : "
    f"{comparison['GA Performance (%)'].mean():.2f}%"
)

print(
    f"Average relative gap   : "
    f"{comparison['Relative Gap (%)'].mean():.2f}%"
)

print("\nGenerated files:")
print("----------------------------------------------")
print("results/ga_cplex_comparison.csv")
print("plots/GA_vs_CPLEX_All_Datasets.png")
print("plots/GA_CPLEX_Relative_Gap.png")

print("\nCOMPARISON COMPLETED SUCCESSFULLY.")
