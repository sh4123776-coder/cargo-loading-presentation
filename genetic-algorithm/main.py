
import numpy as np
import pandas as pd
import os
import time

from config import (
    POPULATION_SIZE,
    NUMBER_GENERATIONS,
    CROSSOVER_RATE,
    MUTATION_RATE,
    ELITISM_COUNT,
    RANDOM_SEED
)

from fitness import evaluate_individual

from operators import (
    tournament_selection,
    arithmetic_crossover,
    mutation
)

from constraints import (
    repair_individual,
    local_search
)


# =====================================================
# 1. INITIALIZATION
# =====================================================

def generate_individual(dataset, rng):

    nb_compartments = len(dataset["weight_capacity"])
    nb_cargoes = len(dataset["available"])

    individual = rng.random(
        (nb_compartments, nb_cargoes)
    ) * np.minimum(
        dataset["weight_capacity"][:, None],
        dataset["available"][None, :]
    )

    return repair_individual(
        individual,
        dataset,
        rng
    )


def generate_population(dataset, rng, population_size=POPULATION_SIZE, *, deadline=None, greedy_start=False):

    population = []
    if greedy_start:
        shape = (len(dataset["compartments"]), len(dataset["cargoes"]))
        population.append(repair_individual(np.zeros(shape), dataset, rng))

    for _ in range(len(population), population_size):
        if population and deadline is not None and time.perf_counter() >= deadline:
            break

        population.append(
            generate_individual(dataset, rng)
        )

    return np.array(population)


# =====================================================
# 2. EVALUATE POPULATION
# =====================================================

def evaluate_population(population, dataset):

    evaluations = []

    for individual in population:

        result = evaluate_individual(
            individual,
            dataset
        )

        evaluations.append(result)

    return evaluations


# =====================================================
# 3. DISPLAY FUNCTION
# =====================================================

def show(title, individual, cargoes):

    print(title)

    print(
        pd.DataFrame(
            individual,
            columns=cargoes
        ).round(2)
    )


# =====================================================
# 4. CREATE NEXT GENERATION
# =====================================================

def create_next_generation(
    population,
    evaluations,
    dataset,
    rng,
    verbose=False,
    *,
    deadline=None,
):

    fitness_values = np.array([
        result["fitness"] for result in evaluations
    ])

    sorted_indices = np.argsort(fitness_values)[::-1]

    new_population = []

    # Elitism
    population_size = len(population)
    elite_count = min(ELITISM_COUNT, population_size)

    for i in range(elite_count):

        elite = population[sorted_indices[i]].copy()

        new_population.append(elite)

    if verbose:

        print("\n[Step 3] Elitism:", elite_count)

    first = verbose

    # Generate children
    while len(new_population) < population_size:
        if deadline is not None and time.perf_counter() >= deadline:
            break

        parent1_index = tournament_selection(
            population,
            fitness_values,
            tournament_size=3,
            rng=rng
        )

        parent2_index = tournament_selection(
            population,
            fitness_values,
            tournament_size=3,
            rng=rng
        )

        while parent2_index == parent1_index:

            parent2_index = tournament_selection(
                population,
                fitness_values,
                tournament_size=3,
                rng=rng
            )

        parent1 = population[parent1_index]
        parent2 = population[parent2_index]

        if first:

            print("\n[Step 4] Parent selection")

            show("Parent 1", parent1, dataset["cargoes"])
            show("Parent 2", parent2, dataset["cargoes"])

        # Crossover
        crossed = rng.random() < CROSSOVER_RATE

        if crossed:

            child1, child2 = arithmetic_crossover(
                parent1,
                parent2,
                rng
            )

        else:

            child1 = parent1.copy()
            child2 = parent2.copy()

        if first:

            print("\n[Step 5] Crossover:",
                  "Applied" if crossed else "Not applied")

        # Mutation and repair
        child1 = mutation(
            child1,
            dataset,
            mutation_rate=MUTATION_RATE,
            rng=rng
        )

        child2 = mutation(
            child2,
            dataset,
            mutation_rate=MUTATION_RATE,
            rng=rng
        )

        if first:

            print("\n[Step 6] Mutation and repair")

            show("Child 1", child1, dataset["cargoes"])
            show("Child 2", child2, dataset["cargoes"])

            first = False

        new_population.append(child1)

        if len(new_population) < population_size:

            new_population.append(child2)

    return np.array(new_population)


# =====================================================
# 5. RUN GENETIC ALGORITHM FOR ONE DATASET
# =====================================================

