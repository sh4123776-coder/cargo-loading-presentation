
import numpy as np

from config import (
    PROFIT,
    NB_COMPARTMENTS,
    NB_CARGOES,
    PENALTY
)

from constraints import (
    is_feasible,
    constraint_violation
)


# ==========================================
# 1. CALCULATE TOTAL PROFIT
# ==========================================

def calculate_profit(chromosome):

    chromosome = np.asarray(chromosome, dtype=float)

    if chromosome.shape != (NB_COMPARTMENTS, NB_CARGOES):
        raise ValueError(
            "Invalid chromosome dimensions."
        )

    # Total quantity transported for each cargo
    cargo_quantities = np.sum(chromosome, axis=0)

    # Total profit
    total_profit = np.sum(
        cargo_quantities * PROFIT
    )

    return float(total_profit)


# ==========================================
# 2. FITNESS FUNCTION
# ==========================================

def fitness(chromosome):

    profit = calculate_profit(chromosome)

    if is_feasible(chromosome):
        return profit

    violation = constraint_violation(chromosome)

    return profit - PENALTY * violation


# ==========================================
# 3. EVALUATE POPULATION
# ==========================================

def evaluate_population(population):

    fitness_values = np.array(
        [
            fitness(individual)
            for individual in population
        ],
        dtype=float
    )

    return fitness_values


# ==========================================
# 4. DISPLAY FITNESS INFORMATION
# ==========================================

def display_fitness(chromosome):

    profit = calculate_profit(chromosome)

    feasible = is_feasible(chromosome)

    violation = constraint_violation(chromosome)

    print("\n")
    print("=" * 65)
    print("                 FITNESS EVALUATION")
    print("=" * 65)

    print(f"\nTotal profit       : {profit:.4f} $")
    print(f"Feasibility        : {feasible}")
    print(f"Constraint violation: {violation:.8f}")

    if feasible:
        print(f"Fitness value      : {profit:.4f}")
    else:
        print(
            f"Fitness value      : "
            f"{profit - PENALTY * violation:.4f}"
        )

    print("=" * 65)


# ==========================================
# 5. MAIN TEST
# ==========================================

if __name__ == "__main__":

    from config import (
        SELECTED_DATASET,
        display_configuration
    )

    display_configuration()

    # Test chromosome for S0
    # This is a known feasible reference solution.

    test_chromosome = np.zeros(
        (NB_COMPARTMENTS, NB_CARGOES)
    )

    if SELECTED_DATASET == "S0":

        test_chromosome = np.array([
            [0.0, 0.0, 10.0, 0.0],
            [5.4, 7.0, 0.0, 3.6],
            [0.0, 8.0, 0.0, 0.0]
        ])

        display_fitness(test_chromosome)

    else:

        print(
            "\nThe reference chromosome is only defined "
            "for S0. Use a feasible solution for the "
            "selected dataset to test its fitness."
        )
