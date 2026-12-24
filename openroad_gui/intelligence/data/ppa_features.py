"""PPA features shared by dataset building, training and the GUI."""

from __future__ import annotations

import re

import numpy as np

PLATFORMS = ["asap7", "gf180", "nangate45", "sky130hd"]


def read_clock(sdc_text: str) -> float | None:
    """Clock period in the platform's time unit (ps on ASAP7, otherwise ns)."""
    m = (re.search(r"clk_period\s+([\d.]+)", sdc_text)
         or re.search(r"-period\s+([\d.]+)", sdc_text))
    return float(m.group(1)) if m else None


def read_config(config_text: str) -> tuple[float, float, float]:
    """(utilization, aspect ratio, place density); NaN when not set."""
    def value(key: str) -> float:
        m = re.search(rf"{key}\s*[?:]?=\s*([\d.]+)", config_text)
        return float(m.group(1)) if m else np.nan

    return (value("CORE_UTILIZATION"), value("CORE_ASPECT_RATIO"),
            value("PLACE_DENSITY"))


def ppa_features(synth: dict, fp: dict, clk: float, util: float,
                 aspect: float, density: float, platform: str) -> list[float]:
    """Feature vector from 1_synth.json and 2_1_floorplan.json."""
    if platform not in PLATFORMS:
        raise ValueError(f"No training data for platform '{platform}'")
    area = synth["synth__design__instance__area__stdcell"]
    x = [
        np.log(synth["synth__design__instance__count__stdcell"]),
        np.log(area),
        util,
        aspect,
        density,
        np.log(fp["floorplan__power__total"]),
        fp["floorplan__timing__setup__ws"] / clk,
        np.log(fp["floorplan__design__instance__area"] / area),
    ]
    x = [-1.0 if np.isnan(v) else float(v) for v in x]
    return x + [float(platform == p) for p in PLATFORMS]


def load_synth(logs_dir, reports_dir) -> dict:
    """Synth cell count and area, from 1_synth.json or else synth_stat.txt."""
    import json

    keys = ("synth__design__instance__count__stdcell",
            "synth__design__instance__area__stdcell")
    path = logs_dir / "1_synth.json"
    data = json.loads(path.read_text()) if path.is_file() else {}
    if all(data.get(k) for k in keys):
        return data

    text = (reports_dir / "synth_stat.txt").read_text()
    areas = re.findall(r"Chip area for (?:top )?module\s+\S+\s*:\s*([\d.]+)", text)
    counts = (re.findall(r"^\s*(\d+)\s+\S+(?:\s+\d+\s+\S+)?\s+cells\s*$", text, re.M)
              or re.findall(r"Number of cells:\s+(\d+)", text))
    if not (areas and counts):
        raise ValueError("No cell count/area found in synth_stat.txt")
    return {keys[0]: int(counts[-1]), keys[1]: float(areas[-1])}
