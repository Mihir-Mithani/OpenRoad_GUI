import numpy as np
PLATFORMS = ["asap7", "gf180", "nangate45", "sky130hd"]

def ppa_features(synth, fp, clk, util, aspect, density, platform):
    area = synth["synth__design__instance__area__stdcell"]
    x = [np.log(synth["synth__design__instance__count__stdcell"]),
         np.log(area), util, aspect, density,      # np.nan if not set
         np.log(fp["floorplan__power__total"]),
         fp["floorplan__timing__setup__ws"] / clk,
         np.log(fp["floorplan__design__instance__area"] / area)]
    x = [-1 if np.isnan(v) else v for v in x]
    return x + [float(platform == p) for p in PLATFORMS]
