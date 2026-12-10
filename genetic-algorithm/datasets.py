
import numpy as np

# =====================================================
# DATASET S0: ORIGINAL DATA
# =====================================================

S0 = {
    "name": "S0 - Original",
    "compartments": ["Front", "Middle", "Back"],
    "cargoes": ["C1", "C2", "C3", "C4"],

    "weight_capacity": np.array([10, 16, 8], dtype=float),
    "volume_capacity": np.array([6800, 8700, 5300], dtype=float),

    "available": np.array([18, 15, 23, 12], dtype=float),
    "volume_per_ton": np.array([480, 650, 580, 390], dtype=float),
    "profit": np.array([310, 380, 350, 285], dtype=float),

    "min_percentage": 0.30
}


# =====================================================
# DATASET S1: 6 CARGOES
# =====================================================

S1 = {
    "name": "S1 - 6 Cargoes",
    "compartments": ["Front", "Middle", "Back"],
    "cargoes": ["C1", "C2", "C3", "C4", "C5", "C6"],

    "weight_capacity": np.array([10, 16, 8], dtype=float),
    "volume_capacity": np.array([6800, 8700, 5300], dtype=float),

    "available": np.array([18, 15, 23, 12, 10, 14], dtype=float),
    "volume_per_ton": np.array([480, 650, 580, 390, 520, 430], dtype=float),
    "profit": np.array([310, 380, 350, 285, 400, 330], dtype=float),

    "min_percentage": 0.30
}


# =====================================================
# DATASET S2: 8 CARGOES
# =====================================================

S2 = {
    "name": "S2 - 8 Cargoes",
    "compartments": ["Front", "Middle", "Back"],
    "cargoes": ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"],

    "weight_capacity": np.array([10, 16, 8], dtype=float),
    "volume_capacity": np.array([6800, 8700, 5300], dtype=float),

    "available": np.array([18, 15, 23, 12, 10, 14, 9, 11], dtype=float),
    "volume_per_ton": np.array([480, 650, 580, 390, 520, 430, 600, 450], dtype=float),
    "profit": np.array([310, 380, 350, 285, 400, 330, 420, 295], dtype=float),

    "min_percentage": 0.30
}


# =====================================================
# DATASET S3: CAPACITIES +20%
# =====================================================

S3 = {
    "name": "S3 - Capacities +20%",
    "compartments": ["Front", "Middle", "Back"],
    "cargoes": ["C1", "C2", "C3", "C4"],

    "weight_capacity": np.array([10, 16, 8], dtype=float) * 1.20,
    "volume_capacity": np.array([6800, 8700, 5300], dtype=float) * 1.20,

    "available": np.array([18, 15, 23, 12], dtype=float),
    "volume_per_ton": np.array([480, 650, 580, 390], dtype=float),
    "profit": np.array([310, 380, 350, 285], dtype=float),

    "min_percentage": 0.30
}


# =====================================================
# DATASET S4: CAPACITIES -20%
# =====================================================

S4 = {
    "name": "S4 - Capacities -20%",
    "compartments": ["Front", "Middle", "Back"],
    "cargoes": ["C1", "C2", "C3", "C4"],

    "weight_capacity": np.array([10, 16, 8], dtype=float) * 0.80,
    "volume_capacity": np.array([6800, 8700, 5300], dtype=float) * 0.80,

    "available": np.array([18, 15, 23, 12], dtype=float),
    "volume_per_ton": np.array([480, 650, 580, 390], dtype=float),
    "profit": np.array([310, 380, 350, 285], dtype=float),

    "min_percentage": 0.30
}


# =====================================================
# DATASET S5: 6 CARGOES + MODIFIED CAPACITIES
# =====================================================

S5 = {
    "name": "S5 - Combined Changes",
    "compartments": ["Front", "Middle", "Back"],
    "cargoes": ["C1", "C2", "C3", "C4", "C5", "C6"],

    "weight_capacity": np.array([11, 17, 9], dtype=float),
    "volume_capacity": np.array([7500, 9500, 6000], dtype=float),

    "available": np.array([18, 15, 23, 12, 10, 14], dtype=float),
    "volume_per_ton": np.array([480, 650, 580, 390, 520, 430], dtype=float),
    "profit": np.array([310, 380, 350, 285, 400, 330], dtype=float),

    "min_percentage": 0.30
}


# =====================================================
# ALL DATASETS
# =====================================================

DATASETS = {
    "S0": S0,
    "S1": S1,
    "S2": S2,
    "S3": S3,
    "S4": S4,
    "S5": S5
}


# =====================================================
# DATASET VALIDATION
# =====================================================

def validate_dataset(dataset):

    number_of_cargoes = len(dataset["cargoes"])
    number_of_compartments = len(dataset["compartments"])

    assert len(dataset["available"]) == number_of_cargoes
    assert len(dataset["volume_per_ton"]) == number_of_cargoes
    assert len(dataset["profit"]) == number_of_cargoes

    assert len(dataset["weight_capacity"]) == number_of_compartments
    assert len(dataset["volume_capacity"]) == number_of_compartments

    assert np.all(dataset["available"] > 0)
    assert np.all(dataset["volume_per_ton"] > 0)
    assert np.all(dataset["profit"] > 0)
    assert np.all(dataset["weight_capacity"] > 0)
    assert np.all(dataset["volume_capacity"] > 0)

    return True


if __name__ == "__main__":

    print("=" * 50)
    print("DATASETS VALIDATION")
    print("=" * 50)

    for dataset_id, dataset in DATASETS.items():

        validate_dataset(dataset)

        print(f"\n{dataset_id}: {dataset['name']}")
        print("Number of cargoes:", len(dataset["cargoes"]))
        print("Weight capacities:", dataset["weight_capacity"])
        print("Volume capacities:", dataset["volume_capacity"])
        print("Validation: OK")

    print("\nAll datasets validated successfully.")
