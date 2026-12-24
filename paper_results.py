"""Regenerate every number, table and figure for the paper from the raw ORFS reports.

Run from the repo root, either as a module (file in openroad_gui/intelligence/training/):
    python -m openroad_gui.intelligence.training.paper_results
or directly (file in the repo root):
    python paper_results.py
Everything lands in ./paper_results/ . Quote numbers only from there.

Protocol: leave-one-design-out (each design is predicted by a model that never saw it);
confidence intervals come from a bootstrap that resamples whole designs.
Area/power error = |predicted - actual| / actual. Timing error = |WNS stage - WNS final|
as a % of the clock period, with WNS = min(0, worst setup slack).
"""
from __future__ import annotations

import faulthandler
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # avoids OpenMP clashes on macOS
faulthandler.enable()  # if it still crashes, Python prints the line that did it

import argparse
import importlib.util
import sys
import types
import json
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import (ExtraTreesRegressor, GradientBoostingRegressor,
                              RandomForestRegressor)
from sklearn.model_selection import LeaveOneGroupOut

if "openroad_gui.intelligence" not in sys.modules:  # its __init__ loads PyTorch, which this script does not need
    _spec = importlib.util.find_spec("openroad_gui")
    _pkg = types.ModuleType("openroad_gui.intelligence")
    _pkg.__path__ = [str(Path(_spec.submodule_search_locations[0]) / "intelligence")]
    sys.modules["openroad_gui.intelligence"] = _pkg

from openroad_gui.intelligence.data import build_ppa_dataset as builder
from openroad_gui.intelligence.data.ppa_features import read_clock

warnings.filterwarnings("ignore")
STAGES = {"floorplan": ("2_1_floorplan.json", "floorplan"),
          "placement": ("3_5_place_dp.json", "detailedplace"),
          "cts": ("4_1_cts.json", "cts")}
SHORT = {"floorplan": "fp", "placement": "pl", "cts": "ct"}
SEED, N_BOOT = 0, 1000


# ------------------------------------------------------------------ data
def stage_values(run: Path, stage: str):
    name, prefix = STAGES[stage]
    path = next(iter(sorted(run.rglob(name))), None)
    if not path:
        return None
    j = json.loads(path.read_text())
    vals = [j.get(f"{prefix}__design__instance__area"), j.get(f"{prefix}__power__total"),
            j.get(f"{prefix}__timing__setup__ws")]
    if any(v is None for v in vals) or abs(vals[2]) >= 1e20:
        return None
    return vals


def load_all(reports: Path) -> pd.DataFrame:
    builder.REPORTS = reports
    rows = []
    for report in sorted(reports.rglob("6_report.json")):
        base = builder.load_run(report)
        if not base:
            continue
        run = report.parent.parent
        run = run.parent if run.name == "logs" else run
        sdc = next(iter(sorted(run.rglob("constraint.sdc"))), None)
        row = dict(base, run=str(run.relative_to(reports)), clk=read_clock(sdc.read_text()),
                   final_ws=json.loads(report.read_text())["finish__timing__setup__ws"])
        for stage, tag in SHORT.items():
            vals = stage_values(run, stage)
            for key, v in zip(("area", "power", "ws"), vals or (np.nan,) * 3):
                row[f"{tag}_{key}"] = v
        rows.append(row)
    df = pd.DataFrame(rows)
    base_cols = [c for c in df.columns if c.startswith("x")] + ["design", "platform", "fp_area",
                                                                   "fp_power", "area", "power"]
    return df.drop_duplicates(subset=base_cols).reset_index(drop=True)


# ------------------------------------------------------------------ models
def make_model(target: str):  # same choices as train_ppa.py
    if target == "area":
        return RandomForestRegressor(300, min_samples_leaf=3, random_state=SEED)
    return ExtraTreesRegressor(300, min_samples_leaf=3, random_state=SEED)


def held_out(X, y, groups, make):
    pred = np.zeros(len(y))
    for tr, te in LeaveOneGroupOut().split(X, groups=groups):
        pred[te] = make().fit(X[tr], y[tr]).predict(X[te])
    return pred


def pct(pred, actual):
    return np.abs(pred - actual) / actual * 100


def r2(y, p):
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def bootstrap_medians(errors: dict, designs, rng):
    """Resample whole designs; the same draw is used for every method (paired)."""
    names = np.unique(designs)
    groups = {m: {d: e[designs == d] for d in names} for m, e in errors.items()}
    out = {m: np.empty(N_BOOT) for m in errors}
    for b in range(N_BOOT):
        pick = rng.choice(names, len(names))
        for m in errors:
            out[m][b] = np.median(np.concatenate([groups[m][d] for d in pick]))
    return out


