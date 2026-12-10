
import subprocess
import sys
import os

DATASETS = ["S0", "S1", "S2", "S3", "S4", "S5"]

print("\n" + "=" * 65)
print("       RUNNING ALL SIX DATASETS")
print("=" * 65)

for dataset in DATASETS:

    print("\n" + "=" * 65)
    print(f"       EXECUTING DATASET {dataset}")
    print("=" * 65)

    # Change the selected dataset in config.py
    config_path = "config.py"

    with open(config_path, "r", encoding="utf-8") as file:
        config_content = file.read()

    import re

    updated_content, count = re.subn(
        r'SELECTED_DATASET\s*=\s*["\'].*?["\']',
        f'SELECTED_DATASET = "{dataset}"',
        config_content,
        count=1
    )

    if count != 1:
        raise RuntimeError(
            "Could not update SELECTED_DATASET in config.py"
        )

    with open(config_path, "w", encoding="utf-8") as file:
        file.write(updated_content)

    # Execute main.py
    result = subprocess.run(
        [sys.executable, "main.py"],
        check=False
    )

    if result.returncode != 0:
        print(f"\nERROR: Dataset {dataset} failed.")
        print("Stopping experiments.")
        break

    expected_file = os.path.join(
        "results",
        f"{dataset}_results.csv"
    )

    if os.path.exists(expected_file):
        print(f"\n{dataset} results saved successfully.")
    else:
        print(f"\nWARNING: {expected_file} was not created.")

else:
    print("\n" + "=" * 65)
    print("       ALL EXPERIMENTS COMPLETED")
    print("=" * 65)

print("\nCheck the results folder.")
