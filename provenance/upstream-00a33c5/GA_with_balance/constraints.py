
import numpy as np

from config import (
    W,
    V,
    D,
    VOL,
    MIN_QUANTITY,
    BALANCE_WEIGHTS,
    NB_COMPARTMENTS,
    NB_CARGOES,
    BALANCE_TOLERANCE
)


# ==========================================
# 1. WEIGHT CONSTRAINTS
# ==========================================

def check_weight_constraints(chromosome):

    weight_used = np.sum(chromosome, axis=1)

    return np.all(
        weight_used <= W + BALANCE_TOLERANCE
    )


# ==========================================
# 2. VOLUME CONSTRAINTS
# ==========================================

def check_volume_constraints(chromosome):

    volume_used = np.sum(
        chromosome * VOL,
        axis=1
    )

    return np.all(
        volume_used <= V + BALANCE_TOLERANCE
    )


# ==========================================
# 3. CARGO AVAILABILITY CONSTRAINTS
# ==========================================

def check_availability_constraints(chromosome):

    cargo_used = np.sum(chromosome, axis=0)

    return np.all(
        cargo_used <= D + BALANCE_TOLERANCE
    )


# ==========================================
# 4. MINIMUM QUANTITY CONSTRAINTS
# ==========================================

def check_minimum_constraints(chromosome):

    cargo_used = np.sum(chromosome, axis=0)

    return np.all(
        cargo_used >= MIN_QUANTITY - BALANCE_TOLERANCE
    )


# ==========================================
# 5. NON-NEGATIVITY CONSTRAINTS
# ==========================================

def check_nonnegativity_constraints(chromosome):

    return np.all(
        chromosome >= -BALANCE_TOLERANCE
    )


# ==========================================
# 6. BALANCE CONSTRAINTS
# ==========================================

def check_balance_constraints(chromosome):

    weight_used = np.sum(chromosome, axis=1)

    ratios = weight_used / BALANCE_WEIGHTS

    # All compartment utilization ratios must be equal
    return np.all(
        np.abs(ratios - ratios[0]) <= BALANCE_TOLERANCE
    )


# ==========================================
# 7. COMPLETE FEASIBILITY CHECK
# ==========================================

def is_feasible(chromosome):

    chromosome = np.asarray(chromosome, dtype=float)

    if chromosome.shape != (NB_COMPARTMENTS, NB_CARGOES):
        return False

    if not np.all(np.isfinite(chromosome)):
        return False

    return (
        check_nonnegativity_constraints(chromosome)
        and check_weight_constraints(chromosome)
        and check_volume_constraints(chromosome)
        and check_availability_constraints(chromosome)
        and check_minimum_constraints(chromosome)
        and check_balance_constraints(chromosome)
    )


# ==========================================
# 8. CONSTRAINT VIOLATION
# ==========================================

def constraint_violation(chromosome):

    chromosome = np.asarray(chromosome, dtype=float)

    if chromosome.shape != (NB_COMPARTMENTS, NB_CARGOES):
        return float("inf")

    if not np.all(np.isfinite(chromosome)):
        return float("inf")

    weight_used = np.sum(chromosome, axis=1)

    volume_used = np.sum(
        chromosome * VOL,
        axis=1
    )

    cargo_used = np.sum(chromosome, axis=0)

    violation = 0.0

    # Weight violations
    violation += np.sum(
        np.maximum(weight_used - W, 0)
    )

    # Volume violations
    violation += np.sum(
        np.maximum(volume_used - V, 0)
    )

    # Cargo availability violations
    violation += np.sum(
        np.maximum(cargo_used - D, 0)
    )

    # Minimum quantity violations
    violation += np.sum(
        np.maximum(MIN_QUANTITY - cargo_used, 0)
    )

    # Non-negativity violations
    violation += np.sum(
        np.maximum(-chromosome, 0)
    )

    # Balance violations
    ratios = weight_used / BALANCE_WEIGHTS

    for k in range(1, NB_COMPARTMENTS):
        violation += abs(ratios[k] - ratios[0])

    return float(violation)


# ==========================================
# 9. DISPLAY CONSTRAINT VALIDATION
# ==========================================

def display_constraint_validation(chromosome):

    weight_used = np.sum(chromosome, axis=1)

    volume_used = np.sum(
        chromosome * VOL,
        axis=1
    )

    cargo_used = np.sum(chromosome, axis=0)

    print("\n")
    print("=" * 65)
    print("             CONSTRAINT VALIDATION")
    print("=" * 65)

    print("\n[WEIGHT CONSTRAINTS]")

    for k in range(NB_COMPARTMENTS):

        status = (
            "OK"
            if weight_used[k] <= W[k] + BALANCE_TOLERANCE
            else "VIOLATED"
        )

        print(
            f"Compartment {k+1} | "
            f"Used: {weight_used[k]:.4f} | "
            f"Capacity: {W[k]:.4f} | "
            f"{status}"
        )

    print("\n[VOLUME CONSTRAINTS]")

    for k in range(NB_COMPARTMENTS):

        status = (
            "OK"
            if volume_used[k] <= V[k] + BALANCE_TOLERANCE
            else "VIOLATED"
        )

        print(
            f"Compartment {k+1} | "
            f"Used: {volume_used[k]:.4f} | "
            f"Capacity: {V[k]:.4f} | "
            f"{status}"
        )

    print("\n[CARGO AVAILABILITY AND MINIMUM]")

    for j in range(NB_CARGOES):

        status = (
            "OK"
            if (
                MIN_QUANTITY[j] - BALANCE_TOLERANCE
                <= cargo_used[j]
                <= D[j] + BALANCE_TOLERANCE
            )
            else "VIOLATED"
        )

        print(
            f"Cargo C{j+1} | "
            f"Used: {cargo_used[j]:.4f} | "
            f"Minimum: {MIN_QUANTITY[j]:.4f} | "
            f"Maximum: {D[j]:.4f} | "
            f"{status}"
        )

    print("\n[BALANCE CONSTRAINTS]")

    ratios = weight_used / BALANCE_WEIGHTS

    for k in range(NB_COMPARTMENTS):

        print(
            f"Compartment {k+1} utilization: "
            f"{ratios[k] * 100:.4f}%"
        )

    print("\n[FINAL STATUS]")

    if is_feasible(chromosome):
        print("ALL CONSTRAINTS SATISFIED.")
    else:
        print("SOME CONSTRAINTS ARE VIOLATED.")

    print("=" * 65)


# ==========================================
# MAIN TEST
# ==========================================

if __name__ == "__main__":

    from config import display_configuration

    display_configuration()

    # Test using the known feasible S0 solution.
    # This is only a constraint test, not a GA result.

    test_chromosome = np.array([
        [0.0, 0.0, 10.0, 0.0],
        [5.4, 7.0, 0.0, 3.6],
        [0.0, 8.0, 0.0, 0.0]
    ])

    display_constraint_validation(test_chromosome)
