
import numpy as np


# ==========================================
# DATASET S0 - ORIGINAL PROBLEM
# ==========================================

S0 = {
    "name": "S0 - Original Dataset",

    "W": np.array([10, 16, 8], dtype=float),
    "V": np.array([6800, 8700, 5300], dtype=float),

    "D": np.array([18, 15, 23, 12], dtype=float),
    "VOL": np.array([480, 650, 580, 390], dtype=float),
    "PROFIT": np.array([310, 380, 350, 285], dtype=float),

    "min_percentage": 0.30
}


# ==========================================
# DATASET S1 - SIX CARGOES
# ==========================================

S1 = {
    "name": "S1 - Six Cargoes",

    "W": np.array([10, 16, 8], dtype=float),
    "V": np.array([6800, 8700, 5300], dtype=float),

    "D": np.array([18, 15, 23, 12, 10, 14], dtype=float),
    "VOL": np.array([480, 650, 580, 390, 520, 430], dtype=float),
    "PROFIT": np.array([310, 380, 350, 285, 400, 330], dtype=float),

    "min_percentage": 0.30
}


# ==========================================
# DATASET S2 - EIGHT CARGOES
# ==========================================

S2 = {
    "name": "S2 - Eight Cargoes",

    "W": np.array([10, 16, 8], dtype=float),
    "V": np.array([6800, 8700, 5300], dtype=float),

    "D": np.array([18, 15, 23, 12, 10, 14, 9, 11], dtype=float),
    "VOL": np.array([480, 650, 580, 390, 520, 430, 600, 450], dtype=float),
    "PROFIT": np.array([310, 380, 350, 285, 400, 330, 420, 295], dtype=float),

    "min_percentage": 0.30
}


# ==========================================
# DATASET S3 - INCREASED CAPACITIES
# ==========================================

S3 = {
    "name": "S3 - Increased Capacities",

    "W": np.array([12, 19.2, 9.6], dtype=float),
    "V": np.array([8160, 10440, 6360], dtype=float),

    "D": np.array([18, 15, 23, 12], dtype=float),
    "VOL": np.array([480, 650, 580, 390], dtype=float),
    "PROFIT": np.array([310, 380, 350, 285], dtype=float),

    "min_percentage": 0.30
}


# ==========================================
# DATASET S4 - REDUCED CAPACITIES
# ==========================================

S4 = {
    "name": "S4 - Reduced Capacities",

    "W": np.array([8, 12.8, 6.4], dtype=float),
    "V": np.array([5440, 6960, 4240], dtype=float),

    "D": np.array([18, 15, 23, 12], dtype=float),
    "VOL": np.array([480, 650, 580, 390], dtype=float),
    "PROFIT": np.array([310, 380, 350, 285], dtype=float),

    "min_percentage": 0.30
}


# ==========================================
# DATASET S5 - SIX CARGOES + NEW CAPACITIES
# ==========================================

S5 = {
    "name": "S5 - Combined Modifications",

    "W": np.array([11, 17, 9], dtype=float),
    "V": np.array([7500, 9500, 6000], dtype=float),

    "D": np.array([18, 15, 23, 12, 10, 14], dtype=float),
    "VOL": np.array([480, 650, 580, 390, 520, 430], dtype=float),
    "PROFIT": np.array([310, 380, 350, 285, 400, 330], dtype=float),

    "min_percentage": 0.30
}


# ==========================================
# DATASET COLLECTION
# ==========================================

DATASETS = {
    "S0": S0,
    "S1": S1,
    "S2": S2,
    "S3": S3,
    "S4": S4,
    "S5": S5
}


# ==========================================
# DATASET VALIDATION
# ==========================================

