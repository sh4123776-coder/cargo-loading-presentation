
import pandas as pd
import matplotlib.pyplot as plt
import os

# ==========================================
# 1. CHARGEMENT DES RESULTATS EXPERIMENTAUX
# ==========================================

df = pd.read_csv("experiment_results.csv")

# Création du dossier des graphiques
os.makedirs("plots", exist_ok=True)

# Affichage des données
print("\nEXPERIMENTAL RESULTS")
print(df.to_string(index=False))


# ==========================================
# 2. GRAPHIQUE DE COMPARAISON DES PROFITS
# ==========================================

plt.figure(figsize=(10, 6))

plt.bar(df["Dataset"], df["Best_Profit"])

plt.title("Best Profit Comparison Between Datasets",
          fontsize=14)

plt.xlabel("Dataset", fontsize=12)
plt.ylabel("Best Profit ($)", fontsize=12)

plt.grid(axis="y", linestyle="--", alpha=0.5)

# Afficher les valeurs au-dessus des barres
for i, value in enumerate(df["Best_Profit"]):
    plt.text(i, value + 100, f"{value:.2f}",
             ha="center", fontsize=10)

plt.tight_layout()

plt.savefig("plots/profit_comparison.png", dpi=300)

plt.show()


# ==========================================
# 3. GRAPHIQUE DE COMPARAISON DES TEMPS CPU
# ==========================================

plt.figure(figsize=(10, 6))

plt.bar(df["Dataset"], df["CPU_Time"])

plt.title("CPU Time Comparison Between Datasets",
          fontsize=14)

plt.xlabel("Dataset", fontsize=12)
plt.ylabel("CPU Time (seconds)", fontsize=12)

plt.grid(axis="y", linestyle="--", alpha=0.5)

# Afficher les valeurs au-dessus des barres
for i, value in enumerate(df["CPU_Time"]):
    plt.text(i, value + 0.08, f"{value:.4f}",
             ha="center", fontsize=10)

plt.tight_layout()

plt.savefig("plots/cpu_time_comparison.png", dpi=300)

plt.show()


# ==========================================
# 4. GRAPHIQUE DU TEMPS REEL (WALL TIME)
# ==========================================

plt.figure(figsize=(10, 6))

plt.bar(df["Dataset"], df["Wall_Time"])

plt.title("Wall Time Comparison Between Datasets",
          fontsize=14)

plt.xlabel("Dataset", fontsize=12)
plt.ylabel("Wall Time (seconds)", fontsize=12)

plt.grid(axis="y", linestyle="--", alpha=0.5)

for i, value in enumerate(df["Wall_Time"]):
    plt.text(i, value + 0.08, f"{value:.4f}",
             ha="center", fontsize=10)

plt.tight_layout()

plt.savefig("plots/wall_time_comparison.png", dpi=300)

plt.show()


# ==========================================
# 5. GRAPHIQUE DU NOMBRE DE CARGAISONS
# ==========================================

plt.figure(figsize=(10, 6))

plt.bar(df["Dataset"], df["Number_Cargoes"])

plt.title("Number of Cargo Types in Each Dataset",
          fontsize=14)

plt.xlabel("Dataset", fontsize=12)
plt.ylabel("Number of Cargo Types", fontsize=12)

plt.grid(axis="y", linestyle="--", alpha=0.5)

for i, value in enumerate(df["Number_Cargoes"]):
    plt.text(i, value + 0.1, str(value),
             ha="center", fontsize=10)

plt.tight_layout()

plt.savefig("plots/number_of_cargoes.png", dpi=300)

plt.show()


print("\nAll graphs generated successfully!")
print("Graphs saved in the 'plots' folder.")
