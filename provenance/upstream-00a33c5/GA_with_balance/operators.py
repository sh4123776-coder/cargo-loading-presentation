
import numpy as np
from scipy.optimize import linprog

from config import (
    W, V, D, VOL, MIN_QUANTITY, BALANCE_WEIGHTS,
    NB_COMPARTMENTS, NB_CARGOES,
    POPULATION_SIZE, CROSSOVER_RATE,
    MUTATION_RATE, TOURNAMENT_SIZE,
    ELITISM_COUNT
)

from constraints import is_feasible
from fitness import fitness


# ==========================================
# 1. BUILD LINEAR CONSTRAINTS
# ==========================================

def build_linear_constraints():

    m = NB_COMPARTMENTS
    n = NB_CARGOES
    number_variables = m * n

    A_ub = []
    b_ub = []

    A_eq = []
    b_eq = []

    # Weight capacities
    for k in range(m):

        row = np.zeros(number_variables)
        row[k*n:(k+1)*n] = 1

        A_ub.append(row)
        b_ub.append(W[k])

    # Volume capacities
    for k in range(m):

        row = np.zeros(number_variables)
        row[k*n:(k+1)*n] = VOL

        A_ub.append(row)
        b_ub.append(V[k])

    # Cargo availability
    for j in range(n):

        row = np.zeros(number_variables)

        for k in range(m):
            row[k*n+j] = 1

        A_ub.append(row)
        b_ub.append(D[j])

    # Minimum cargo quantities
    for j in range(n):

        row = np.zeros(number_variables)

        for k in range(m):
            row[k*n+j] = -1

        A_ub.append(row)
        b_ub.append(-MIN_QUANTITY[j])

    # Balance constraints: load is proportional to the scenario coefficients.
    for k in range(1, m):

        row = np.zeros(number_variables)

        row[0:n] = -BALANCE_WEIGHTS[k]
        row[k*n:(k+1)*n] = BALANCE_WEIGHTS[0]

        A_eq.append(row)
        b_eq.append(0.0)

    return (
        np.array(A_ub),
        np.array(b_ub),
        np.array(A_eq),
        np.array(b_eq)
    )


def check_model_feasibility():

    A_ub, b_ub, A_eq, b_eq = build_linear_constraints()
    result = linprog(
        c=np.zeros(NB_COMPARTMENTS * NB_CARGOES),
        A_ub=A_ub,
        b_ub=b_ub,
        A_eq=A_eq,
        b_eq=b_eq,
        bounds=(0, None),
        method="highs"
    )

    if result.status == 2:
        return False, result.message
    if not result.success:
        raise RuntimeError(
            "Scenario feasibility check failed: " + result.message
        )
    return True, result.message


# ==========================================
# 2. GENERATE ONE FEASIBLE CHROMOSOME
# ==========================================

def generate_feasible_chromosome():

    A_ub, b_ub, A_eq, b_eq = build_linear_constraints()

    number_variables = NB_COMPARTMENTS * NB_CARGOES

    # Random objective to generate different feasible solutions
    objective = np.random.uniform(
        -1.0,
        1.0,
        number_variables
    )

    result = linprog(
        c=objective,
        A_ub=A_ub,
        b_ub=b_ub,
        A_eq=A_eq,
        b_eq=b_eq,
        bounds=(0, None),
        method="highs"
    )

    if not result.success:

        raise RuntimeError(
            "Unable to generate a feasible chromosome: "
            + result.message
        )

    chromosome = result.x.reshape(
        NB_COMPARTMENTS,
        NB_CARGOES
    )

    if not is_feasible(chromosome):

        raise RuntimeError(
            "The generated chromosome failed the feasibility check."
        )

    return chromosome


# ==========================================
# 3. INITIALIZE POPULATION
# ==========================================