def run_genetic_algorithm(
    dataset,
    dataset_id="S0",
    output_root="results",
    verbose=False,
    *,
    population_size=POPULATION_SIZE,
    generations=NUMBER_GENERATIONS,
    seed=None,
):
    if population_size < 4 or generations < 0:
        raise ValueError("Use at least four individuals and a nonnegative generation count.")

    print("\n" + "=" * 55)
    print("GENETIC ALGORITHM:", dataset_id)
    print(dataset["name"])
    print("=" * 55)

    # Reproducible random generator for each dataset
    if seed is None:
        seed = RANDOM_SEED + sum(ord(c) for c in dataset_id)

    rng = np.random.default_rng(seed)

    # Create output directory
    output_dir = os.path.join(output_root, dataset_id)

    os.makedirs(output_dir, exist_ok=True)

    # Start timers
    cpu_start = time.process_time()
    wall_start = time.perf_counter()

    # Initial population
    population = generate_population(
        dataset,
        rng,
        population_size,
    )

    print("\nInitial population created.")
    print("Population size:", len(population))
    print("Number of cargoes:", len(dataset["cargoes"]))

    if verbose:

        show(
            "\n[Step 1] Example of initial individual",
            population[0],
            dataset["cargoes"]
        )

    # Evaluate initial population
    evaluations = evaluate_population(
        population,
        dataset
    )

    if verbose:

        print("\n[Step 2] Evaluation of first individuals")

        for i, result in enumerate(evaluations[:5]):

            print(
                f"Individual {i}: "
                f"fitness={result['fitness']:.2f}, "
                f"feasible={result['feasible']}"
            )

    best_feasible_profit = -np.inf
    best_feasible_individual = None

    history = []

    # Generations
    for generation in range(generations + 1):

        evaluations = evaluate_population(
            population,
            dataset
        )

        fitness_values = np.array([
            result["fitness"] for result in evaluations
        ])

        profits = np.array([
            result["profit"] for result in evaluations
        ])

        feasible_indices = [
            i for i, result in enumerate(evaluations)
            if result["feasible"]
        ]

        best_fitness_index = np.argmax(fitness_values)

        generation_best_fitness = fitness_values[
            best_fitness_index
        ]

        # Best feasible individual
        if feasible_indices:

            best_index = max(
                feasible_indices,
                key=lambda i: profits[i]
            )

            generation_best_feasible_profit = profits[best_index]

            if generation_best_feasible_profit > best_feasible_profit:

                best_feasible_profit = generation_best_feasible_profit

                best_feasible_individual = population[
                    best_index
                ].copy()

        feasible_count = len(feasible_indices)

        infeasible_count = len(population) - feasible_count

        history.append({

            "Generation": generation,

            "Best_Fitness": float(generation_best_fitness),

            "Best_Profit": float(profits[best_fitness_index]),

            "Best_Feasible_Profit": (
                float(best_feasible_profit)
                if best_feasible_individual is not None
                else np.nan
            ),

            "Feasible_Individuals": feasible_count,

            "Infeasible_Individuals": infeasible_count,

            "Mean_Profit": float(profits.mean())

        })

        # Progress display
        if generation % 10 == 0:

            print(
                f"Generation {generation:3d} | "
                f"Best fitness: {generation_best_fitness:.2f} | "
                f"Best feasible profit: "
                f"{best_feasible_profit:.2f} | "
                f"Feasible: {feasible_count}"
            )

        # Create next generation
        if generation < generations:

            population = create_next_generation(
                population,
                evaluations,
                dataset,
                rng,
                verbose=(verbose and generation == 0)
            )

    # =================================================
    # 6. LOCAL SEARCH
    # =================================================

    if best_feasible_individual is not None:

        print("\nApplying local search...")

        improved_individual = local_search(
            best_feasible_individual,
            dataset,
            rng,
            iterations=500
        )

        improved_result = evaluate_individual(
            improved_individual,
            dataset
        )

        if (
            improved_result["feasible"]
            and improved_result["profit"] > best_feasible_profit
        ):

            best_feasible_individual = improved_individual.copy()

            best_feasible_profit = improved_result["profit"]

    # Stop timers
    cpu_time = time.process_time() - cpu_start
    wall_time = time.perf_counter() - wall_start

    # =================================================
    # 7. SAVE RESULTS
    # =================================================

    feasible_final_count = sum(
        result["feasible"]
        for result in evaluate_population(population, dataset)
    )

    solution_path = ""

    if best_feasible_individual is not None:

        final_evaluation = evaluate_individual(
            best_feasible_individual,
            dataset
        )

        solution_df = pd.DataFrame(
            best_feasible_individual,
            index=dataset["compartments"],
            columns=dataset["cargoes"]
        )

        solution_df.to_csv(
            os.path.join(output_dir, "best_solution.csv")
        )

        np.save(
            os.path.join(output_dir, "best_solution.npy"),
            best_feasible_individual
        )

        solution_path = os.path.join(
            output_dir,
            "best_solution.csv"
        )

        print("\nBest feasible solution:")
        print(solution_df.round(4))

        print("\nBest feasible profit:")
        print(round(best_feasible_profit, 2), "$")

        print("\nWeight used:")
        print(final_evaluation["weight_used"])

        print("\nVolume used:")
        print(final_evaluation["volume_used"])

        print("\nCargo transported:")
        print(final_evaluation["cargo_transported"])

        print("\nFeasible:", final_evaluation["feasible"])

    else:

        print("\nNo feasible solution found.")

    # Save generation history
    history_df = pd.DataFrame(history)

    history_df.to_csv(
        os.path.join(output_dir, "generation_history.csv"),
        index=False
    )

    # Execution time
    print("\nCPU time:", round(cpu_time, 4), "seconds")
    print("Wall time:", round(wall_time, 4), "seconds")

    print("\nDataset completed:", dataset_id)

    return {

        "Dataset": dataset_id,

        "Dataset_Name": dataset["name"],

        "Number_Cargoes": len(dataset["cargoes"]),

        "Best_Profit": (
            float(best_feasible_profit)
            if best_feasible_individual is not None
            else np.nan
        ),

        "Feasible": best_feasible_individual is not None,

        "Feasible_Individuals_Final": feasible_final_count,

        "CPU_Time": cpu_time,

        "Wall_Time": wall_time,

        "Generations": generations,

        "Solution_File": solution_path

    }


# =====================================================
# 8. RUN ORIGINAL DATASET S0
# =====================================================

if __name__ == "__main__":

    from datasets import DATASETS

    result = run_genetic_algorithm(
        DATASETS["S0"],
        dataset_id="S0",
        verbose=True
    )

    print("\nOriginal dataset S0 execution completed.")
