
import pandas as pd
import matplotlib.pyplot as plt
import os

# ==========================================
# 1. LOAD EXPERIMENTAL RESULTS
# ==========================================

df = pd.read_csv("experiment_results.csv")

# Optimal solution obtained using CPLEX
cplex_optimal = 11900

# Create plots folder
os.makedirs("plots", exist_ok=True)

# ==========================================
# 2. COMPARISON GA VS CPLEX
# ==========================================

plt.figure(figsize=(11, 6))

# Genetic Algorithm results - BLUE
plt.plot(
    df["Dataset"],
    df["Best_Profit"],
    color="blue",
    marker="o",
    linewidth=2,
    markersize=8,
    label="Genetic Algorithm (GA)"
)

# CPLEX optimal solution - RED DASHED LINE
plt.axhline(
    y=cplex_optimal,
    color="red",
    linestyle="--",
    linewidth=2,
    label="CPLEX Optimal Solution ($11,900)"
)

# Display GA values above each point
for i, value in enumerate(df["Best_Profit"]):
    plt.annotate(
        f"${value:,.2f}",
        (i, value),
        textcoords="offset points",
        xytext=(0, 10),
        ha="center",
        fontsize=9
    )

# Graph title and labels
plt.title(
    "Comparison Between Genetic Algorithm and CPLEX",
    fontsize=14
)

plt.xlabel("Dataset", fontsize=12)
plt.ylabel("Profit ($)", fontsize=12)

# Grid and legend
plt.grid(True, linestyle="--", alpha=0.5)
plt.legend()

plt.tight_layout()

# ==========================================
# 3. SAVE GRAPH
# ==========================================

plt.savefig(
    "plots/GA_vs_CPLEX_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print("\nComparison graph generated successfully!")
print("Saved in: plots/GA_vs_CPLEX_comparison.png")
