
import numpy as np

from datasets import DATASETS
from fitness import evaluate_individual

print("=" * 50)
print("FITNESS FUNCTION TEST")
print("=" * 50)

for name, data in DATASETS.items():

    number_of_cargoes = len(data["cargoes"])

    individual = np.zeros((3, number_of_cargoes))

    result = evaluate_individual(individual, data)

    print(f"\nDataset: {name}")
    print("Chromosome shape:", individual.shape)
    print("Fitness:", result["fitness"])
    print("Feasible:", result["feasible"])

print("\nAll fitness tests completed.")
