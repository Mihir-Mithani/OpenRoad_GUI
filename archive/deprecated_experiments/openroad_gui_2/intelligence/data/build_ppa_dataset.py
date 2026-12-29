"""Build the PPA training table from raw ORFS reports.

Run from the repo root:
    python -m openroad_gui.intelligence.data.build_ppa_dataset
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from openroad_gui_2.intelligence.data.ppa_features import (
    ppa_features, read_clock, read_config)

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "AWS_Report"
OUTPUT = Path(__file__).with_name("ppa_dataset.csv")


def load_run(report: Path) -> dict | None:
    """One training row, or None if anything is missing (never estimated)."""
    run = report.parent.parent
    if run.name == "logs":
        run = run.parent
    m = re.search(r"(asap7|sky130hd|nangate45|gf180)/([^/]+)/",
                  report.relative_to(REPORTS).as_posix())
    if not m:
        return None

    def find(name: str) -> Path | None:
        return next(iter(sorted(run.rglob(name))), None)

    paths = [find(n) for n in
             ("1_synth.json", "2_1_floorplan.json", "constraint.sdc")]
    if not all(paths):
        return None
    synth_path, fp_path, sdc_path = paths

    try:
        synth = json.loads(synth_path.read_text())
        fp = json.loads(fp_path.read_text())
        final = json.loads(report.read_text())
        clk = read_clock(sdc_path.read_text())
        config = find("config.mk")
        util, aspect, density = read_config(
            config.read_text() if config else "")
        area = final["finish__design__instance__area"]
        power = final["finish__power__total"]
        slack = final["finish__timing__setup__ws"]
        if not (clk and area and power) or slack is None:
            return None
        if abs(fp["floorplan__timing__setup__ws"]) >= 1e20:  # unconstrained
            return None
        x = ppa_features(synth, fp, clk, util, aspect, density, m.group(1))
    except (KeyError, TypeError, ValueError):
        return None

    row = {f"x{i}": v for i, v in enumerate(x)}
    row.update(
        design=m.group(2).split("_aes_")[0].split("-")[0],
        platform=m.group(1),
        fp_area=fp["floorplan__design__instance__area"],
        fp_power=fp["floorplan__power__total"],
        area=area,
        power=power,
    )
    return row


def main() -> None:
    rows = [load_run(p) for p in sorted(REPORTS.rglob("6_report.json"))]
    df = pd.DataFrame([r for r in rows if r]).drop_duplicates()
    if df.empty:
        raise SystemExit(f"No complete runs found under {REPORTS}")
    df.to_csv(OUTPUT, index=False)
    print(f"{len(df)} runs, {df.design.nunique()} designs -> {OUTPUT}")


if __name__ == "__main__":
    main()
