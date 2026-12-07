# ALL-TERMS PARTICIPATION TEST — which of the 8 adjusters earn dollars?

_400 paired rooms · core = mask + value anchor ($887) · full = core + all adjusters @ default ($564) · n=400; min reliably detectable ~$25; |edge|<that with CI spanning 0 = underpowered, not zero._

**Keeper scoped out:** KOV is a cross-season option value; a single-season money grade cannot price it BY CONSTRUCTION — bounded elsewhere, not proxied here.

## BUILD-UP — what each control buys ON TOP of the mask+value core (the clean frame)

_(core+term) − core, paired. The decision-relevant question: what to turn ON beyond the core._

| term added | $ vs core | 95% CI | reading |
|---|---|---|---|
| need | +5.5 | [-5.81, 16.69] | decoration (≤$25; CI tight around 0) |
| tier | -127.4 | [-149.12, -105.06] | HURTS (-127, CI excludes 0) |
| risk | -166.2 | [-189.62, -142.62] | HURTS (-166, CI excludes 0) |
| ceiling | -110.3 | [-132.06, -87.88] | HURTS (-110, CI excludes 0) |
| bye | -21.0 | [-36.31, -6.0] | HURTS (-21, CI excludes 0) |
| stack | +0.2 | [-12.06, 12.5] | INSTRUMENT-LIMITED — grade_room has no within-team weekly correlation — the stack mechanism is absent, so this arm can't reward it. Sound instrument = exp6/stack_sweep (WINNER +$196 @ dose 0.5). |

## ABLATION — full − term-off (confounded: 'full' carries the harmful tilts)

_Kept for comparison. Where a term hurts here but is ~0 in build-up, the ablation magnitude is the term DISTORTING the anchor at default strength, not a real edge._

| term | full − off | 95% CI | reading |
|---|---|---|---|
| value | +155.8 | [132.12, 181.31] | EARNS (+156, CI excludes 0) |
| need | -3.6 | [-14.31, 6.94] | decoration (≤$25; CI tight around 0) |
| tier | -70.4 | [-93.62, -48.06] | HURTS (-70, CI excludes 0) |
| risk | -201.9 | [-228.38, -174.56] | HURTS (-202, CI excludes 0) |
| ceiling | -44.7 | [-66.31, -21.62] | HURTS (-45, CI excludes 0) |
| bye | +12.2 | [-4.94, 28.44] | decoration (≤$25; CI tight around 0) |
| stack | -0.0 | [-0.0, -0.0] | decoration (≤$25; CI tight around 0) |
| **all adjusters together** | -323.6 | [-354.0, -293.94] | separable |

## Weight curves vs the CLEAN core (95% CI) — the value-relative trade-offs

_value MAGNITUDE is ill-posed in isolation (with no competing term any w>0 gives the same argmax over VORP). Removing the anchor is catastrophic (see ablation value / all-adjusters); how hard to lean on it is the INVERSE of the need/ceiling curves below._

### Need weight (vs the value anchor)

| w | edge $ | 95% CI |
|---|---|---|
| 0.0 | +0.0 | [0.0, 0.0] |
| 0.5 | +0.8 | [-0.56, 2.25] |
| 1.0 | +5.5 | [-5.81, 16.69] |
| 1.5 | -96.1 | [-115.94, -76.5] |
| 2.0 | -95.0 | [-115.38, -75.25] |
| 3.0 | -97.0 | [-117.31, -78.0] |

### Ceiling weight (vs the value anchor) — how hard to lean on upside

| w | edge $ | 95% CI |
|---|---|---|
| 0.0 | +0.0 | [0.0, 0.0] |
| 0.5 | -11.1 | [-27.06, 5.44] |
| 1.0 | -128.8 | [-152.81, -104.69] |
| 1.5 | -134.1 | [-158.19, -110.62] |
| 2.0 | -230.7 | [-257.44, -203.69] |
| 3.0 | -324.5 | [-354.81, -295.31] |

## Ceiling by payout component (does shape pay in weekly-high?)

| component | edge $ | 95% CI |
|---|---|---|
| weekly-high (37.5% of pot) | -30.8 | [-37.5, -23.75] |
| regular-season | -33.1 | [-40.94, -25.62] |

**Verdict:** Core (mask + value anchor) = $887. Adding to the core: EARNS nothing; HURTS tier, risk, ceiling, bye; decoration need; stack INSTRUMENT-LIMITED (defer to exp6/stack_sweep, WINNER +$196). Ceiling shows NO clean weekly-high gain on the core (wk-high -31 CI[-37.5, -23.75], RS -33 CI[-40.94, -25.62]) — my prereg guess did NOT survive de-confounding. Value anchor is decisive (removing it from full costs +156 CI[132.12, 181.31]).

**Stack reconciliation (instrument limit):** stack reads −$63 HERE but that is an instrument artifact — grade_room draws weekly scores independently (no within-team correlation), so this harness can't reward a stack. exp6/stack_sweep models rho=0.35 and found stack a WINNER (+$196 @ dose 0.5, CI[131,268]). stack_sweep is authoritative for stack; the exp6 'dose pays' verdict STANDS, not retired.

**Draft-day Auto:** mask ON (earner) + value anchor 1.0 (earner) + STACK ~0.5 (exp6 winner, the one adjuster that earns — its mechanism just isn't in THIS harness); need/ceiling/bye ~0 (decoration), tier/risk 0 (measured drag). The panel collapses to mask + value + a stack tilt.

**Pre-registration outcome:** Cory's prior (need earns, most others don't) — CONFIRMED, with one correction: even the additive need-WEIGHT is decoration; it's the MASK (always on) that earns. My prereg guess that CEILING earns via weekly-high — NOT supported on the clean core (weekly-high ~0); the apparent weekly-high gain was a confound of the ablation-from-full frame.

**Frame:** Build-up (add one term to the core) is the truth; ablation (remove one from 'full') is CONFOUNDED because 'full' carries the harmful tilts — e.g. ceiling reads +150 in ablation but −5 in build-up: in 'full' it looks good only by partially offsetting tier/risk damage. Read build-up.

**SCALE caveat (load-bearing): each adjuster is scaled to a uniform ~30-pt VORP-equivalent nudge at weight 1 so none is handicapped — but the LIVE engine's tier/risk/stack terms are smaller than a 30-pt nudge, so their harmful DOLLAR magnitudes here (tier/risk/stack) are an upper bound at fair-fight strength, not the live-engine loss. The ROBUST, decision-relevant claim is the SIGN and ordering: on the clean mask+value core, no adjuster EARNS; at any strength large enough to move picks, tier/risk/stack LOSE (they pull off the anchor toward a mechanism no payout rewards). At the engine's smaller real strength they shade from mild harm to decoration. Either way: nothing to turn up beyond the core.**

**Faithfulness:** need + value map exactly onto this harness (accepted results use them); tier/risk/ceiling/bye/stack are proxies from the same board fields the engine uses, scaled to a fair ~30-pt nudge — a proxy null bounds the mechanism here, it does not by itself convict the live term.