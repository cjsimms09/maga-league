---
name: verify
description: "Prove a change to the MODEL works — the board, the engine, the projections, a weight, a study or a claim. Use after editing anything under draft/, and before any number from this directory is written into a register row, a ledger row, a commit message or a sentence to Cory."
user-invocable: true
---

# Verify — the model

The site being wrong is embarrassing. **The model being wrong is invisible**, which is worse: a bad number looks exactly like a good one, and the only thing standing between a wrong weight and Cory drafting on it is whether somebody checked.

---

## 1. Which gate your change needs

| you changed | run | takes |
|---|---|---|
| a WEIGHT or the engine | §2 | ~1s |
| anything the BOARD is built from | §3 | ~12min, run it in the background |
| a STUDY, backtest or claim | §4 | varies |
| a crosswalk / name matching | §5 | ~1s |
| a projection source or feed | §6 | ~3s |

---

## 2. A weight, or anything in `engine.js`

```bash
node draft/tests/baseline_regression.test.js      # live engine vs the FROZEN measured core
node draft/tools/weight_claim_sweep.js --control  # prose that quotes a weight the engine does not carry
```

**Read the constant, never the prose.** `public/js/draft/engine.js:826` is `MEASURED_WEIGHTS`. That is the only authority. A weight ruling has shipped and left the documentation quoting the old number **five separate times** in this repo — twice in `CLAUDE.md`, the file every session reads first, and once the same document asserted both values in two places. The sweep above exists because of that; run it, do not trust a paragraph.

---

## 3. The board

The nightly build runs the whole Python suite and then `gate_triage.py` sorts the failures. **Everything is BLOCKING by default.** A test is advisory only if it is named in `draft/tools/gate_triage.py:ADVISORY` *with a reason*, and the guard refuses the claim if the file reads `public/draft_data.json` — because a test that reads the board can refuse a publish for a board reason.

```bash
python3.13 -m pytest draft/tests -q -m "not repo_parity and not post_chain" -p no:cacheprovider
```

Twelve minutes. Start it in the background and do something else.

**Before you add a test under `draft/tests/`, know that you are arming a gate.** A new test with a careless assertion stops the Tuesday wire. Three of the four that blocked the board in December 2026 were assertions about the CALENDAR, not about the board:

- a fixture pinned `season_start = '2026-09-10'` so "week 9 is months away" — true in August, false from November;
- another asserted `=== 3` completed seasons;
- a third demanded the word `"behind"` in a drift message that had been split into three different messages fifteen months earlier.

**A fixture that asserts something about "the future" must COMPUTE the date, not type one.** And a fixture that needs a part-played season must BUILD one — zeroing the later weeks, never deleting them, because `money_grade` derives its paying-week count from the weeks it can see.

To check your own test's blast radius before pushing:

```bash
python3.13 -c "
import sys; sys.path.insert(0,'draft/tools')
import gate_triage as G
t='draft/tests/YOUR_TEST.py'
b,a,w = G.classify('FAILED '+t+'::whatever - x')
print('BLOCKING' if b else 'ADVISORY' if a else 'WORLD-STATE')"
```

`classify()` takes pytest's OUTPUT text, not a path — it is the only entry
point, and there is no per-file helper. ⚠️ **An earlier revision of this page
printed `G.classify_one(path)`, which does not exist**; it was written from
memory and never run. Every command on this page is now one I have executed in
this repo — if you add one, run it first (Rule 3f: the control is for the probe
you threw away, not just the tool you shipped).

---

## 4. A study, a backtest, a claim

Three things, in this order, and the first two are not optional:

1. **A known NEGATIVE.** A case the study must call null. Without it, "we found an effect" and "this code says yes to everything" are the same output. P3 and P4 both died here.
2. **A known POSITIVE.** A planted effect it must detect. Without it, a null is not evidence of absence — it is evidence of nothing.
3. **The distribution behind the number.** Four corrections in one evening came from quoting a single value that fit a story. `RB10` came off an eighteen-pick artifact when the real seat gives RB7; "the blend is thinnest at tight end" was true of 86 players of whom 85 had ADP over 200.

**Never read a fold another lane holds blind.** `draft/data/blind_folds.json` is the list; 2023 is P347's. The harness refuses it at the door — do not route around that.

**Pair against the shipped arm on the same seats.** An unpaired comparison of two noisy arms is a coin flip with extra steps. Report the CI; if it spans zero, say so in the same sentence as the point estimate.

---

## 5. A crosswalk — names, ids, sources

This is where the worst class of defect lives: **an id that resolves to a different man.**

```bash
python3.13 -m pytest draft/tests/test_crosswalk_position.py -q -p no:cacheprovider
```

Draft Sharks exports Caleb Williams as `"C Williams"`. An initials match bound his 324 points to **CJ Williams, a WR with ADP 950** — so the war room's WR column read VONA `0.0` at every one of Cory's twelve picks, because nobody drafts an ADP-950 player and he was therefore "still available" at the next pick too. One string, eleven zeros, and every per-source number beside it was right.

After any change to matching, re-derive and diff **one row at a time**:

```bash
python3.13 draft/tools/draftsharks_parse.py     # regenerates the crosswalk
# then diff against the previous artifact and account for EVERY changed row
```

The committed artifact was not reproducible from its own parser — regenerating with the *old* matcher still produced 13 lines of diff. Isolate what your change did from what was already drifted, or you will claim credit for both.

---

## 6. A projection source or feed

```bash
node draft/tests/proj_feed.test.js
node draft/tests/proj_source_authority.test.js
```

**A zero is not a projection.** `projections._rank_fallback` floors unpriced rows at exactly `20.0`, which is why the board once carried a projection for a retired player. A feed must distinguish *priced at zero*, *unpriced*, and *deliberately zeroed* — a weekly feed that prints `0` for a man on IR means "no number", and to someone setting a lineup that is the opposite instruction from "projected zero". Every zeroed row must name its reason.

---

## 7. The standing guards

```bash
node draft/tools/register_recheck_check.js     # findings past their recheck date
node draft/tools/prediction_ledger_check.js    # predictions past their grade date
node draft/tools/board_input_staleness.js      # board older than its own inputs
node draft/tools/commitments_check.js          # commitments whose date has passed
```

Run them **before** you start, so you know which red is yours.

`prediction_ledger_check` also fails when the OPEN backlog runs dry or nothing new has been asked in 14 days — **that is the learning loop stalling, and it is the one failure here that means the model has stopped improving.** On 2026-12-23 it had been 44 days.
