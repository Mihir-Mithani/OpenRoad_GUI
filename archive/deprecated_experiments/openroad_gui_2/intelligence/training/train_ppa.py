"""Train the floorplan-to-final correction models for area and power.

Run from the repo root (after build_ppa_dataset):
    python -m openroad_gui.intelligence.training.train_ppa
"""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.model_selection import LeaveOneGroupOut

PKG = Path(__file__).resolve().parents[1]
DATA = PKG / "data" / "ppa_dataset.csv"
MODEL = PKG / "models" / "saved" / "ppa_correction.pkl"


def new_model() -> ExtraTreesRegressor:
    return ExtraTreesRegressor(
        n_estimators=300, min_samples_leaf=3, random_state=0)


def main() -> None:
    df = pd.read_csv(DATA)
    n_features = sum(c.startswith("x") for c in df.columns)
    X = df[[f"x{i}" for i in range(n_features)]].to_numpy()
    bundle = {"n_features": n_features}

    for target in ("area", "power"):
        base = df[f"fp_{target}"].to_numpy()
        actual = df[target].to_numpy()
        y = np.log(actual / base)

        # Each design is predicted by a model that never saw it
        pred = np.zeros_like(y)
        for train, test in LeaveOneGroupOut().split(X, groups=df["design"]):
            pred[test] = new_model().fit(X[train], y[train]).predict(X[test])

        for name, values in (("floorplan only", base),
                             ("with ML", base * np.exp(pred))):
            err = np.median(np.abs(values - actual) / actual) * 100
            print(f"{target:5s} {name:15s} median error {err:5.1f}%")

        bundle[target] = new_model().fit(X, y)

    MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL)
    print(f"Saved {MODEL}")


if __name__ == "__main__":
    main()
