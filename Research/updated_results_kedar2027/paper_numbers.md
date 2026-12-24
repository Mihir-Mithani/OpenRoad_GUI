# Numbers for the paper (generated 2026-12-24)

- Dataset: 177 usable runs, 12 designs, 4 platforms (sky130hd: 64, nangate45: 58, gf180: 33, asap7: 22).
- Protocol: leave-one-design-out; CIs from a bootstrap over designs.

## area
- Floorplan value only: 16.8% (95% CI 8.0-28.1), mean 18.9%, 90th percentile 36.7%, n=177
- Floorplan + ML: 12.0% (95% CI 9.4-14.7), mean 12.9%, 90th percentile 23.5%, n=177
- Gain of ML over the floorplan value: 4.8 points (95% CI -4.7 to 14.2)
- placement value as reported: 5.9% (95% CI 3.8-9.7), mean 6.9%, 90th percentile 14.1%, n=177
- placement + ML: 2.1% (95% CI 0.8-3.6), mean 2.8%, 90th percentile 6.5%, n=177
- cts value as reported: 0.6% (95% CI 0.2-1.1), mean 1.2%, 90th percentile 3.5%, n=177
- cts + ML: 0.5% (95% CI 0.2-0.7), mean 0.9%, 90th percentile 2.1%, n=177

## power
- Floorplan value only: 42.6% (95% CI 40.1-44.8), mean 44.6%, 90th percentile 60.0%, n=177
- Floorplan + ML: 6.8% (95% CI 3.8-23.8), mean 14.4%, 90th percentile 34.4%, n=177
- Gain of ML over the floorplan value: 35.7 points (95% CI 20.6 to 38.3)
- placement value as reported: 32.0% (95% CI 27.3-36.7), mean 33.2%, 90th percentile 55.2%, n=177
- placement + ML: 14.8% (95% CI 3.6-31.0), mean 19.3%, 90th percentile 47.4%, n=177
- cts value as reported: 0.9% (95% CI 0.4-1.3), mean 1.3%, 90th percentile 3.2%, n=177
- cts + ML: 1.1% (95% CI 0.6-1.5), mean 1.4%, 90th percentile 2.7%, n=177

## WNS error, % of the clock period
- floorplan: 6.4% (95% CI 3.9-9.5), mean 34.6%, 90th percentile 140.8%, n=177
- placement: 3.3% (95% CI 1.6-6.1), mean 5.2%, 90th percentile 10.9%, n=177
- cts: 0.6% (95% CI 0.3-0.9), mean 1.0%, 90th percentile 3.0%, n=177

## R2 on log scale (for comparison with the earlier paper)
   target  r2_floorplan_value_only  r2_held_out_model  std_of_log_target
 log-area                    0.988              0.996              2.400
log-power                    0.806              0.975              1.515
