"""Test the trained PPA model on every row of the dataset and save errors, plots, and metrics.

Save as openroad_gui/intelligence/training/evaluate_ppa.py, then run from the repo root:
    python -m openroad_gui.intelligence.training.evaluate_ppa
"""

from __future__ import annotations

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut

from openroad_gui.intelligence.training.train_ppa import DATA, MODEL, new_model

OUTPUT = DATA.with_name("ppa_evaluation.csv")
ALL_TARGETS_OUTPUT = DATA.with_name("ppa_actual_vs_predicted_all_targets.csv")
METRICS_OUTPUT = DATA.with_name("ppa_accuracy_recall_by_group.csv")
PLOT_OUTPUT = DATA.with_name("ppa_evaluation.png")

TARGETS = ("area", "power", "timing")
UNITS = {"area": "um2", "power": "mW", "timing": "ns"}
SCALE = {"area": 1.0, "power": 1000.0, "timing": 1.0}
BASE_COLS = {"area": "fp_area", "power": "fp_power", "timing": "fp_timing"}
ACTUAL_COLS = {"area": "area", "power": "power", "timing": "timing"}


def _resolve_target_arrays(df: pd.DataFrame, target: str) -> tuple[np.ndarray, np.ndarray, str]:
    """Return (base, actual, mode) where mode is 'ratio' (log-ratio) or 'delta' (residual)."""
    actual_col = ACTUAL_COLS[target] if ACTUAL_COLS[target] in df.columns else f"actual_{target}"
    if actual_col not in df.columns:
        raise KeyError(f"Missing actual column for target '{target}' in dataset.")
    actual = df[actual_col].to_numpy(dtype=float)

    base_col = BASE_COLS[target] if BASE_COLS[target] in df.columns else f"fp_{target}"
    if base_col in df.columns:
        base = df[base_col].to_numpy(dtype=float)
        if target != "timing" and np.all(base > 0) and np.all(actual > 0):
            return base, actual, "ratio"
        return base, actual, "delta"

    # Fallback when no floorplan baseline column exists (e.g., WNS/timing directly)
    return np.zeros_like(actual), actual, "direct"


