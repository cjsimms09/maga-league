# MEASURED COVARIANCE — Portfolio Doctrine, step 1

_Seasons 2021-2025 · our scoring (6-pt pass TD, half-PPR) · min 6 shared weeks_

| pair type | n | mean rho | median | p10 | p90 |
|---|---|---|---|---|---|
| same_team_qb_to_catcher | 1851 | 0.1761 | 0.2092 | -0.3452 | 0.6515 |
| same_team_catcher_to_catcher | 6593 | -0.0013 | -0.0294 | -0.4362 | 0.4832 |
| same_game_opposing | 0 | — | — | — | — |
| unrelated_baseline | 278262 | 0.0011 | -0.0168 | -0.4476 | 0.4837 |

## What each row is for

- **same_team_qb_to_catcher** — the classic stack — exp 6's modelled rho becomes measured here
- **same_team_catcher_to_catcher** — the cannibalisation question: do team-mates split one pie?
- **same_game_opposing** — no qualifying pairs
- **unrelated_baseline** — THE BASELINE. Without it a rho is a number, not a finding.

## THE NUMBER EXPERIMENT 6 ASSUMED

- exp 6 priced the stack family against a **modelled rho = 0.35**
- measured same-team QB->catcher rho: **0.1761**
- unrelated baseline: 0.0011  (excess over baseline: **0.175**)
- **reading: MODEL OVERSTATED the stack**

This is the comparison that converts the stack family from LEAN to evidence — or that shows the lean was priced off a rho the data does not support.

## Limitations, stated with the result

- A PLAYER-vs-OPPOSING-DST arm (spec §1) is NOT measured: nflverse weekly data does not carry team-defence scoring in the same table, so it needs a separate DST source. Named rather than approximated.
- SAME-BYE (spec §1's degenerate perfect correlation to zero) is not measured because it is not an empirical question — a bye is a structural zero, already handled by the bye term.
- Pair classification uses end-of-season team; the SAME-GAME arm uses per-week team so its join is correct for mid-season movers, but the same-team arms attribute a mover to his final club.
- Correlation of weekly POINTS is not the same as correlation of the quantity a portfolio cares about (weekly-high capture). This measures the input; pricing it is step 2.

**The comparison that matters:** the stack rows mean nothing except against `unrelated_baseline`. A same-team rho of 0.30 is only a finding if unrelated pairs sit near zero.