def validate_dataset(dataset):

    required_keys = [
        "W",
        "V",
        "D",
        "VOL",
        "PROFIT",
        "min_percentage"
    ]

    for key in required_keys:
        if key not in dataset:
            raise ValueError(
                f"Missing dataset parameter: {key}"
            )

    W = np.asarray(dataset["W"], dtype=float)
    V = np.asarray(dataset["V"], dtype=float)
    D = np.asarray(dataset["D"], dtype=float)
    VOL = np.asarray(dataset["VOL"], dtype=float)
    PROFIT = np.asarray(dataset["PROFIT"], dtype=float)

    if len(W) != len(V):
        raise ValueError(
            "Weight and volume capacities must have the same length."
        )

    if len(D) != len(VOL) or len(D) != len(PROFIT):
        raise ValueError(
            "Cargo arrays must have the same length."
        )

    if len(W) != 3:
        raise ValueError(
            "This project requires exactly 3 compartments."
        )

    arrays = [W, V, D, VOL, PROFIT]

    if not all(np.all(np.isfinite(x)) for x in arrays):
        raise ValueError(
            "Dataset contains non-finite values."
        )

    if any(np.any(x <= 0) for x in arrays):
        raise ValueError(
            "All dataset parameters must be positive."
        )

    percentage = dataset["min_percentage"]

    if not np.isfinite(percentage) or not 0 <= percentage <= 1:
        raise ValueError(
            "Minimum percentage must be between 0 and 1."
        )

    return True


# ==========================================
# DISPLAY ONE DATASET
# ==========================================

def display_dataset(dataset_id):

    dataset = DATASETS[dataset_id]

    validate_dataset(dataset)

    print("\n" + "=" * 75)
    print(f" DATASET: {dataset_id} - {dataset['name']}")
    print("=" * 75)

    print("\n[DATASET CHARACTERISTICS]")

    print(
        f"Number of compartments : {len(dataset['W'])}"
    )

    print(
        f"Number of cargoes      : {len(dataset['D'])}"
    )

    print("\n[COMPARTMENT CAPACITIES]")

    for i in range(len(dataset["W"])):

        print(
            f"Compartment {i+1:<3} | "
            f"Weight: {dataset['W'][i]:>8.2f} tonnes | "
            f"Volume: {dataset['V'][i]:>10.2f}"
        )

    print("\n[CARGO CHARACTERISTICS]")

    print(
        f"{'Cargo':<12}"
        f"{'Availability':<18}"
        f"{'Volume/tonne':<18}"
        f"{'Profit/tonne':<18}"
        f"{'Minimum':<12}"
    )

    print("-" * 78)

    for j in range(len(dataset["D"])):

        minimum = (
            dataset["D"][j]
            * dataset["min_percentage"]
        )

        print(
            f"{'C' + str(j+1):<12}"
            f"{dataset['D'][j]:<18.2f}"
            f"{dataset['VOL'][j]:<18.2f}"
            f"{dataset['PROFIT'][j]:<18.2f}"
            f"{minimum:<12.2f}"
        )

    print("\n[VALIDATION STATUS]")

    print("Array dimensions       : OK")
    print("Positive parameters    : OK")
    print("Finite values          : OK")
    print("Minimum percentage     : OK")

    print("\nDataset validation     : PASSED")


# ==========================================
# VALIDATE ALL DATASETS
# ==========================================

def validate_all_datasets():

    print("\n")
    print("=" * 75)
    print("                 DATASETS VALIDATION REPORT")
    print("=" * 75)

    all_valid = True

    # Detailed validation
    for dataset_id, dataset in DATASETS.items():

        try:
            display_dataset(dataset_id)

        except (ValueError, TypeError, KeyError) as error:

            all_valid = False

            print("\n" + "=" * 75)
            print(f" DATASET: {dataset_id}")
            print("=" * 75)

            print("Dataset validation     : FAILED")
            print("Error:", error)

    # ======================================
    # FINAL VALIDATION SUMMARY
    # ======================================

    print("\n")
    print("=" * 75)
    print("                  FINAL VALIDATION SUMMARY")
    print("=" * 75)

    print(
        f"{'Dataset':<15}"
        f"{'Cargoes':<15}"
        f"{'Compartments':<18}"
        f"{'Status':<15}"
    )

    print("-" * 75)

    for dataset_id, dataset in DATASETS.items():

        try:
            validate_dataset(dataset)
            status = "PASSED"

        except (ValueError, TypeError, KeyError):
            status = "FAILED"
            all_valid = False

        print(
            f"{dataset_id:<15}"
            f"{len(dataset['D']):<15}"
            f"{len(dataset['W']):<18}"
            f"{status:<15}"
        )

    print("-" * 75)

    if all_valid:
        print(
            "RESULT: ALL SIX DATASETS ARE VALID."
        )
    else:
        print(
            "RESULT: SOME DATASETS FAILED VALIDATION."
        )

    print("=" * 75)


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    validate_all_datasets()
