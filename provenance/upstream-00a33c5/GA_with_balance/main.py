
import os
import argparse
import time
import numpy as np
import pandas as pd

from config import (
    SELECTED_DATASET,
    DATASET,
    NB_CARGOES,
    POPULATION_SIZE,
    GENERATIONS,
    RESULTS_DIR
)
from datasets import DATASETS

from operators import (
    initialize_population,
    select_parent,
    crossover,
    mutate,
    replace_population,
    count_feasible_individuals,
    evaluate_population,
    check_model_feasibility
)

from fitness import calculate_profit
from constraints import (
    is_feasible,
    display_constraint_validation
)


# ==========================================
# 1. DISPLAY CHROMOSOME
# ==========================================

def display_chromosome(chromosome):

    rows = ["Front", "Middle", "Back"]

    columns = [
        f"C{j+1}"
        for j in range(NB_CARGOES)
    ]

    df = pd.DataFrame(
        chromosome,
        index=rows,
        columns=columns
    )

    print(df.round(4))


# ==========================================
# 2. SAVE ALL EXPERIMENTAL RESULTS
# ==========================================

def save_results(
    best_solution,
    best_profit,
    best_history,
    average_history,
    cpu_time,
    wall_time,
    feasible_history,
    infeasible_history
):

    os.makedirs(RESULTS_DIR, exist_ok=True)

    prefix = SELECTED_DATASET

    # --------------------------------------
    # SAVE BEST SOLUTION
    # --------------------------------------

    np.save(
        os.path.join(
            RESULTS_DIR,
            f"{prefix}_best_solution.npy"
        ),
        best_solution
    )

    # --------------------------------------
    # SAVE CONVERGENCE HISTORIES
    # --------------------------------------

    np.save(
        os.path.join(
            RESULTS_DIR,
            f"{prefix}_best_profit_history.npy"
        ),
        np.array(best_history)
    )

    np.save(
        os.path.join(
            RESULTS_DIR,
            f"{prefix}_average_profit_history.npy"
        ),
        np.array(average_history)
    )

    # --------------------------------------
    # SAVE FEASIBILITY HISTORIES
    # --------------------------------------

    np.save(
        os.path.join(
            RESULTS_DIR,
            f"{prefix}_feasible_history.npy"
        ),
        np.array(feasible_history)
    )

    np.save(
        os.path.join(
            RESULTS_DIR,
            f"{prefix}_infeasible_history.npy"
        ),
        np.array(infeasible_history)
    )

    # --------------------------------------
    # FINAL FEASIBILITY
    # --------------------------------------

    final_feasible = int(
        feasible_history[-1]
        if feasible_history
        else 0
    )

    final_infeasible = POPULATION_SIZE - final_feasible

    feasibility_rate = (
        final_feasible / POPULATION_SIZE
    ) * 100

    # --------------------------------------
    # EXPERIMENTAL RESULTS
    # --------------------------------------

    results = {

        "Dataset": SELECTED_DATASET,

        "Description": DATASET["name"],

        "Number of Cargoes": NB_CARGOES,

        "Status": "Feasible",

        "Best Profit": best_profit,

        "Feasible": is_feasible(best_solution),

        "CPU Time": cpu_time,

        "Wall Time": wall_time,

        "Feasible Individuals": final_feasible,

        "Infeasible Individuals": final_infeasible,

        "Feasibility Rate (%)": feasibility_rate
    }

    df = pd.DataFrame([results])

    # --------------------------------------
    # SAVE DATASET CSV
    # --------------------------------------

    csv_path = os.path.join(
        RESULTS_DIR,
        f"{prefix}_results.csv"
    )

    df.to_csv(
        csv_path,
        index=False
    )

    # --------------------------------------
    # SAVE FEASIBILITY CSV
    # --------------------------------------

    feasibility_results = pd.DataFrame([{

        "Dataset": SELECTED_DATASET,

        "Feasible Individuals": final_feasible,

        "Infeasible Individuals": final_infeasible,

        "Population Size": POPULATION_SIZE,

        "Feasibility Rate (%)": feasibility_rate

    }])

    feasibility_results.to_csv(
        os.path.join(
            RESULTS_DIR,
            f"{prefix}_feasibility.csv"
        ),
        index=False
    )

    print("\nRESULTS SAVED SUCCESSFULLY")

    print("CSV:", csv_path)

    print("Best solution and histories saved in:", RESULTS_DIR)


