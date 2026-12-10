
import numpy as np
from scipy.optimize import linprog

from datasets import DATASETS


def check_dataset_feasibility(dataset):

    W = dataset["W"]
    V = dataset["V"]
    D = dataset["D"]
    VOL = dataset["VOL"]
    percentage = dataset["min_percentage"]

    n = len(D)
    m = len(W)

    # Variables: x[k][j], flattened into one vector
    number_variables = m * n

    # Objective: zero objective, because we only test feasibility
    c = np.zeros(number_variables)

    A_ub = []
    b_ub = []

    A_eq = []
    b_eq = []

    # 1. Weight capacity constraints
    for k in range(m):
        row = np.zeros(number_variables)

        for j in range(n):
            row[k * n + j] = 1

        A_ub.append(row)
        b_ub.append(W[k])

    # 2. Volume capacity constraints
    for k in range(m):
        row = np.zeros(number_variables)

        for j in range(n):
            row[k * n + j] = VOL[j]

        A_ub.append(row)
        b_ub.append(V[k])

    # 3. Cargo availability constraints
    for j in range(n):
        row = np.zeros(number_variables)

        for k in range(m):
            row[k * n + j] = 1

        A_ub.append(row)
        b_ub.append(D[j])

    # 4. Minimum quantity constraints
    for j in range(n):
        row = np.zeros(number_variables)

        for k in range(m):
            row[k * n + j] = -1

        A_ub.append(row)
        b_ub.append(-percentage * D[j])

    # 5. Balance constraints
    # 16 * Front = 10 * Middle
    row = np.zeros(number_variables)

    for j in range(n):
        row[j] = 16
        row[n + j] = -10

    A_eq.append(row)
    b_eq.append(0)

    # 8 * Front = 10 * Back
    row = np.zeros(number_variables)

    for j in range(n):
        row[j] = 8
        row[2 * n + j] = -10

    A_eq.append(row)
    b_eq.append(0)

    # Non-negative variables
    bounds = [(0, None)] * number_variables

    result = linprog(
        c,
        A_ub=np.array(A_ub),
        b_ub=np.array(b_ub),
        A_eq=np.array(A_eq),
        b_eq=np.array(b_eq),
        bounds=bounds,
        method="highs"
    )

    return result


def validate_all_feasibility():

    print("\n")
    print("=" * 75)
    print("             MATHEMATICAL FEASIBILITY REPORT")
    print("=" * 75)

    results = {}

    for dataset_id, dataset in DATASETS.items():

        result = check_dataset_feasibility(dataset)

        results[dataset_id] = result

        print("\nDataset:", dataset_id)
        print("Description:", dataset["name"])

        if result.success:

            print("Feasibility status: FEASIBLE")

            n = len(dataset["D"])
            chromosome = result.x.reshape(3, n)

            print("\nFeasible loading solution:")
            print(np.round(chromosome, 4))

            weight_used = np.sum(chromosome, axis=1)
            volume_used = np.sum(
                chromosome * dataset["VOL"],
                axis=1
            )

            print("\nWeight used:", np.round(weight_used, 4))
            print("Weight capacity:", dataset["W"])

            print("\nVolume used:", np.round(volume_used, 4))
            print("Volume capacity:", dataset["V"])

        else:

            print("Feasibility status: INFEASIBLE")
            print("Solver message:", result.message)

    print("\n")
    print("=" * 75)
    print("             FINAL FEASIBILITY SUMMARY")
    print("=" * 75)

    print(
        f"{'Dataset':<15}"
        f"{'Number of cargoes':<22}"
        f"{'Feasibility':<20}"
    )

    print("-" * 75)

    for dataset_id, result in results.items():

        status = "FEASIBLE" if result.success else "INFEASIBLE"

        print(
            f"{dataset_id:<15}"
            f"{len(DATASETS[dataset_id]['D']):<22}"
            f"{status:<20}"
        )

    print("-" * 75)

    if all(result.success for result in results.values()):
        print("RESULT: ALL DATASETS ARE MATHEMATICALLY FEASIBLE.")
    else:
        print("RESULT: SOME DATASETS ARE NOT FEASIBLE.")

    print("=" * 75)


if __name__ == "__main__":
    validate_all_feasibility()
