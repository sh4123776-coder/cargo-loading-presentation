import numpy as np


def _scenario(name, **changes):
    dataset = {
        "name": name,
        "W": np.array([10, 16, 8], dtype=float),
        "V": np.array([6800, 8700, 5300], dtype=float),
        "D": np.array([18, 15, 23, 12], dtype=float),
        "VOL": np.array([480, 650, 580, 390], dtype=float),
        "PROFIT": np.array([310, 380, 350, 285], dtype=float),
        "min_percentage": 0.30,
        "balance_weights": np.array([10, 16, 8], dtype=float),
    }
    dataset.update(changes)
    return dataset


DATASETS = {
    "S0": _scenario("S0 - Baseline"),
    "S1": _scenario(
        "S1 - Reduced weight capacities",
        W=np.array([5, 8, 6], dtype=float),
    ),
    "S2": _scenario(
        "S2 - Reduced volume capacities",
        V=np.array([3000, 4000, 3000], dtype=float),
    ),
    "S3": _scenario(
        "S3 - Reduced cargo availability",
        D=np.array([8, 6, 10, 5], dtype=float),
    ),
    "S4": _scenario(
        "S4 - Increased cargo volume",
        VOL=np.array([700, 850, 750, 600], dtype=float),
    ),
    "S5": _scenario(
        "S5 - Minimum transport raised to 45%",
        min_percentage=0.45,
    ),
    "S6": _scenario(
        "S6 - Modified balance coefficients",
        balance_weights=np.array([10, 12, 6], dtype=float),
    ),
}


def validate_dataset(dataset):
    required_keys = (
        "W",
        "V",
        "D",
        "VOL",
        "PROFIT",
        "min_percentage",
        "balance_weights",
    )
    missing = [key for key in required_keys if key not in dataset]
    if missing:
        raise ValueError(f"Missing dataset parameters: {', '.join(missing)}")

    arrays = {
        key: np.asarray(dataset[key], dtype=float)
        for key in ("W", "V", "D", "VOL", "PROFIT", "balance_weights")
    }
    if arrays["W"].shape != (3,) or arrays["V"].shape != (3,):
        raise ValueError("This project requires exactly 3 compartments.")
    if arrays["balance_weights"].shape != (3,):
        raise ValueError("Balance weights must contain 3 values.")
    if not (
        arrays["D"].shape
        == arrays["VOL"].shape
        == arrays["PROFIT"].shape
    ):
        raise ValueError("Cargo arrays must have the same length.")
    if any(not np.all(np.isfinite(values)) for values in arrays.values()):
        raise ValueError("Dataset contains non-finite values.")
    if any(np.any(values <= 0) for values in arrays.values()):
        raise ValueError("All dataset parameters must be positive.")

    percentage = dataset["min_percentage"]
    if not np.isfinite(percentage) or not 0 <= percentage <= 1:
        raise ValueError("Minimum percentage must be between 0 and 1.")

    return True


def display_dataset(dataset_id):
    dataset = DATASETS[dataset_id]
    validate_dataset(dataset)
    print(f"{dataset_id}: {dataset['name']}")
    print("Weight capacities:", dataset["W"])
    print("Volume capacities:", dataset["V"])
    print("Cargo availability:", dataset["D"])
    print("Cargo volume per tonne:", dataset["VOL"])
    print("Minimum transport percentage:", dataset["min_percentage"])
    print("Balance coefficients:", dataset["balance_weights"])


def validate_all_datasets():
    for dataset_id, dataset in DATASETS.items():
        validate_dataset(dataset)
        print(f"{dataset_id}: valid")


if __name__ == "__main__":
    validate_all_datasets()
