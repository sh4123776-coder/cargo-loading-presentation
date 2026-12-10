
import numpy as np

# ==========================================
# 1. SETS
# ==========================================

NB_COMPARTMENTS = 3
NB_CARGOES = 4

COMPARTMENTS = ["Front", "Middle", "Back"]
CARGOES = ["C1", "C2", "C3", "C4"]

# ==========================================
# 2. DATA
# ==========================================

# Weight capacities (tonnes)
WEIGHT_CAPACITY = np.array([10, 16, 8], dtype=float)

# Volume capacities (m3)
VOLUME_CAPACITY = np.array([6800, 8700, 5300], dtype=float)

# Cargo availability (tonnes)
AVAILABLE = np.array([18, 15, 23, 12], dtype=float)

# Volume required per tonne (m3)
VOLUME_PER_TON = np.array([480, 650, 580, 390], dtype=float)

# Profit per tonne ($)
PROFIT = np.array([310, 380, 350, 285], dtype=float)

# Minimum percentage to transport
MIN_PERCENTAGE = 0.30

# Minimum quantity for each cargo
MIN_TRANSPORT = MIN_PERCENTAGE * AVAILABLE

# ==========================================
# 3. GENETIC ALGORITHM PARAMETERS
# ==========================================

POPULATION_SIZE = 100
NUMBER_GENERATIONS = 200
CROSSOVER_RATE = 0.80
MUTATION_RATE = 0.20
ELITISM_COUNT = 2
RANDOM_SEED = 123