def initialize_population():

    print("\nGenerating feasible initial population...")

    feasible_pool = []

    # First, generate one feasible solution
    base_solution = generate_feasible_chromosome()

    feasible_pool.append(base_solution)

    # Generate additional feasible solutions
    pool_size = max(20, POPULATION_SIZE // 2)

    for _ in range(pool_size - 1):

        try:

            individual = generate_feasible_chromosome()
            feasible_pool.append(individual)

        except RuntimeError:
            continue

    if not feasible_pool:

        raise RuntimeError(
            "Initial population generation failed."
        )

    # Build the population using convex combinations
    population = []

    for _ in range(POPULATION_SIZE):

        if len(feasible_pool) == 1:

            individual = feasible_pool[0].copy()

        else:

            indices = np.random.choice(
                len(feasible_pool),
                size=2,
                replace=False
            )

            parent1 = feasible_pool[indices[0]]
            parent2 = feasible_pool[indices[1]]

            alpha = np.random.uniform(0.0, 1.0)

            individual = (
                alpha * parent1
                + (1.0 - alpha) * parent2
            )

        if not is_feasible(individual):
            individual = base_solution.copy()

        population.append(individual)

    population = np.array(population, dtype=float)

    print("Initial population generated successfully.")

    return population


# ==========================================
# 4. TOURNAMENT SELECTION
# ==========================================

def select_parent(population, fitness_values):

    indices = np.random.choice(
        len(population),
        size=min(TOURNAMENT_SIZE, len(population)),
        replace=False
    )

    best_index = indices[
        np.argmax(fitness_values[indices])
    ]

    return population[best_index].copy()


# ==========================================
# 5. CROSSOVER
# ==========================================

def crossover(parent1, parent2):

    if np.random.random() > CROSSOVER_RATE:

        return parent1.copy(), parent2.copy()

    alpha = np.random.uniform(0.0, 1.0)

    child1 = (
        alpha * parent1
        + (1.0 - alpha) * parent2
    )

    child2 = (
        alpha * parent2
        + (1.0 - alpha) * parent1
    )

    return child1, child2


# ==========================================
# 6. MUTATION
# ==========================================

def mutate(chromosome):

    mutated = chromosome.copy()

    if np.random.random() > MUTATION_RATE:
        return mutated

    # Generate another feasible solution
    random_solution = generate_feasible_chromosome()

    # Blend the current chromosome with the new solution
    alpha = np.random.uniform(0.05, 0.25)

    candidate = (
        (1.0 - alpha) * mutated
        + alpha * random_solution
    )

    if is_feasible(candidate):
        return candidate

    return mutated


# ==========================================
# 7. POPULATION REPLACEMENT
# ==========================================

def replace_population(
    population,
    fitness_values,
    offspring
):

    elite_count = min(
        ELITISM_COUNT,
        POPULATION_SIZE
    )

    elite_indices = np.argsort(
        fitness_values
    )[-elite_count:]

    new_population = [
        population[i].copy()
        for i in elite_indices
    ]

    for individual in offspring:

        if len(new_population) >= POPULATION_SIZE:
            break

        if is_feasible(individual):
            new_population.append(individual.copy())

    # Fill remaining positions
    while len(new_population) < POPULATION_SIZE:

        new_population.append(
            generate_feasible_chromosome()
        )

    return np.array(new_population, dtype=float)


# ==========================================
# 8. COUNT FEASIBLE INDIVIDUALS
# ==========================================

def count_feasible_individuals(population):

    return sum(
        is_feasible(individual)
        for individual in population
    )


# ==========================================
# 9. EVALUATE POPULATION
# ==========================================

def evaluate_population(population):

    return np.array(
        [
            fitness(individual)
            for individual in population
        ],
        dtype=float
    )


# ==========================================
# 10. MAIN TEST
# ==========================================

if __name__ == "__main__":

    from config import (
        SELECTED_DATASET,
        NB_COMPARTMENTS,
        NB_CARGOES
    )

    print("\n")
    print("=" * 65)
    print("             GENETIC OPERATORS TEST")
    print("=" * 65)

    print("\nSelected dataset:", SELECTED_DATASET)

    # Initial population
    population = initialize_population()

    # Evaluate population
    fitness_values = evaluate_population(population)

    feasible_count = count_feasible_individuals(population)

    print("\n[INITIAL POPULATION]")

    print("Population size:", len(population))

    print(
        "Chromosome shape:",
        population.shape
    )

    print(
        "Expected chromosome shape:",
        (NB_COMPARTMENTS, NB_CARGOES)
    )

    print("Feasible individuals:", feasible_count)

    print(
        "Infeasible individuals:",
        len(population) - feasible_count
    )

    print("\n[FITNESS STATISTICS]")

    print(f"Best fitness: {np.max(fitness_values):.4f}")
    print(f"Worst fitness: {np.min(fitness_values):.4f}")
    print(f"Average fitness: {np.mean(fitness_values):.4f}")

    print("\n[PARENT SELECTION]")

    parent1 = select_parent(population, fitness_values)
    parent2 = select_parent(population, fitness_values)

    print("Parent 1 shape:", parent1.shape)
    print("Parent 2 shape:", parent2.shape)

    print("\n[CROSSOVER]")

    child1, child2 = crossover(parent1, parent2)

    print("Child 1 feasible:", is_feasible(child1))
    print("Child 2 feasible:", is_feasible(child2))

    print("\n[MUTATION]")

    mutated = mutate(child1)

    print("Mutated chromosome feasible:", is_feasible(mutated))

    print("\n[POPULATION REPLACEMENT]")

    new_population = replace_population(
        population,
        fitness_values,
        [child1, child2, mutated]
    )

    print("New population shape:", new_population.shape)

    print(
        "New feasible individuals:",
        count_feasible_individuals(new_population)
    )

    print("\n[FINAL STATUS]")

    if count_feasible_individuals(new_population) == POPULATION_SIZE:
        print("ALL GENETIC OPERATORS WORK CORRECTLY.")
    else:
        print("SOME INDIVIDUALS ARE INFEASIBLE.")

    print("=" * 65)

