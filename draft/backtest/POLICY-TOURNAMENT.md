# EXPERIMENT 2 — AUTO-ADJUSTER POLICY TOURNAMENT

_120 paired rooms · control: hand-designed defaults · **H1 beats all three rivals: NO**_

## §5 — phase shapes (the comparative test)

| policy | edge $ | 95% CI | beats defaults |
|---|---|---|---|
| h1_phase | -118.54 | [-160.42, -82.29] | no |
| uniform_boom | -142.92 | [-186.67, -101.25] | no |
| floor_heavy | -163.33 | [-212.29, -119.38] | no |

### Per-phase optima (with intervals — read H1's shape off these)

| phase | ceiling weight | edge $ | 95% CI | verdict |
|---|---|---|---|---|
| core | 0.0 | +24.79 | [-12.92, 63.33] | no evidence of a shift |
| core | 0.25 | +289.17 | [224.38, 354.79] | BETTER than default |
| core | 0.5 | +0.00 | [0.0, 0.0] | no evidence of a shift |
| core | 1.0 | -41.88 | [-74.58, -14.58] | WORSE than default |
| core | 2.0 | -31.88 | [-64.58, -0.62] | WORSE than default |
| endgame | 0.0 | +14.38 | [-12.71, 41.04] | no evidence of a shift |
| endgame | 0.5 | -71.46 | [-105.62, -40.21] | WORSE than default |
| endgame | 1.0 | -111.88 | [-148.96, -77.29] | WORSE than default |
| endgame | 2.0 | -118.54 | [-158.54, -78.96] | WORSE than default |
| endgame | 3.0 | -116.46 | [-157.29, -79.17] | WORSE than default |

## §6 — conditional rules (state → setting → edge → confidence)

_conditional null p95 = **$107.18** (the null mines the SAME policy×state grid over permuted state labels — 60 draws). State coverage: run_pressure=40 rooms, rb_drain_early=32 rooms, thin_board_early=64 rooms_

| state | setting | edge $ (in-state) | in−out | 95% CI | n | disposition |
|---|---|---|---|---|---|---|
| thin_board_early | floor_heavy | -126.95 | +77.96 | [-178.52, -80.86] | 64 | LEAN → manual-override cheat sheet, never automated |
| thin_board_early | uniform_boom | -112.89 | +64.34 | [-166.8, -64.84] | 64 | LEAN → manual-override cheat sheet, never automated |
| thin_board_early | h1_phase | -98.83 | +42.24 | [-150.39, -54.69] | 64 | LEAN → manual-override cheat sheet, never automated |
| run_pressure | floor_heavy | -176.25 | -19.38 | [-256.25, -106.25] | 40 | LEAN → manual-override cheat sheet, never automated |
| rb_drain_early | uniform_boom | -160.16 | -23.51 | [-233.59, -88.28] | 32 | LEAN → manual-override cheat sheet, never automated |
| run_pressure | uniform_boom | -160.62 | -26.56 | [-245.0, -86.25] | 40 | LEAN → manual-override cheat sheet, never automated |
| run_pressure | h1_phase | -138.75 | -30.31 | [-211.88, -74.38] | 40 | LEAN → manual-override cheat sheet, never automated |
| rb_drain_early | h1_phase | -142.97 | -33.31 | [-208.59, -79.69] | 32 | LEAN → manual-override cheat sheet, never automated |
| rb_drain_early | floor_heavy | -191.41 | -38.28 | [-271.09, -118.75] | 32 | LEAN → manual-override cheat sheet, never automated |

### Pre-registered expectation (written before reading this run's rows)

After the guard, surviving conditional rules will be **FEW** and their per-state n **small** — most land INSUFFICIENT-N or LEAN. The likeliest robust findings are one or two rules around the **run-response** and **my-turn-adjacency** states, where incidence genuinely varies room to room. **A short list of real conditions beats a long list of costumed globals**, and a run that produces zero shipping rules is the guard working, not the experiment failing.

**Caveats:** v1 money proxy (proj-normal weeks, weekly-high+RS; playoff $ excluded) · paired rooms + paired weekly luck; predicted opponent slates · the null MINES CONDITIONS TOO (permuted state labels, same grid) · September quantile re-run pre-registered; nothing installs itself

_Every candidate state is computed from board/roster/pick state at the instant of the pick — machine-detectability is structural here, not a claim. Rules clearing the conditional null still need held-out validation and a cited robot scenario (fires in its trigger state and ONLY there) before entering Auto._