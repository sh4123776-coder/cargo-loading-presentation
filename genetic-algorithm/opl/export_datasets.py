"""Export the repository's shared datasets and Studio run configurations."""

from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

import numpy as np


OPL = Path(__file__).resolve().parent
REPO = OPL.parent
FIELDS = {
    "weightCapacity": ("weight_capacity", "W"),
    "volumeCapacity": ("volume_capacity", "V"),
    "available": ("available", "D"),
    "volumePerTonne": ("volume_per_ton", "VOL"),
    "profit": ("profit", "PROFIT"),
}
MODES = ("without balance", "with balance")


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


def export():
    unbalanced = runpy.run_path(str(REPO / "datasets.py"))["DATASETS"]
    balanced = runpy.run_path(str(REPO / "GA_with_balance" / "datasets.py"))["DATASETS"]
    if unbalanced.keys() != balanced.keys():
        raise ValueError("The two GA variants have different dataset IDs")

    project = ET.Element("project")
    ET.SubElement(project, "version").text = "1.0"
    ET.SubElement(project, "description").text = "Aircraft cargo loading benchmark"
    configs = ET.SubElement(project, "configs")
    for name, data in unbalanced.items():
        if data["min_percentage"] != balanced[name]["min_percentage"]:
            raise ValueError(f"{name} has different minimum cargo fractions")
        for field, (key, balanced_key) in FIELDS.items():
            if not np.allclose(data[key], balanced[name][balanced_key], rtol=0, atol=1e-10):
                raise ValueError(f"{name} has different {field} values")
        write_dat(OPL / f"{name}.dat", name, data)

        for mode in MODES:
            config = ET.SubElement(configs, "config", name=f"{name} {mode}", category="opl")
            if len(configs) == 1:
                config.set("default", "true")
            ET.SubElement(config, "ref", name="CargoLoading.mod", type="model")
            ET.SubElement(config, "ref", name=f"{name}.dat", type="data")
            ET.SubElement(config, "ref", name=f"{mode.replace(' ', '-')}.dat", type="data")

    ET.indent(project, space="  ")
    ET.ElementTree(project).write(OPL / ".oplproject", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    export()