def save_infeasible_result(message):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    result = {
        "Dataset": SELECTED_DATASET,
        "Description": DATASET["name"],
        "Number of Cargoes": NB_CARGOES,
        "Status": "Infeasible",
        "Best Profit": np.nan,
        "Feasible": False,
        "CPU Time": np.nan,
        "Wall Time": np.nan,
        "Feasible Individuals": 0,
        "Infeasible Individuals": 0,
        "Feasibility Rate (%)": np.nan,
        "Feasibility Check": message,
    }
    output_path = os.path.join(
        RESULTS_DIR,
        f"{SELECTED_DATASET}_results.csv"
    )
    pd.DataFrame([result]).to_csv(output_path, index=False)
    print(f"{SELECTED_DATASET} is infeasible; GA was not run.")
    print("Feasibility check:", message)
    print("Result saved:", output_path)


# ==========================================
# 3. MAIN GENETIC ALGORITHM
# ==========================================

def run_genetic_algorithm():

    print("\n")
    print("=" * 70)
    print("             GENETIC ALGORITHM")
    print("=" * 70)

    print("\nSelected dataset:", SELECTED_DATASET)

    print("Description:", DATASET["name"])

    print("Population size:", POPULATION_SIZE)

    print("Number of generations:", GENERATIONS)

    model_is_feasible, feasibility_message = check_model_feasibility()
    if not model_is_feasible:
        save_infeasible_result(feasibility_message)
        return {
            "dataset": SELECTED_DATASET,
            "status": "Infeasible",
            "best_profit": None,
            "cpu_time": None,
            "wall_time": None,
        }

    # --------------------------------------
    # START TIME
    # --------------------------------------

    start_cpu = time.process_time()

    start_wall = time.perf_counter()

    # --------------------------------------
    # 1. INITIAL POPULATION
    # --------------------------------------

    print("\n")
    print("=" * 70)
    print("             1. INITIAL POPULATION")
    print("=" * 70)

    population = initialize_population()

    print("Population shape:", population.shape)

    feasible_count = count_feasible_individuals(population)

    print("Feasible individuals:", feasible_count)

    print(
        "Infeasible individuals:",
        POPULATION_SIZE - feasible_count
    )

    # --------------------------------------
    # 2. INITIAL FITNESS EVALUATION
    # --------------------------------------

    print("\n")
    print("=" * 70)
    print("             2. FITNESS EVALUATION")
    print("=" * 70)

    fitness_values = evaluate_population(population)

    profits = np.array([
        calculate_profit(individual)
        for individual in population
    ])

    best_index = np.argmax(fitness_values)

    best_solution = population[best_index].copy()

    best_profit = calculate_profit(best_solution)

    print(f"Best initial profit: {best_profit:.4f} $")

    print(f"Average initial profit: {np.mean(profits):.4f} $")

    # --------------------------------------
    # 3. INITIALIZE HISTORIES
    # --------------------------------------

    best_history = []

    average_history = []

    feasible_history = []

    infeasible_history = []

    # --------------------------------------
    # 4. GENETIC ALGORITHM GENERATIONS
    # --------------------------------------

    print("\n")
    print("=" * 70)
    print("             3. GENETIC ALGORITHM")
    print("=" * 70)

    for generation in range(1, GENERATIONS + 1):

        offspring = []

        # ----------------------------------
        # PARENT SELECTION AND REPRODUCTION
        # ----------------------------------

        while len(offspring) < POPULATION_SIZE:

            parent1 = select_parent(
                population,
                fitness_values
            )

            parent2 = select_parent(
                population,
                fitness_values
            )

            child1, child2 = crossover(
                parent1,
                parent2
            )

            child1 = mutate(child1)

            child2 = mutate(child2)

            offspring.append(child1)

            if len(offspring) < POPULATION_SIZE:

                offspring.append(child2)

        # ----------------------------------
        # POPULATION REPLACEMENT
        # ----------------------------------

        new_population = replace_population(
            population,
            fitness_values,
            offspring
        )

        population = new_population

        # ----------------------------------
        # FITNESS EVALUATION
        # ----------------------------------

        fitness_values = evaluate_population(population)

        profits = np.array([
            calculate_profit(individual)
            for individual in population
        ])

        # ----------------------------------
        # GENERATION BEST INDIVIDUAL
        # ----------------------------------

        generation_best_index = np.argmax(fitness_values)

        generation_best_solution = population[
            generation_best_index
        ].copy()

        generation_best_profit = calculate_profit(
            generation_best_solution
        )

        generation_average_profit = np.mean(profits)

        # ----------------------------------
        # UPDATE GLOBAL BEST
        # ----------------------------------

        if (
            is_feasible(generation_best_solution)
            and generation_best_profit > best_profit
        ):

            best_profit = generation_best_profit

            best_solution = generation_best_solution.copy()

        # ----------------------------------
        # SAVE GENERATION HISTORIES
        # ----------------------------------

        best_history.append(best_profit)

        average_history.append(
            generation_average_profit
        )

        current_feasible = count_feasible_individuals(
            population
        )

        current_infeasible = (
            POPULATION_SIZE - current_feasible
        )

        feasible_history.append(current_feasible)

        infeasible_history.append(current_infeasible)

        # ----------------------------------
        # DISPLAY PROGRESS
        # ----------------------------------

        if (
            generation == 1
            or generation % 20 == 0
            or generation == GENERATIONS
        ):

            print(
                f"Generation {generation:3d}/{GENERATIONS} | "
                f"Best: {best_profit:10.4f} $ | "
                f"Average: {generation_average_profit:10.4f} $ | "
                f"Feasible: {current_feasible}"
            )

    # ======================================
    # 5. FINAL RESULTS
    # ======================================

    cpu_time = time.process_time() - start_cpu

    wall_time = time.perf_counter() - start_wall

    print("\n")
    print("=" * 70)
    print("                  FINAL RESULTS")
    print("=" * 70)

    print("\nDataset:", SELECTED_DATASET)

    print(f"\nBest feasible profit: {best_profit:.4f} $")

    print("\nBest feasible chromosome:")

    display_chromosome(best_solution)

    print("\nFeasibility:", is_feasible(best_solution))

    print(f"\nCPU time: {cpu_time:.4f} seconds")

    print(f"Wall time: {wall_time:.4f} seconds")

    # --------------------------------------
    # CONSTRAINT VALIDATION
    # --------------------------------------

    print("\n")
    print("=" * 70)
    print("             CONSTRAINT VALIDATION")
    print("=" * 70)

    display_constraint_validation(best_solution)

    # --------------------------------------
    # FINAL POPULATION FEASIBILITY
    # --------------------------------------

    print("\n")
    print("=" * 70)
    print("             POPULATION FEASIBILITY")
    print("=" * 70)

    final_feasible = count_feasible_individuals(population)

    final_infeasible = POPULATION_SIZE - final_feasible

    print("Final population size:", POPULATION_SIZE)

    print("Feasible individuals:", final_feasible)

    print("Infeasible individuals:", final_infeasible)

    print(
        f"Feasibility rate: "
        f"{final_feasible / POPULATION_SIZE * 100:.2f}%"
    )

    # --------------------------------------
    # SAVE RESULTS
    # --------------------------------------

    print("\n")
    print("=" * 70)
    print("             SAVING EXPERIMENTAL RESULTS")
    print("=" * 70)

    save_results(
        best_solution=best_solution,
        best_profit=best_profit,
        best_history=best_history,
        average_history=average_history,
        cpu_time=cpu_time,
        wall_time=wall_time,
        feasible_history=feasible_history,
        infeasible_history=infeasible_history
    )

    print("\n")
    print("=" * 70)
    print("             GENETIC ALGORITHM COMPLETED")
    print("=" * 70)

    return {

        "dataset": SELECTED_DATASET,

        "status": "Feasible",

        "best_profit": best_profit,

        "best_solution": best_solution,

        "best_history": best_history,

        "average_history": average_history,

        "feasible_history": feasible_history,

        "infeasible_history": infeasible_history,

        "cpu_time": cpu_time,

        "wall_time": wall_time
    }


# ==========================================
# 4. EXECUTION
# ==========================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scenario",
        choices=tuple(DATASETS),
        help="Run one scenario instead of the full S0-S6 batch.",
    )
    args = parser.parse_args()

    if args.scenario:
        if args.scenario != SELECTED_DATASET:
            raise ValueError(
                f"GA_DATASET must be set to {args.scenario}."
            )
        run_genetic_algorithm()
    else:
        from run_all_experiments import run_all_scenarios

        run_all_scenarios()
