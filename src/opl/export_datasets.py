"""Write a cargo manifest in OPL data format."""
from pathlib import Path

OPL = Path(__file__).resolve().parent
FIELDS = {
    "weightCapacity": ("weight_capacity", "W"),
    "volumeCapacity": ("volume_capacity", "V"),
    "available": ("available", "D"),
    "volumePerTonne": ("volume_per_ton", "VOL"),
    "profit": ("profit", "PROFIT"),
}


def write_dat(path, name, data):
    lines = [
        f'dataset = "{name}";',
        f'numberOfCompartments = {len(data["compartments"])};',
        f'numberOfCargoes = {len(data["cargoes"])};',
        f'minimumFraction = {data["min_percentage"]:.15g};',
    ]
    for field, (key, _) in FIELDS.items():
        values = ", ".join(format(value, ".15g") for value in data[key])
        lines.append(f"{field} = [{values}];")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


