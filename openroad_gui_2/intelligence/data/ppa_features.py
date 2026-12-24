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