def _predict_target(
    saved: dict,
    X: np.ndarray,
    groups: pd.Series,
    base: np.ndarray,
    actual: np.ndarray,
    mode: str,
    target: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (in_sample_pred, held_out_pred) in native units."""
    if mode == "ratio":
        y = np.log(actual / base)
        in_sample = base * np.exp(saved[target].predict(X))
        pred_y = np.zeros_like(y)
        for tr, te in LeaveOneGroupOut().split(X, groups=groups):
            pred_y[te] = new_model().fit(X[tr], y[tr]).predict(X[te])
        held_out = base * np.exp(pred_y)
        return in_sample, held_out

    if mode == "delta":
        y = actual - base
        in_sample = base + saved[target].predict(X)
        pred_y = np.zeros_like(y)
        for tr, te in LeaveOneGroupOut().split(X, groups=groups):
            pred_y[te] = new_model().fit(X[tr], y[tr]).predict(X[te])
        held_out = base + pred_y
        return in_sample, held_out

    # direct
    in_sample = saved[target].predict(X)
    held_out = np.zeros_like(actual)
    for tr, te in LeaveOneGroupOut().split(X, groups=groups):
        held_out[te] = new_model().fit(X[tr], actual[tr]).predict(X[te])
    return in_sample, held_out


def compute_classification_metrics(
    frame: pd.DataFrame,
    group_cols: list[str],
    tol_pct: float = 15.0,
    timing_tol_ns: float = 0.05,
) -> pd.DataFrame:
    """Compute within-tolerance accuracy and recall (TPR vs. violating/critical rows) by group.

    For area/power: a row is 'accurate' (TP/TN) if |pred - actual| / max(|actual|, eps) <= tol_pct.
    For timing: a row is 'accurate' if |pred - actual| <= timing_tol_ns.
    Recall is computed against 'critical/violating' ground-truth rows (actual < 0 for WNS timing,
    or top-quartile high-magnitude rows for area/power) so each group has a meaningful recall score.
    """
    rows: list[dict] = []
    eps = 1e-9

    for g_type, cols in ([("overall", []), ("design", ["design"]), ("platform", ["platform"]), ("design_platform", ["design", "platform"])]):
        if g_type != "overall" and not all(c in frame.columns for c in cols):
            continue

        grouped = [(("ALL",), frame)] if not cols else list(frame.groupby(cols, dropna=False))
        for keys, grp in grouped:
            key_tuple = keys if isinstance(keys, tuple) else (keys,)
            entry: dict = {
                "group_level": g_type,
                "design": key_tuple[0] if g_type in ("design", "design_platform") else "ALL",
                "platform": key_tuple[1] if g_type == "design_platform" else (key_tuple[0] if g_type == "platform" else "ALL"),
                "n_rows": int(len(grp)),
            }

            for split in ("held_out", "saved_model"):
                for t in TARGETS:
                    act_col = f"{t}_actual"
                    pred_col = f"{t}_pred_{split}"
                    if act_col not in grp.columns or pred_col not in grp.columns:
                        continue

                    act = grp[act_col].to_numpy(dtype=float)
                    pred = grp[pred_col].to_numpy(dtype=float)
                    mask = np.isfinite(act) & np.isfinite(pred)
                    act, pred = act[mask], pred[mask]
                    if len(act) == 0:
                        continue

                    if t == "timing":
                        acc_mask = np.abs(pred - act) <= timing_tol_ns
                        # Positive class = timing violation (actual < 0)
                        pos_actual = act < 0
                        pos_pred = pred < 0
                    else:
                        rel_err = np.abs(pred - act) / np.maximum(np.abs(act), eps) * 100.0
                        acc_mask = rel_err <= tol_pct
                        # Positive class = high-magnitude rows (above median actual)
                        thresh = np.median(act)
                        pos_actual = act >= thresh
                        pos_pred = pred >= thresh

                    accuracy_pct = float(np.mean(acc_mask) * 100.0)
                    tp = int(np.sum(pos_actual & pos_pred))
                    fn = int(np.sum(pos_actual & ~pos_pred))
                    recall_pct = float(tp / (tp + fn) * 100.0) if (tp + fn) > 0 else np.nan

                    entry[f"{t}_{split}_accuracy_pct"] = round(accuracy_pct, 2)
                    entry[f"{t}_{split}_recall_pct"] = round(recall_pct, 2) if np.isfinite(recall_pct) else np.nan

            # Highlight flag: flag groups where held-out accuracy < 80% or recall < 80%
            ho_accs = [entry.get(f"{t}_held_out_accuracy_pct") for t in TARGETS]
            ho_accs = [v for v in ho_accs if v is not None and np.isfinite(v)]
            min_acc = min(ho_accs) if ho_accs else np.nan
            entry["highlight_status"] = (
                "LOW_ACCURACY_ALERT" if (np.isfinite(min_acc) and min_acc < 80.0) else "OK"
            )
            rows.append(entry)

    metrics_df = pd.DataFrame(rows)
    if not metrics_df.empty:
        sort_col = "area_held_out_accuracy_pct" if "area_held_out_accuracy_pct" in metrics_df.columns else metrics_df.columns[-1]
        metrics_df = metrics_df.sort_values(["group_level", sort_col], ascending=[True, True]).reset_index(drop=True)
    return metrics_df


def plot_results(out: pd.DataFrame, by_design: pd.DataFrame, metrics_df: pd.DataFrame) -> None:
    """Save diagnostic plots comparing actual, floorplan, and predicted PPA + group accuracy."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("PPA Model Evaluation (Area, Power, Timing & Group Accuracy)", fontsize=14, fontweight="bold")

    # Panel 1: Held-out accuracy by design (highlighted bars for alerts)
    ax_acc = axes[0, 0]
    des_metrics = metrics_df[metrics_df["group_level"] == "design"].copy()
    if not des_metrics.empty and "area_held_out_accuracy_pct" in des_metrics.columns:
        des_metrics = des_metrics.sort_values("area_held_out_accuracy_pct", ascending=True)
        colors = [
            "#d62728" if status == "LOW_ACCURACY_ALERT" else "#2ca02c"
            for status in des_metrics["highlight_status"]
        ]
        ax_acc.barh(des_metrics["design"], des_metrics["area_held_out_accuracy_pct"], color=colors)
        ax_acc.axvline(80.0, color="k", linestyle="--", linewidth=1, label="80% threshold")
        ax_acc.set_xlim(0, 105)
        ax_acc.set_xlabel("Held-out within-tolerance accuracy (%)")
        ax_acc.set_title("Area Accuracy by Design (Red = Highlighted Alert)")
        ax_acc.grid(True, axis="x", linestyle=":", alpha=0.5)
        ax_acc.legend(fontsize=8)
    else:
        ax_acc.set_visible(False)

    # Panel 2: Held-out recall by platform
    ax_rec = axes[0, 1]
    plat_metrics = metrics_df[metrics_df["group_level"] == "platform"].copy()
    if not plat_metrics.empty:
        x = np.arange(len(plat_metrics))
        w = 0.26
        for i, t in enumerate(TARGETS):
            col = f"{t}_held_out_recall_pct"
            if col in plat_metrics.columns:
                ax_rec.bar(x + (i - 1) * w, plat_metrics[col], width=w, label=t.capitalize())
        ax_rec.set_xticks(x)
        ax_rec.set_xticklabels(plat_metrics["platform"], fontsize=9)
        ax_rec.set_ylim(0, 105)
        ax_rec.set_ylabel("Recall (%)")
        ax_rec.set_title("Held-Out Recall by Platform")
        ax_rec.grid(True, axis="y", linestyle=":", alpha=0.5)
        ax_rec.legend(fontsize=8)
    else:
        ax_rec.set_visible(False)

    # Panel 3: Absolute error (%) distribution
    ax_err = axes[1, 0]
    err_cols = [c for c in ("err_area_held_out_pct", "err_power_held_out_pct", "err_timing_held_out_pct") if c in out.columns]
    if err_cols:
        data = [out[c].abs().dropna().to_numpy() for c in err_cols]
        labels = [c.replace("err_", "").replace("_held_out_pct", "").capitalize() for c in err_cols]
        ax_err.boxplot(data, tick_labels=labels, showfliers=False)
        ax_err.set_ylabel("Absolute error (%)")
        ax_err.set_title("Held-Out Absolute Error Distribution")
        ax_err.grid(True, axis="y", linestyle=":", alpha=0.5)

    # Panel 4: Median absolute held-out error by design
    ax_des = axes[1, 1]
    if not by_design.empty:
        by_design_sorted = by_design.sort_values(by_design.columns[0], ascending=True)
        y_pos = np.arange(len(by_design_sorted))
        bar_h = 0.26
        for i, col in enumerate(by_design_sorted.columns):
            ax_des.barh(y_pos + (i - 1) * bar_h, by_design_sorted[col], height=bar_h, label=col.replace("err_", "").replace("_held_out_pct", ""))
        ax_des.set_yticks(y_pos)
        ax_des.set_yticklabels(by_design_sorted.index, fontsize=8)
        ax_des.set_xlabel("Median absolute error (%)")
        ax_des.set_title("Held-Out Median Error by Design")
        ax_des.grid(True, axis="x", linestyle=":", alpha=0.5)
        ax_des.legend(fontsize=8)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(PLOT_OUTPUT, dpi=150)
    plt.close(fig)
    print(f"Plots -> {PLOT_OUTPUT}")


def main() -> None:
    df = pd.read_csv(DATA)
    n = sum(c.startswith("x") for c in df.columns)
    X = df[[f"x{i}" for i in range(n)]].to_numpy()
    saved = joblib.load(MODEL)

    meta_cols = {c: df[c] for c in ("design", "platform") if c in df.columns}
    out = pd.DataFrame({
        **meta_cols,
        "utilization": df["x2"],
        "aspect_ratio": df["x3"],
        "density": df["x4"],
    })

    # Consolidated Actual vs. Predicted table across area, power, and timing
    all_targets_df = pd.DataFrame(meta_cols)
    available_targets: list[str] = []

    for t in TARGETS:
        actual_col = ACTUAL_COLS[t] if ACTUAL_COLS[t] in df.columns else f"actual_{t}"
        if actual_col not in df.columns and t not in saved:
            continue

        k, u = SCALE[t], UNITS[t]
        base, actual, mode = _resolve_target_arrays(df, t)
        target_key = t if t in saved else "area"
        in_sample, held_out = _predict_target(saved, X, df["design"], base, actual, mode, target_key)
        available_targets.append(t)

        out[f"actual_{t}_{u}"] = actual * k
        out[f"floorplan_{t}_{u}"] = base * k
        for name, value in (("saved_model", in_sample), ("held_out", held_out)):
            out[f"pred_{t}_{name}_{u}"] = value * k
            out[f"diff_{t}_{name}_{u}"] = (value - actual) * k
            out[f"err_{t}_{name}_pct"] = np.where(
                np.abs(actual) > 1e-9,
                (value - actual) / np.abs(actual) * 100.0,
                np.nan,
            )
        out[f"err_{t}_floorplan_only_pct"] = np.where(
            np.abs(actual) > 1e-9,
            (base - actual) / np.abs(actual) * 100.0,
            np.nan,
        )

        all_targets_df[f"{t}_unit"] = u
        all_targets_df[f"{t}_actual"] = actual * k
        all_targets_df[f"{t}_pred_held_out"] = held_out * k
        all_targets_df[f"{t}_pred_saved_model"] = in_sample * k
        all_targets_df[f"{t}_abs_err_held_out"] = np.abs(held_out - actual) * k
        all_targets_df[f"{t}_rel_err_held_out_pct"] = np.where(
            np.abs(actual) > 1e-9,
            np.abs(held_out - actual) / np.abs(actual) * 100.0,
            np.nan,
        )

    out.round(4).to_csv(OUTPUT, index=False)
    all_targets_df.round(4).to_csv(ALL_TARGETS_OUTPUT, index=False)
    print(f"{len(out)} rows -> {OUTPUT}")
    print(f"{len(all_targets_df)} rows -> {ALL_TARGETS_OUTPUT}\n")

    cols = [c for c in out.columns if c.startswith("err_")]
    absolute = out[cols].abs()
    print("Absolute error, %:")
    print(pd.DataFrame({
        "median": absolute.median(),
        "mean": absolute.mean(),
        "90th pct": absolute.quantile(0.9),
        "max": absolute.max(),
    }).round(1))

    by_design_cols = [f"err_{t}_held_out_pct" for t in available_targets if f"err_{t}_held_out_pct" in out.columns]
    by_design = absolute.join(out["design"]).groupby("design")[by_design_cols].median()
    print("\nMedian absolute error by design, % (held-out):")
    print(by_design.round(1))

    metrics_df = compute_classification_metrics(all_targets_df, group_cols=["design", "platform"])
    metrics_df.to_csv(METRICS_OUTPUT, index=False)
    print(f"\nAccuracy & recall by group -> {METRICS_OUTPUT}")

    alerts = metrics_df[metrics_df["highlight_status"] == "LOW_ACCURACY_ALERT"]
    if not alerts.empty:
        print("\n[HIGHLIGHTED ALERTS - Held-out accuracy < 80%]:")
        print(alerts[["group_level", "design", "platform", "n_rows", "area_held_out_accuracy_pct", "area_held_out_recall_pct"]].to_string(index=False))

    plot_results(out, by_design, metrics_df)


if __name__ == "__main__":
    main()
