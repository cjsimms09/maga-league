# KEEPER DECISION WITH NABERS — surplus, best-draft, and the bias flag

_anchor: **FANTASYPROS** (MFL live: False) · flat-cost keeper model · 200 paired rooms · live keeper-need rule_

## The four candidates (board VORP = proj_mean − replacement)

| player | pos | proj | VORP | ADP | exp |
|---|---|---|---|---|---|
| Chase | WR | 257.3 | 86.97 | 3.0 | 5 |
| Henry | RB | 254.6 | 73.47 | 16.3 | 10 |
| Walker | RB | 255.2 | 74.09 | 15.7 | 4 |
| Nabers | WR | 195.5 | 25.2 | 6.6 | 2 |

## (A) Raw surplus — every slate, ranked

_surplus = Σ keeper VORP − Σ cost of the first k picks (103.91+62.08+36.2)_

| slate | keep | RB/WR kept | keeper VORP | surplus |
|---|---|---|---|---|
| Chase+Henry+Walker | 3 | 2/1 | 234.53 | **+32.3** |
| _(keep none)_ | 0 | 0/0 | 0 | **+0.0** |
| Chase+Walker | 2 | 1/1 | 161.06 | **-4.9** |
| Chase+Henry | 2 | 1/1 | 160.44 | **-5.5** |
| Chase+Walker+Nabers | 3 | 1/2 | 186.26 | **-15.9** |
| Chase+Henry+Nabers | 3 | 1/2 | 185.64 | **-16.6** |
| Chase | 1 | 0/1 | 86.97 | **-16.9** |
| Henry+Walker | 2 | 2/0 | 147.56 | **-18.4** |
| Henry+Walker+Nabers | 3 | 2/1 | 172.76 | **-29.4** |
| Walker | 1 | 1/0 | 74.09 | **-29.8** |
| Henry | 1 | 1/0 | 73.47 | **-30.4** |
| Chase+Nabers | 2 | 0/2 | 112.17 | **-53.8** |
| Walker+Nabers | 2 | 1/1 | 99.29 | **-66.7** |
| Henry+Nabers | 2 | 1/1 | 98.67 | **-67.3** |
| Nabers | 1 | 0/1 | 25.2 | **-78.7** |

## (B) The best *draft* — MC dollars, paired vs the current slate

| slate | E[$] | vs current (95% CI) | RB kept | RB drafted (mean, VORP) |
|---|---|---|---|---|
| Chase+Henry+Walker | 836 | — (control) | 2 | 2.33 @ -65.5 |
| Chase+Nabers+Walker | 744 | -92.2 [-118.38, -68.25] | 1 | 3.36 @ -63.1 |
| Chase+Henry+Nabers | 743 | -93.2 [-119.25, -69.25] | 1 | 3.36 @ -63.1 |
| Chase+Henry | 674 | -162.1 [-195.75, -130.75] | 1 | 3.1 @ -61.9 |

## The bias flag (Cory's hypothesis, applied to THIS decision)

- Nabers model VORP **25.2**; market-implied VORP (his ADP rank 7) **36.8** — model and market roughly agree.
- Breakeven to keep Nabers over **Walker**: VORP **74.09**; over **Henry**: VORP **73.47**.
- So even trusting the market over our model, Nabers' value does not reach the breakeven; the bias would have to be very large AND unshared by the market to flip it.

### Cross-sectional experience bias (model vs market)

| experience | n | VORP rank − ADP rank (+ = we rank below market) |
|---|---|---|
| rookie(0) | 152 | +33.9 |
| 2nd-yr(1) | 105 | -9.3 |
| 3rd-yr(2) | 85 | +22.1 |
| vet(3+) | 349 | -17.4 |

**Caveats:** anchor = FANTASYPROS; MFL not live yet, so ranked by FFC (source grade prefers MFL directionally — flagged, not yet wired to the live board) · surplus is flat-cost (top_picks_flat): keeping k forfeits your first k picks · MC dollars are the v1 proxy (proj-normal weeks + weekly-high + regular-season); rankings travel, absolute $ are harness-dependent · bias probe is model-vs-MARKET cross-sectional; a bias SHARED by model+market needs realized outcomes (Lab test #1) and BBM at scale (test #3)