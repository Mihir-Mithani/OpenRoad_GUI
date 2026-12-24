"""Test the trained PPA model on every row of the dataset and save the errors.

Save as openroad_gui/intelligence/training/evaluate_ppa.py, then run from the repo root:
    python -m openroad_gui.intelligence.training.evaluate_ppa
"""

from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut

from openroad_gui.intelligence.training.train_ppa import DATA, MODEL, new_model

OUTPUT = DATA.with_name("ppa_evaluation.csv")
UNITS = {"area": "um2", "power": "mW"}
SCALE = {"area": 1.0, "power": 1000.0}  # power is stored in W, shown in mW


def main() -> None:
    df = pd.read_csv(DATA)
    n = sum(c.startswith("x") for c in df.columns)
    X = df[[f"x{i}" for i in range(n)]].to_numpy()
    saved = joblib.load(MODEL)

    out = pd.DataFrame({
        "design": df["design"], "platform": df["platform"],
        "utilization": df["x2"], "aspect_ratio": df["x3"], "density": df["x4"],
    })

    for t in ("area", "power"):
        k, u = SCALE[t], UNITS[t]
        base = df[f"fp_{t}"].to_numpy()
        actual = df[t].to_numpy()
        y = np.log(actual / base)

        # 1) The saved model: it trained on these rows, so this is optimistic
        in_sample = base * np.exp(saved[t].predict(X))

        # 2) Each design predicted by a model that never saw it: realistic
        pred = np.zeros_like(y)
        for tr, te in LeaveOneGroupOut().split(X, groups=df["design"]):
            pred[te] = new_model().fit(X[tr], y[tr]).predict(X[te])
        held_out = base * np.exp(pred)

        out[f"actual_{t}_{u}"] = actual * k
        out[f"floorplan_{t}_{u}"] = base * k
        for name, value in (("saved_model", in_sample), ("held_out", held_out)):
            out[f"pred_{t}_{name}_{u}"] = value * k
            out[f"diff_{t}_{name}_{u}"] = (value - actual) * k
            out[f"err_{t}_{name}_pct"] = (value - actual) / actual * 100
        out[f"err_{t}_floorplan_only_pct"] = (base - actual) / actual * 100

    out.round(4).to_csv(OUTPUT, index=False)
    print(f"{len(out)} rows -> {OUTPUT}\n")

    cols = [c for c in out.columns if c.startswith("err_")]
    absolute = out[cols].abs()
    print("Absolute error, %:")
    print(pd.DataFrame({"median": absolute.median(), "mean": absolute.mean(),
                        "90th pct": absolute.quantile(0.9), "max": absolute.max()}).round(1))
    print("\nMedian absolute error by design, % (held-out):")
    by_design = absolute.join(out["design"]).groupby("design")[
        ["err_area_held_out_pct", "err_power_held_out_pct"]].median()
    print(by_design.round(1))


if __name__ == "__main__":
    main()
