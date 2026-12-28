# EXPERIMENT 34 — recommendation vs market (policy-level)

_35 real decisions across three seasons; our ordering =
walk-forward projected value. Underpowered by construction (n~41); an
inconclusive CI (spans zero) reads as the anchor binding HARDER, not looser._

**n by season: {'2026': 8, '2025': 8, '2024': 7, '2023': 12}** · realized source: {2026: 'harvest', 2025: 'harvest', 2024: 'nflverse', 2023: 'nflverse'}
_(a season marked `harvest` had its realized recovered from league_history players_points after nflverse's pbp rebuild was refused by cross-validation — roster-gated, so a mid-season drop is truncated.)_

## PRIMARY — rank correlation over the available pool

- our ordering: mean rho 0.31 CI (0.198, 0.404)
- market (ADP): mean rho 0.225 CI (0.152, 0.289)
- **difference (our - market): 0.086 CI [0.009, 0.161] -> BEAT** over 34 picks

## Top-N set value (realized pts, our set vs market set)

- top-5: our 268.044 vs market 171.411 (delta 96.633, beat)
- top-10: our 232.966 vs market 167.499 (delta 65.467, beat)

## The deviation-edge surface (hit rate = took beat ADP-preferred available)

### by FORGONE VALUE (primary) (projected pts given up)

- value(<=0): n=18 hit=0.333 mean_delta=24.214 CI [-2.168, 54.17] inconclusive
- near-zero: n=2 hit=1.0 mean_delta=40.35 CI [38.18, 42.52] beat ⚠THIN
- moderate: n=5 hit=0.4 mean_delta=-5.38 CI [-23.1, 15.28] inconclusive ⚠THIN
- large: n=8 hit=0.5 mean_delta=-75.02 CI [-163.207, 6.212] inconclusive

### by ADP DISTANCE (comparison — which unit predicts better is a finding) (spots)

- <5: n=26 hit=0.308 mean_delta=-16.913 CI [-53.326, 15.715] inconclusive
- 5-15: n=5 hit=0.8 mean_delta=37.344 CI [-1.776, 95.16] inconclusive ⚠THIN
- 15-30: n=1 hit=1.0 mean_delta=50.3 CI [nan, nan] inconclusive ⚠THIN
- >30: n=3 hit=0.333 mean_delta=-7.46 CI [-77.98, 76.4] inconclusive ⚠THIN

### by ROUND / remaining-picks decay (round band)

- r1-3: n=4 hit=0.75 mean_delta=49.03 CI [3.55, 112.5] beat ⚠THIN
- r4-7: n=13 hit=0.538 mean_delta=9.915 CI [-1.929, 22.338] inconclusive
- r8-11: n=11 hit=0.364 mean_delta=12.002 CI [-29.771, 57.018] inconclusive
- r12+: n=7 hit=0.0 mean_delta=-97.449 CI [-191.926, -15.886] lost ⚠THIN

### by MARKET DISPERSION (ADP stdev)

- unanimous: n=5 hit=0.6 mean_delta=17.004 CI [2.1, 31.912] beat ⚠THIN
- mid: n=16 hit=0.312 mean_delta=-13.15 CI [-53.351, 22.655] inconclusive
- contested: n=14 hit=0.429 mean_delta=-7.123 CI [-64.674, 42.419] inconclusive

### tier-cliff proximity

- crosses cliff: n=0 hit=None (tiers omitted this run -> expect thin/empty; measured tiers are exp 36)
- within tier:  n=0 hit=None

## Caveats

- pbp unavailable for [2025, 2026] (NameError); those seasons stay skipped
- 2026: nflverse realized unavailable (pbp rebuild refused by cross-validation on 2024 — the gate working); RECOVERED from the harvest (league_history players_points, season totals, 257 players; roster-gated so a mid-season drop is truncated).
- 2025: nflverse realized unavailable (pbp rebuild refused by cross-validation on 2024 — the gate working); RECOVERED from the harvest (league_history players_points, season totals, 254 players; roster-gated so a mid-season drop is truncated).

## What this does NOT settle

Correct cost accounting on unvalidated projections is still unvalidated: if our
player evaluations are wrong, a correctly-priced deviation is still wrong. That is
exp 33's job. And the composite-ordering variant (E.recommend, not just projections)
is a labelled follow-up needing the JS replay path.