def summarise(metric, method, err, designs, boot):
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return dict(metric=metric, method=method, n=len(err), designs=len(np.unique(designs)),
                median_pct=np.median(err), ci95_low=lo, ci95_high=hi, mean_pct=err.mean(),
                p90_pct=np.quantile(err, 0.9), max_pct=err.max())


# ------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", type=Path, default=builder.REPORTS)
    ap.add_argument("--out", type=Path, default=Path("paper_results"))
    ap.add_argument("--lightgbm", action="store_true", help="also compare LightGBM (can crash on some Macs)")
    a = ap.parse_args()
    a.out.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)

    df = load_all(a.reports)
    df.to_csv(a.out / "dataset_full.csv", index=False)
    feats = [c for c in df.columns if c.startswith("x")]
    Xb, groups = df[feats].to_numpy(), df["design"].to_numpy()
    print(f"{len(df)} usable runs, {df.design.nunique()} designs, {df.platform.nunique()} platforms")

    summary, per_row = [], pd.DataFrame({"run": df.run, "design": df.design, "platform": df.platform})
    boots = {}
    for target in ("area", "power"):
        actual = df[target].to_numpy()
        errs = {}
        for stage, tag in SHORT.items():
            ok = df[f"{tag}_area"].notna().to_numpy()
            if ok.sum() < 20:
                continue
            raw = df[f"{tag}_{target}"].to_numpy()[ok]
            X = Xb[ok]
            if stage != "floorplan":  # later stages also see how far they moved from the floorplan
                X = np.column_stack([X, np.log(df[f"{tag}_area"][ok] / df.fp_area[ok]),
                                     np.log(df[f"{tag}_power"][ok] / df.fp_power[ok]),
                                     df[f"{tag}_ws"][ok] / df.clk[ok]])
            pred = raw * np.exp(held_out(X, np.log(actual[ok] / raw), groups[ok],
                                         lambda: make_model(target)))
            print(f"  {target}, {stage} stage done", flush=True)
            errs[f"{stage}: value as reported"] = (pct(raw, actual[ok]), ok)
            errs[f"{stage}: + ML correction"] = (pct(pred, actual[ok]), ok)
            if stage == "floorplan":
                per_row[f"{target}_pred_held_out"] = pred
                per_row[f"{target}_floorplan"] = raw
                per_row[f"{target}_actual"] = actual
        for method, (e, ok) in errs.items():
            b = bootstrap_medians({method: e}, groups[ok], rng)[method]
            summary.append(summarise(target, method, e, groups[ok], b))
            boots[(target, method)] = b
        e1, ok1 = errs["floorplan: value as reported"]
        e2, _ = errs["floorplan: + ML correction"]
        paired = bootstrap_medians({"base": e1, "ml": e2}, groups[ok1], rng)
        gain = paired["base"] - paired["ml"]
        summary.append(dict(metric=target, method="gain of ML over floorplan value (median, points)",
                            n=len(e1), median_pct=np.median(e1) - np.median(e2),
                            ci95_low=np.percentile(gain, 2.5), ci95_high=np.percentile(gain, 97.5)))
        boots[(target, "paired")] = paired

    clk = df.clk.to_numpy()
    wns_final = np.minimum(0, df.final_ws.to_numpy())
    for stage, tag in SHORT.items():
        ok = df[f"{tag}_ws"].notna().to_numpy()
        if ok.sum() < 20:
            continue
        e = np.abs(np.minimum(0, df[f"{tag}_ws"].to_numpy()[ok]) - wns_final[ok]) / clk[ok] * 100
        b = bootstrap_medians({"w": e}, groups[ok], rng)["w"]
        summary.append(summarise("wns (% of clock)", f"{stage}: value as reported", e, groups[ok], b))
        boots[("wns", stage)] = b
        if stage == "floorplan":
            per_row["wns_err_pct_of_clock"] = e
    S = pd.DataFrame(summary)
    S.round(2).to_csv(a.out / "table_main_results.csv", index=False)

    # R2 on the log scale, for comparison with the original paper
    r2rows = []
    for t in ("area", "power"):
        y = np.log(per_row[f"{t}_actual"])
        r2rows.append(dict(target=f"log-{t}", r2_floorplan_value_only=r2(y, np.log(per_row[f"{t}_floorplan"])),
                           r2_held_out_model=r2(y, np.log(per_row[f"{t}_pred_held_out"])),
                           std_of_log_target=y.std()))
    pd.DataFrame(r2rows).round(3).to_csv(a.out / "table_r2_log_scale.csv", index=False)

    # per design and per platform (floorplan stage)
    for key, name in (("design", "table_per_design.csv"), ("platform", "table_per_platform.csv")):
        g = per_row.assign(**{f"{t}_{k}_err": pct(per_row[f"{t}_{src}"], per_row[f"{t}_actual"])
                              for t in ("area", "power")
                              for k, src in (("floorplan_only", "floorplan"), ("ml", "pred_held_out"))})
        cols = [c for c in g if c.endswith("_err")] + ["wns_err_pct_of_clock"]
        out = g.groupby(key)[cols].median().round(1).join(g.groupby(key).size().rename("runs"))
        out.to_csv(a.out / name)

    print("comparing models ...", flush=True)
    # model comparison (floorplan stage, same protocol)
    models = {"ExtraTrees": lambda: ExtraTreesRegressor(300, min_samples_leaf=3, random_state=SEED),
              "RandomForest": lambda: RandomForestRegressor(300, min_samples_leaf=3, random_state=SEED),
              "GradientBoosting": lambda: GradientBoostingRegressor(
                  learning_rate=0.05, n_estimators=300, max_depth=3, subsample=0.8, random_state=SEED)}
    try:
        if not a.lightgbm:
            raise ImportError
        from lightgbm import LGBMRegressor
        models["LightGBM"] = lambda: LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                                                   min_child_samples=5, random_state=SEED, verbose=-1)
    except ImportError:
        pass
    comp = []
    for t in ("area", "power"):
        for name, mk in models.items():
            p = df[f"fp_{t}"].to_numpy() * np.exp(held_out(Xb, np.log(df[t] / df[f"fp_{t}"]).to_numpy(), groups, mk))
            e = pct(p, df[t].to_numpy())
            comp.append(dict(target=t, model=name, median_pct=np.median(e), mean_pct=e.mean(),
                             p90_pct=np.quantile(e, 0.9)))
    pd.DataFrame(comp).round(2).to_csv(a.out / "table_model_comparison.csv", index=False)

    # dataset and failures (new runner writes run_metadata.json; older sweeps have it too)
    usable = df.groupby(["platform", "design"]).size().rename("usable_runs").reset_index()
    usable.to_csv(a.out / "table_dataset.csv", index=False)
    status, codes = [], {}
    for meta in a.reports.rglob("run_metadata.json"):
        j = json.loads(meta.read_text())
        status.append(dict(platform=j.get("platform"), design=j.get("design"), status=j.get("status")))
        log = meta.parent / "orfs_console.log"
        if j.get("status") in ("failed", "timeout", "timed_out") and log.is_file():
            text = log.read_text(errors="replace")
            found = set(re.findall(r"\[ERROR ([A-Z]+-\d+)\]", text))
            if "ABC failed with status" in text:
                found.add("ABC crash (yosys)")
            for c in found or {"other / no error code"}:
                codes.setdefault(c, []).append(f"{j.get('platform')}/{j.get('design')}")
    if status:
        (pd.DataFrame(status).pivot_table(index=["platform", "design"], columns="status", aggfunc="size",
                                          fill_value=0).to_csv(a.out / "table_run_status.csv"))
        pd.DataFrame([dict(error=c, runs=len(v), designs=", ".join(sorted(set(v))))
                      for c, v in sorted(codes.items(), key=lambda kv: -len(kv[1]))]
                     ).to_csv(a.out / "table_failure_causes.csv", index=False)

    print("drawing figures ...", flush=True)
    # figures
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib missing: tables written, figures skipped")
        plt = None
    if plt:
        colors = {p: c for p, c in zip(sorted(df.platform.unique()), plt.rcParams["axes.prop_cycle"].by_key()["color"])}
        fig, ax = plt.subplots(1, 2, figsize=(10, 4.5))
        for axis, t, u in zip(ax, ("area", "power"), ("um2", "W")):
            for p in colors:
                m = (per_row.platform == p).to_numpy()
                axis.scatter(per_row[f"{t}_actual"][m], per_row[f"{t}_pred_held_out"][m], s=14, label=p, color=colors[p])
            lim = [per_row[f"{t}_actual"].min() * 0.8, per_row[f"{t}_actual"].max() * 1.25]
            axis.plot(lim, lim, "k--", lw=1)
            axis.set(xscale="log", yscale="log", xlabel=f"actual {t} ({u})", ylabel=f"predicted {t} ({u}), held-out design")
        ax[0].legend(fontsize=8)
        fig.tight_layout(); fig.savefig(a.out / "fig_pred_vs_actual.png", dpi=200); plt.close(fig)

        pdsn = pd.read_csv(a.out / "table_per_design.csv", index_col=0)
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
        for axis, t in zip(ax, ("area", "power")):
            pdsn[[f"{t}_floorplan_only_err", f"{t}_ml_err"]].plot.barh(ax=axis, width=0.8)
            axis.set(title=f"{t}: median error by held-out design", xlabel="median error (%)")
            axis.legend(["floorplan value only", "with ML correction"], fontsize=8)
        fig.tight_layout(); fig.savefig(a.out / "fig_error_by_design.png", dpi=200); plt.close(fig)

        fig, ax = plt.subplots(1, 3, figsize=(12, 4))
        for axis, metric in zip(ax, ("area", "power", "wns (% of clock)")):
            for method, off, c in (("value as reported", -0.18, "tab:gray"), ("+ ML correction", 0.18, "tab:blue")):
                sub = S[(S.metric == metric) & S.method.str.endswith(method)]
                x = [list(SHORT).index(m.split(":")[0]) + off for m in sub.method]
                axis.bar(x, sub.median_pct, 0.34, yerr=[sub.median_pct - sub.ci95_low, sub.ci95_high - sub.median_pct],
                         color=c, label=method, capsize=3)
            axis.set(xticks=range(3), xticklabels=list(SHORT), title=f"{metric}: median error (%)")
        ax[0].legend(fontsize=8)
        fig.tight_layout(); fig.savefig(a.out / "fig_stage_progression.png", dpi=200); plt.close(fig)

        fig, ax = plt.subplots(1, 2, figsize=(10, 4))
        for axis, t in zip(ax, ("area", "power")):
            pr = boots[(t, "paired")]
            axis.hist(pr["base"], 40, alpha=0.6, label="floorplan value only")
            axis.hist(pr["ml"], 40, alpha=0.6, label="with ML correction")
            axis.set(title=f"{t}: design-level bootstrap of the median error", xlabel="median error (%)")
        ax[0].legend(fontsize=8)
        fig.tight_layout(); fig.savefig(a.out / "fig_bootstrap.png", dpi=200); plt.close(fig)

        fig, axis = plt.subplots(figsize=(8, 4))
        u = usable.assign(label=usable.platform + "/" + usable.design)
        axis.barh(u.label, u.usable_runs, color=[colors[p] for p in u.platform])
        axis.set(xlabel="usable runs")
        fig.tight_layout(); fig.savefig(a.out / "fig_dataset.png", dpi=200); plt.close(fig)

    # every headline number in one place
    def row(metric, method):
        r = S[(S.metric == metric) & (S.method == method)].iloc[0]
        return f"{r.median_pct:.1f}% (95% CI {r.ci95_low:.1f}-{r.ci95_high:.1f}), mean {r.mean_pct:.1f}%, 90th percentile {r.p90_pct:.1f}%, n={int(r.n)}"
    lines = [f"# Numbers for the paper (generated {pd.Timestamp.now():%Y-%m-%d})", "",
             f"- Dataset: {len(df)} usable runs, {df.design.nunique()} designs, {df.platform.nunique()} platforms "
             f"({', '.join(f'{p}: {n}' for p, n in df.platform.value_counts().items())}).",
             "- Protocol: leave-one-design-out; CIs from a bootstrap over designs."]
    for t in ("area", "power"):
        lines += ["", f"## {t}",
                  f"- Floorplan value only: {row(t, 'floorplan: value as reported')}",
                  f"- Floorplan + ML: {row(t, 'floorplan: + ML correction')}"]
        g = S[(S.metric == t) & S.method.str.startswith("gain")].iloc[0]
        lines.append(f"- Gain of ML over the floorplan value: {g.median_pct:.1f} points (95% CI {g.ci95_low:.1f} to {g.ci95_high:.1f})")
        for stage in ("placement", "cts"):
            if (S.method == f"{stage}: value as reported").any():
                lines += [f"- {stage} value as reported: {row(t, f'{stage}: value as reported')}",
                          f"- {stage} + ML: {row(t, f'{stage}: + ML correction')}"]
    lines += ["", "## WNS error, % of the clock period"]
    for stage in SHORT:
        if (S.method == f"{stage}: value as reported").any() and (S.metric == "wns (% of clock)").any():
            lines.append(f"- {stage}: {row('wns (% of clock)', f'{stage}: value as reported')}")
    r2table = pd.DataFrame(r2rows).round(3)
    try:
        r2text = r2table.to_markdown(index=False)
    except ImportError:  # tabulate not installed
        r2text = r2table.to_string(index=False)
    lines += ["", "## R2 on log scale (for comparison with the earlier paper)", r2text]
    (a.out / "paper_numbers.md").write_text("\n".join(lines) + "\n")
    print((a.out / "paper_numbers.md").read_text())
    print("files:", ", ".join(sorted(p.name for p in a.out.iterdir())))


if __name__ == "__main__":
    main()
