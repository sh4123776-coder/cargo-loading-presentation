
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

OPTIMUM = 11900
NB_AFFICHEES = 30

history = pd.read_csv("results/generation_history.csv")
h = history[history["Generation"] <= NB_AFFICHEES]

plt.figure(figsize=(11, 6))

# Optimum CPLEX
plt.axhline(OPTIMUM, color="red", linestyle="--", linewidth=2,
            label="Optimum CPLEX (11900 $)")

# Meilleur profit de l'AG
plt.plot(h["Generation"], h["Best_Feasible_Profit"], color="blue",
         marker="o", markersize=5, linewidth=2, label="Meilleur profit AG")

# Profit moyen (si la colonne existe)
if "Mean_Profit" in h.columns:
    plt.plot(h["Generation"], h["Mean_Profit"], color="green",
             linewidth=2, label="Profit moyen de la population")

# Première génération qui atteint l'optimum
atteint = h[np.isclose(h["Best_Feasible_Profit"], OPTIMUM, atol=0.01)]
if not atteint.empty:
    g = int(atteint["Generation"].iloc[0])
    plt.scatter(g, OPTIMUM, s=180, color="orange", zorder=5,
                label=f"Optimum atteint (génération {g})")

plt.title("Convergence de l'algorithme génétique - sans équilibrage",
          fontsize=14)
plt.xlabel("Génération", fontsize=12)
plt.ylabel("Profit ($)", fontsize=12)
plt.xlim(-0.5, NB_AFFICHEES)
plt.ticklabel_format(axis="y", useOffset=False, style="plain")
plt.grid(True, linestyle="--", alpha=0.5)
plt.legend(loc="lower right")
plt.tight_layout()

os.makedirs("plots", exist_ok=True)
plt.savefig("plots/convergence_curve.png", dpi=300, bbox_inches="tight")
plt.show()