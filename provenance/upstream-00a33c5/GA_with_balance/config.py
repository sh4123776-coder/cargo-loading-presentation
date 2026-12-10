
import os

import numpy as np
from datasets import DATASETS


# ==========================================
# SELECT DATASET
# ==========================================

SELECTED_DATASET = os.environ.get("GA_DATASET", "S0")


# ==========================================
# LOAD DATASET
# ==========================================

if SELECTED_DATASET not in DATASETS:
    raise ValueError(
        f"Unknown dataset: {SELECTED_DATASET}"
    )

DATASET = DATASETS[SELECTED_DATASET]

# Validate dataset structure
from datasets import validate_dataset
validate_dataset(DATASET)


# ==========================================
# PROBLEM DIMENSIONS
# ==========================================

NB_COMPARTMENTS = len(DATASET["W"])
NB_CARGOES = len(DATASET["D"])


# ==========================================
# AIRCRAFT PARAMETERS
# ==========================================

W = np.array(DATASET["W"], dtype=float)
V = np.array(DATASET["V"], dtype=float)


# ==========================================
# CARGO PARAMETERS
# ==========================================

D = np.array(DATASET["D"], dtype=float)
VOL = np.array(DATASET["VOL"], dtype=float)
PROFIT = np.array(DATASET["PROFIT"], dtype=float)

MIN_PERCENTAGE = DATASET["min_percentage"]
MIN_QUANTITY = MIN_PERCENTAGE * D


# ==========================================
# BALANCE PARAMETERS
# ==========================================

BALANCE_TOLERANCE = 1e-6
BALANCE_WEIGHTS = np.array(DATASET["balance_weights"], dtype=float)


# ==========================================
# GENETIC ALGORITHM PARAMETERS
# ==========================================

POPULATION_SIZE = 100
GENERATIONS = 200

CROSSOVER_RATE = 0.8
MUTATION_RATE = 0.1

TOURNAMENT_SIZE = 3
ELITISM_COUNT = 2


# ==========================================
# FITNESS PARAMETERS
# ==========================================

PENALTY = 1000000


# ==========================================
# RANDOM SEED
# ==========================================

RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)


# ==========================================
# OUTPUT DIRECTORIES
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
PLOTS_DIR = os.path.join(BASE_DIR, "plots")


# ==========================================
# DISPLAY CONFIGURATION
# ==========================================

def display_configuration():

    print("\n")
    print("=" * 65)
    print("          GENETIC ALGORITHM CONFIGURATION")
    print("=" * 65)

    print(f"\nSelected dataset       : {SELECTED_DATASET}")
    print(f"Dataset description    : {DATASET['name']}")

    print(f"\nNumber of compartments : {NB_COMPARTMENTS}")
    print(f"Number of cargoes      : {NB_CARGOES}")

    print("\n[AIRCRAFT CAPACITIES]")

    for k in range(NB_COMPARTMENTS):
        print(
            f"Compartment {k+1} | "
            f"Weight: {W[k]:.2f} tonnes | "
            f"Volume: {V[k]:.2f}"
        )

    print("\n[CARGO CHARACTERISTICS]")

    print(
        f"{'Cargo':<10}"
        f"{'Availability':<16}"
        f"{'Volume':<14}"
        f"{'Profit':<14}"
        f"{'Minimum':<12}"
    )

    for j in range(NB_CARGOES):
        print(
            f"C{j+1:<9}"
            f"{D[j]:<16.2f}"
            f"{VOL[j]:<14.2f}"
            f"{PROFIT[j]:<14.2f}"
            f"{MIN_QUANTITY[j]:<12.2f}"
        )

    print("\n[GA PARAMETERS]")

    print(f"Population size : {POPULATION_SIZE}")
    print(f"Generations     : {GENERATIONS}")
    print(f"Crossover rate  : {CROSSOVER_RATE}")
    print(f"Mutation rate   : {MUTATION_RATE}")
    print(f"Tournament size : {TOURNAMENT_SIZE}")
    print(f"Elitism count   : {ELITISM_COUNT}")

    print("\nConfiguration loaded successfully.")
    print("=" * 65)


if __name__ == "__main__":
    display_configuration()
