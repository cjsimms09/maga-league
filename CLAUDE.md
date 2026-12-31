# Every session starts here

## 📅 THE ERA CHANGED — read this before anything below (relay, 2026-08-26)

**The draft happened 2026-08-22. Much of this file below this banner is draft-week
state, kept as history with corrections riding in place — do not act on a
draft-week instruction without checking its date.** What governs NOW:

* **⭐ "GO" IS A WORKFLOW (Cory, 08-30) — `GO-RUNBOOK.md` + `draft/tools/go_status.py`:** the
  sweep every session runs first; its red list is the agenda.
* **THE SEASON RULING (Cory, 08-24, `ROUTES.md` top):** in-season tools, capture
  everything, make the model better, find edge — **and keep making the site
  better for owners** (his same-day amendment, verbatim: *"no, dont stop doing
  things that make site better for owners.... thats importnat to"*).
* **⭐ READ `DRAFT-2026-LESSONS.md`** — 18 measured lessons; the build plan with
  owners and dates is `DRAFT-2027-PROGRAM.md` §7.
* **`LEARNING-CONSTITUTION.md` is RATIFIED (Cory, 08-25)** — the Tier-0/1/2
  change-control taxonomy is live authority: any change that alters a number or
  the ordering/defaults/salience of a decision surface has a tier; check before
  shipping.
* **The audit rhythm:** Wednesday register audits (worksheet pattern:
  `draft/audit/WEDNESDAY-AUDIT-*.md`); the ledger gates run in CI and are green —
  keep them that way. First blend grade vs Cory's edge bar: **09-15**.
* **⛔ STANDING RULING — NO PAID PROPS, NO ODDS API, EVER AGAIN. Cory, 2026-09-01, verbatim: *"We don't need odds api remember!! ... We get free props from bovada, ball don't lie, etc!! Why can this never get fixed."*** It kept coming back because his 08-26 yes-to-the-cron plus "one month" was filed as an OPEN decision with a date (register 421, the runbook's standing dates, A21), and the GO sweep surfaced it every day until someone re-asked him. **A ruling is written HERE, closed, or it is not a ruling.** Consequences executed 09-01: `weekly-props-fetch.yml` schedule REMOVED (dispatch-only; the paid key is never renewed and nothing waits on 09-14); the props arm (P354, plan ①) is built on FREE sources — **Underdog, measured 09-02: game-week lines for every needed market across all 16 games, keyless (`free_props_census_2026.json`)** — with Bovada as the Thursday complement (P299) — **the writer is live: `free-props-writer.yml` wrote week 1 on 09-02, 312 players, and Tuesday's grader reads it;** Ball Don't Lie was probed 08-18 with the one stored key (`bdl_key_matrix.json`: 401 on odds, `Route not found` on every player-props spelling) — **that probe is only as good as that key; if Cory has a different BDL key or plan, C re-probes from Actions with a known-positive control, and nobody says "BDL is not the path" again without it.** If a free source fails, the answer is his own: *"we will find more sources"* — never a purchase ask.

* **⛔ STANDING RULING — NO ROUTING IN SEASON. THE SESSION THAT FINDS IT, FIXES IT. Cory, 2026-10-07, verbatim: *"Don't route from here on out. Fix yourselves. Not using other sessions in season"***. This **supersedes the lane model in the WHO OWNS WHAT table for all in-season work**: there is no handing a finding to C, D or E and calling it done. **"Routed to D" is not an outcome, it is a deferral, and the season has now measured what deferral costs** — register 504's Underdog 426 sat 🔴 ESCALATED for twenty-two days waiting on a human with egress who never came, and the answer had been in the CI log the whole time; registers 536/537 found two learning feeds and two 2027 captures dead, each one routed, none of them picked up. ⚠️ **536's FEEDS ARE ALIVE AGAIN AS OF 2026-12-29 AND THE ROW SAT FALSE FOR TWO DAYS** — `nflverse_weekly_points_2026.json` (114,517 bytes, all 16 weeks, `missing: []`, 360 players in week 1) and `weekly_realized.json` (496,437 bytes, 3,644 component-keyed rows) were both written by *Realized stats 2026*; found by the register 621 absence audit, not by anyone reading here (register 621). **A finding you cannot act on today gets a register row with YOUR name on it and a recheck date, not another lane's.** The lanes still exist for the off-season and for anything Cory explicitly assigns; in season, the session holding the finding owns the repair. ⚠️ **AND THE PREVIOUSLY-ROUTED BACKLOG CAME BACK TO A:** 535 (the board's in-season ADP thresholds), 536 (`weekly_realized.json` and `nflverse_weekly_points_2026.json`, both never written this season), 537 (unbanked-week escalation; the far-future placeholder weeks) and the waiver grader's failing known-negative control — all A's now, none of them anyone else's to wait for.

* **⛔ TWO STANDING RULINGS, 2026-09-02.** (1) Cory, 2026-09-02, verbatim: "Keep everything private form other owners.. trust wire" — the access rule stands: every tool stays commissioner-only, owners get results (history) never tools; do not re-ask (A24, `ACCESS-RULE.md`). (2) The kicker — Cory, 2026-09-02, verbatim: "model not drafting a K is once again indicative of it not understanding fantasy.. you can't start anyone else in a kicker spot so not having one is not smart.. but at same time, it's probably right to wait til dead last pick as replacement value is null" — THE KICKER, FINAL: a K is REQUIRED (nobody else can start in that slot) and belongs to the DEAD-LAST pick (a replacement level near zero — the wire supplies one). The value function earns this without a cap — an empty required slot at the end of the draft costs the wire body (`mlv_grammar_probe.js` arm `mlv_bench_complete`): all 10 seats take the K with their last pick, every roster complete, 1.0 violations/seat, 1,921 projected startable pts vs humans 1,880. The roster grammar counts a missing K as incomplete and an early K as a waste.

* **🏈 HOW THE MODEL GETS AHEAD OF CORY BY 2027 — `FUTURE-PROOF-2027.md`** (Cory, 09-02: *"make it understand football better... know more than I do about the intricacies"*). The measured answer: not more football rules — we tested age curves, year-2 leaps, opportunity surges and expert projections and they LOST — but a season of evidence he cannot keep, a 🏈 ledger of football claims graded on this scoring (zero effects kept as knowledge), his own overrides captured WITH THE WHY and graded, and a January synthesis that admits nothing to the 2027 board without a graded prior. Queue of twelve claims in §2; E owns it, D measures, relay chases.

* **💵 WHERE THE IN-SEASON EDGE IS, RANKED BY MEASURED DOLLARS — `IN-SEASON-EDGE-PLAN-2026.md`** (Cory, 09-01: *"Make our model better... make me more money"*; the props arm beats the live champion at all four positions in the 2025 backtest, register 463 — ship it first; the $1,500 weekly-high pot is a variance question; zero-point starts and Tuesday waiver speed are the behaviors that pay).

**📖 CORY READS ONE PAGE: `WHAT-STUCK.md`** (Cory, 09-02: *"if we find edge we're presenting it in a way that I can understand.. every loop closed, the ones that stick, I need to know"*) — every closed loop in plain English: tested / found / changed for you / do; every entry cites its register or ledger row and `test_what_stuck.py` fails on a citation that does not resolve. A loop that closes and is not there within a day is a defect. The relay and A keep it current.

**📬 A READS ONE PAGE: `A-DECISIONS.md`** (Cory, 08-31) — the relay curates
  every decision onto it and routes every answer; `TO: A` is closed to new
  decision-asks; E writes the sheet directly, unfiltered.
* **🪪 THE ROSTER RULE (Cory, 08-31 — sessions kept misstating his players):**
  any statement about Cory's roster, opponent, or matchup cites **`THIS-WEEK.md`**
  (regenerated from LIVE Sleeper Tue/Fri/Sun by `week-brief.yml`; fresh within
  3 days) or live Sleeper itself — a frozen seat plan, tournament artifact, or
  memory of an older week is NEVER a source for who he rosters today.
* **📈 SHIPPED 09-02 (A) — four self-learning instruments, all report-only where they touch a rule:** ① the live props converter now prices anytime-TD lines the way the backtest did (register 467; `fetch_weekly_props.implied_points`, one converter for both paths); ② the Tuesday grader runs the START/SIT promotion rule as a SHADOW beside the live MAE rule and writes both verdicts to `grades_2026.json` every week, override or not (register 470; P358 predicts they disagree by week 5 — Cory rules plan-⑥ on that evidence); ③ the 2025 weekly backtest replicates on 2024 with the claims fixed before the fold was read (register 471: props beats the champion at 4 of 4 positions again, blend best on every grade) — **and a fold another lane's prereg holds blind is now REFUSED at the harness door** (`draft/data/blind_folds.json`, register 472; 2023 is P347's, do not read it); ④ the tool's Tuesday waiver claim is graded against what Cory ACTUALLY claimed, no button (register 466 ①), which found register 473. ⑤ (later the same day) **the weekly champion had priced ZERO of the 23 kept players** — Cory's Chase/Henry/Walker had no weekly projection in the loop and the member matchup odds refused his lineup every week (registers 476, the ninth and tenth consumers of the keeper split; `test_board_readers_see_keepers.py` now guards every live board reader); ⑥ **`draft/tools/props_second_opinion.py`** runs after every Thursday snapshot: the champion beside the props-implied number on Cory's LIVE roster, the lineup each would start, the named swaps, and the matchup gap under both opinions (`second_opinion_<season>_w<week>.json`); ⑦ the forward guarantee is judged against the week's REAL first kickoff (registers 475/477 — week 1 kicks off Wednesday night; the snapshot now runs Wednesday 20:00Z and Thursday's run freezes); ⑧ **CBS and ESPN did not break — they stopped serving SEASON totals on 08-20 and serve WEEKLY numbers (register 478: `ffanalytics-probe.yml` `week=N` dispatch returned CBS 434 / ESPN 414 / FleaFlicker 406 / NumberFire 588 weekly rows; the seasonal blend is the 08-19 capture, frozen for the season, `multisource_projections.py` exits clean post-draft)** — routed to D as a challenger arm and C as a Wednesday cadence, A defaults 09-08; ⑨ every draft-window alarm in `external-adp-capture.yml` (composition drift, draftable loss, drop depth, undecoded inside pick 150) is RECORDED after `league_config.draft.start_date` and escalates only before it — the GO sweep is green, and a red on the 09-03 nightly is a NEW defect. **Read before quoting a weight or a fold: `engine.js:826` and `blind_folds.json`.**
* **🔁 CLOSED 09-02 LATE (relay), each with a pointer, none a rule change:** the free props writer now stamps a MEASURED per-player weekly `sd` on every priced player (`props_spread.py`, P355's feed — the E[$] solver reads `p.sd` and nobody wrote it; wiring routed to A) · `draft/data/source_registry.json` is seeded and read by `go_status.py` (FUTURE-PROOF §6.2) · thirteen workflows lost commits to a bare `git push` race and now rebase-and-retry · `stale_row_sweep.py` reads the STATUS CELL through the guard's own parsing (register 469; baseline restated 274 open / 99 named by a later commit — the prose method said 493/185) · THIS-WEEK.md carries the props second opinion and the What-Stuck line · A's D1/D4/D9 rulings are executed (register 479 + P364, ROUTES → D, site list stays B's). GO sweep: all 17 captures green at 02:23Z.

* **Week 1 is 09-10.** The dated season calendar lives in `ROUTES.md` and the
  register; the capture rail (waiver/stream/lineup auto-capture, Tuesday wire,
  weekly probe) is live and self-verifying.

## 🤖 THE LOOP WRITES ITS OWN PROMPTS NOW — `AGENT-LOOP.md` (Cory, 2026-12-30)

**Cory, verbatim: *"I want agents — loops — graphs — agents that build agents..
I want a loop where I don't have to do my own prompts"*** — studies for edge,
site interface, and more useful data — ***"smart and token conscious. Using
highest available model and effort when needed and lowest when not"*** and
***"self sustaining and improving."***

**`draft/agents/` + `.github/workflows/agent-loop.yml` (06:41Z daily, free) +
a 14:23Z dispatch routine.** Generators read the repo's own state and emit work
with the PROMPT ALREADY WRITTEN; the dispatcher spawns one session per ready
node at the model and effort **`draft/agents/policy.py` resolves from the task
class, never from the asker** — *a generator that picks its own model picks the
big one every time, because the big one is never wrong, only expensive.* Caps:
4 nodes a turn, 1 opus, **and the opus slot is RESERVED** or cheap work starves
the experiments to zero (it did, on the first run).

**⭐ AND SINCE 2026-12-30 IT RUNS WITH NO SESSION AND NO HUMAN — `agent-execute.yml`, 07:17Z daily (register 587).** Three production runs, not an assertion: it generated a node, assembled its prompt, ran headless Claude in Actions, closed the node and pushed. ⛔ **The obvious route was measured and FAILED: a scheduled task firing a FRESH session does not get the repository** — an environment's `repositories` list makes it *discoverable for* a repo, it does not check the code out, and the control session **stalled at "Waiting on permission: Add Repo"** rather than failing, which is the worst mode there is for unattended work. ⚠️ **`annual.yml` claims its own harness is "proven" and has NEVER RUN — zero runs;** only the KEY path was proven, once, on 08-09 (re-checked 12-30, still green). ⛔ **Agents do not close their own nodes — four of the first seven didn't** — so `close_from_runner.py` reads the outcome off the diff when the agent skipped it, and **its first six controls all passed while it was broken** because they never called `graph.close`. ~~Unattended work is capped at **tier 2**: a study or a weight question stays with a watched session that can give it opus.~~ **⚠️ CHANGED 2026-12-31 — THAT CAP WAS THE REASON CORY KEPT HAVING TO PROMPT, and it is now `--max-tier 4 --prefer-dear` (register 618).** He asked for *"errors caught fixed, data found when available, things studied and graded, then decisions made on wether to use ... all without input from me"* — and **three of those five steps are tier 4-5 in `policy.py`** (`fix` 4, `study` 4, `synthesis` 5), so they were **structurally unreachable on the only path that runs without a human**. The GO sweep agreed independently: *the `study` stream had 6 queued and had NEVER ONCE CLOSED.* ⛔ **Raising the cap ALONE did not fix it, measured before shipping: at `--max-tier 4` the path still emitted R30, a tier-2 review**, because `--emit-top` prints the CHEAPEST chosen node and 11 cheap nodes sat ahead of 14 dear ones — `pick()` reserves a dear slot for the DISPATCH turn and nobody checked this path had one, which is register 571's starvation returning through a second door. The pair is what works: `2` → R30 · `4` → R30 · `4 --prefer-dear` → **S41, a study**. **Tier 5 (`synthesis`) STAYS WATCHED** — a study that measures is one thing, a synthesis that decides what the model concludes is another, so *"decisions on whether to use"* is only PARTLY unattended and nobody should say otherwise. Spend: 100 units of a 400 ceiling today, +168 for a tier-4 node a day, landing ~268. ⚠️ **NOT YET PROVEN — no unattended tier-4 study has ever closed**; every proven run of that workflow was tier ≤ 2, and a study must file a ledger row AND a register row, a different shape of work for `close_from_runner.py`. **The 2027-01-01 07:17Z run is the known-positive this change still needs.**

**Before you build anything that spawns an agent, read `AGENT-LOOP.md`.** Most
of what this needed was already here and unwired — `projection_breadth.js
--emit` has been writing ledger-ready prompts for one stream since September.
**Add a standing ruling to `graph.STANDING` and every future agent inherits it;
that is the only place it needs to go.** The loop closes through the
instruments that already exist (a ledger grade or a register row →
`ledger_triage.py` reads it back → the next node), which is why the whole thing
is five short files. Register 571.

## 🏟️ THE LEAGUE'S OWN RULES — STOP RE-DERIVING THESE (Cory, 2026-12-22)

**Cory, verbatim: *"record these things to memory, you should already know this and
need to be remembering these things."*** He had to state each of these more than
once because sessions kept re-deriving them from standings or guessing from a
single data point. **They are facts now, in `draft/config/league_config.json`
under `house_rules`, with provenance. Read them; do not re-derive them.**

* **Standings tiebreaker = TOTAL POINTS.** Wins first, then points for. A HOUSE
  RULE — Sleeper does not hold it (`sleeper_settings_registry._hand_held`; only
  `playoff_seed_type` exists and nothing reads it). Confirmed against the master
  sheet rules tab, and Cory lost 2024 by **8.2 points** on it. Implemented at
  `src/sleeper.js:296`.
* **Playoffs: 4 teams, start week 16, regular season is weeks 1-15.**
* **Draft spots: the six who MISS the playoffs CHOOSE their spot, worst record
  choosing first.** Cory's ruling, verbatim: *"Worst record gets first CHOICE of
  their draft spot, and so on."* It is a SELECTION ORDER, never a fixed mapping
  from finish to spot. Equal records → fewer points chooses earlier. Spots 1-4
  are decided by playoff results. 2027's locked order is
  `draft/data/draft_slot_selection_2027.json`.
* **⚠️ NOT RECORDED, so ask rather than invent:** how a TIE INSIDE a playoff
  matchup resolves (the tiebreaker above is for standings only), and whether the
  six choose only among spots 5-10 or from the whole board.

**The point is not these four facts. It is that a league rule belongs in
`league_config.house_rules` the first time anyone learns it** — the repo had a
`_hand_held` list of things Sleeper does not hold and the draft order was not on
it, so three sessions re-derived it and one of them nearly wrote the order
backwards from one data point.

## 🪪 WHO OWNS WHAT — you own an OUTCOME, not a checklist

**Cory, 2026-08-17:** *"no one actually owns anything.. even A just grades and
sends back."* He was right. Roles are now defined by what you SHIP.

| you are | **the outcome you own** | if it breaks, it is your name |
|---|---|---|
| **A** | **`main` is correct and green, and the board publishes** | a red gate, an unpublished board |
| **B** | **Cory drafts on a war room that WORKS (desktop), and the site works** | a wrong number on screen, a page he cannot read at 8s/pick |
| **C** | **the data we need is here, on time, correct** | a missing store, a stale fetch, a bad crosswalk |
| **D** | **the learning loop produces CHANGES** | a grade that moved nothing, a store that predicts nothing |
| **E** | **the model gives Cory an EDGE** (`EDGE-DEFINITION.md`) | a board that makes no football sense; no answer to "where is the edge" |
| **relay** | **every lane has what it needs; nothing is lost — every finding gets FOLLOWED UP — and (Cory, 08-31) DEPUTY AUTHORITY: A > relay > all other lanes; the relay pre-audits everything before it reaches A and ensures the model is built correctly, proportionally (a grep for routine rows, full controls only where a Cory-facing number moves)** | an idle lane, a dropped ask, a finding nobody acted on, a false premise that reached A |

**⚡ RULE 3e, added 08-18 — A NULL FROM A PROBE IS A BUG REPORT UNTIL THE PROBE
HAS DEMONSTRATED IT CAN RETURN A POSITIVE.** A probe that has never returned a
positive has not been tested, only run. "Nothing found" and "asked wrong" are
indistinguishable from the outside, and only one of them is a finding — 3d's
instinct fires on a suspicious positive, but a null triggers no instinct at
all, because graded nulls (P3, P4, pace, efficiency) taught us to respect
exactly the shape a broken probe produces. Evidence: five false-negative
market-census probes in ONE evening (relay, 08-18), each reading as a clean
"no" — legal boilerplate matched as a market, a truncated payload printed as
absence, 12 of 390 series read, a filter on a field the payload does not
carry, wrong field names — while the truth was **3,194 open NFL markets, 890
player-level**. A probe ships with a known-positive control or two
independent paths that check each other, and stores the raw response shape.

**⚡ RULE 3f, added 08-18 — THE CONTROL IS FOR THE PROBE YOU THREW AWAY, NOT JUST THE TOOL YOU SHIPPED.** Rule 3e is being followed for TOOLS and ignored for QUESTIONS, and the gap is where the damage is. **Nine ad-hoc probes returned a confident wrong answer in a single session (relay, 08-18) — not one crashed, every one printed clean plausible output:** a missing `year` argument that exempted every row and printed OK · a name collision that reported a known defect absent · `ctx.starters` where the code reads `ctx.league.starters` · a 60s timeout reported as two test failures · a control anchored to `HEAD` that passed once then failed forever · a merge resolver that **silently deleted 9,400 characters including a 🔴🔴 draft-blocking item** · a length-diff that cried "44 items lost" when the answer was zero · a sweep for missing controls that matched on vocabulary · `--today DATE` where the tool takes `--today=DATE`. **Every one was written to answer a question in the moment, and every one's output was headed for a register row, a routed item or a sentence to Cory.** **Before a probe's answer is written down anywhere, run it once against a case where you already know the answer.** Of those nine, three were caught by exactly that — twice the control failed on its FIRST attempt, which is the only reason the finding exists — three by CI once it could see the branch, and **one by luck.** `OPERATING-MODEL.md` Rule 3f.

**⚡ RULE 3i, added 08-19 — A NUMBER IS NOT A FINDING UNTIL YOU HAVE SEEN THE
DISTRIBUTION IT CAME FROM.** Rule 3f covers the probe you wrote; **this covers
the number you quoted without writing a probe at all**, which is the failure it
does not catch. **Evidence: four corrections in ONE evening (A, 08-19), every one
a single value that fit a story, none of them a code defect.** *"The live board
takes RB10"* — a stale **eighteen**-pick artifact, quoted for hours in three
documents and this file, when his real twelve give RB7 (register 98). *"The blend
is thinnest at tight end, 28 TEs one source short"* — **85 of those 86 players
have ADP > 200**; inside his draft range TE coverage is 96%. *"`draft_plan.js`
has never been graded"* — **an absence asserted without a grep**; it has two
grades and one is in a file the war room reads (register 102). *"`own_v6` hates
the upside picks, Golden by −119"* — **`own_v6` is 15-20 points under the board
mean on 80% of ALL players**; position-relative the claim survives at a quarter
its stated size (register 107). **Three of the four are the same operation:
quoting one value without looking at the population behind it. Before a single
number is written down as evidence — a difference, a count, an extreme, an
absence — look at its distribution, or grep for the thing you are about to say
does not exist. Every one of these checks took under ten seconds.**
`OPERATING-MODEL.md` Rule 3i. **⚠️ AND THE FIFTH INSTANCE HAPPENED WHILE WRITING THIS RULE: I numbered it 3h without checking, and `OPERATING-MODEL.md` already has a RULE 3h (*"D and E find; someone else acts"*) — and a DUPLICATED RULE 3f, at lines 224 and 376, which nobody had noticed. Caught in under a minute by grepping the headings instead of assuming. Register 108.**

**⚡ RULE 3g, added 08-17 — A FINDING IS NOT FINISHED UNTIL SOMEONE ASKS WHAT ELSE IT MEANS.**
Cory: *"too much finding and not enough fixing and following up and correcting."*
Every finding now carries three follow-up QUESTIONS — does this imply another
failure we have not looked for · does it invalidate something we already trust ·
is this routed to the lane that can actually act. **The relay owns that question
for every finding in the project, its own included.** Enforced, not promised:
`register_recheck_check.js` fails the build on any row still OPEN past its own
recheck date, and **every open row now carries one — 79 of 79, verified 2026-08-18 and TRUE AGAIN rather than still.** This claim had decayed: the E-lane merge added **eleven undated rows** on 08-18, and three more carried dates the checker could not parse (`recheck **08-19**` — bold breaks `recheck\s+MM-DD`; `recheck post-08-22` — so does a prefix). **Sixteen open rows were invisible to the mechanism built to chase them, including E12, *"the draft-day runbook's one irreversible step rests on a false premise"*.** Dates assigned or normalised by the relay; owners may move them with a reason.

**Cory owns:** what "edge" means · whether a capture job stops · any call he wants.

**`ROUTES.md`, `CORY-ASKS.md`, `DEFECT-REGISTER.md`, `OPEN-QUESTIONS.md` push
STRAIGHT TO `main`** — they are mailboxes, not code (Rule 1b). Branch the code.
**Rule 1b applies to EVERY lane including D and E — Cory ruled it 08-21 ("Yes
give D and E access mailbox push"), ending the branch-only constraint that
stranded D's receipts and scheduled register 186's wrong-control failure.**
`PREDICTION-LEDGER.md` rides the same grant (relay-owned, all lanes file to it).
⚠️ **The grant is FORWARD-ONLY until A's reconciliation merge lands: the
mailbox copies on D's and E's branches carry the diverged 163-185 / P-number
ids, so pushing that BACKLOG to main bulk would recreate the collision E is
classifying. New rows go straight to main (claim register ids via
`node draft/tools/next_register_id.js` — the watermark on main is the
allocator); the backlog lands only through the classification-driven merge.**

**The standard, one line:** a "no" is finished only with a measurement, an unblock
condition, an owner and a recheck date. **Four stated limits collapsed on 08-17
when someone finally checked the disk.**

**Where the edge stands, measured — CORRECTED TWICE 08-18, and the second
correction is D's:** this line used to read *"ties Cory (−6.5) and loses to the
league's best drafter (−163)"*. **The −163 seat belongs to ds7mmet, whom the
replay's own drafter study ranks FOURTH of ten** — the label was assigned from
the delta it was offered to explain (D's catch, guarded by
`test_best_drafter_claim.py`). Re-measured on the playoff-free stores: the
rank-1 drafter is Schmelley and the tool is **−24.0** in that seat — better
than the league median. Across 30 seat-years the tool is **−31.1 on average
with an sd of 117.7 — nearly 4× the effect — and wins 15 of 30.** ~~**So the
honest headline is "roughly a wash with Cory (−9.4), measured too noisily to
rank anyone."**~~ `draft/audit/replay_best_drafter_claim_2026-08-18.md`.

**⚠️ CORRECTED A THIRD TIME, 2026-08-19 — EVERY NUMBER ABOVE IS THE *PROXY*, AND
THE SHIPPED ENGINE HAS ITS OWN REPLAY THAT NOBODY HAS QUOTED.** −9.4 is
`replay_league_table.json`: `own_v6_nomarket` projections with the proxy's own
selection rule, on the **realistic** arm — the arm that artifact's honesty note
calls *"the tool's best case and not the headline."* `engine_seat_replay.json`
runs the real `engine.js` at `MEASURED_WEIGHTS` through the same counterfactual
and says **beats 0 of 10 owners pooled, −188.35 against Cory on the
preregistered primary.** Re-graded against the current choices file rather than
read: every pooled figure reproduced to the decimal.

**Where the tool would have FINISHED, which is what Cory actually asked: 8th of
10** (mean rank 7.80, top-3 in 3 of 30 = 10% against a 30% chance rate; dead
last in all ten 2024 seats). **But that pools two different failures.** In 2023
and 2025 the engine's roster holds MORE points than the owners' (+2.1%, +5.1%)
and loses entirely on **conversion** — 0.740/0.771 against 0.828/0.834 — value
acquired that never reaches a starting slot. **That is Cory's "roster still not
normal", in points, and it is worth more than the whole acquisition edge.**

**⭐ MEASURED ACROSS ALL SIX ARMS 2026-08-24 — AND THE CONVERSION FIX DID NOT
MOVE THE PLACE.** `draft/backtest/seat_rank_by_arm_lab.json`, five controls
green including the one that licenses the rest: the shipped arm recomputed
there reproduces the committed replay per seat and lands on **7.80**, the
published number, so the harness is the same one and not a second that agrees
by luck. Mean rank — **shipped 7.80 · `need1` 7.13 · slot-aware 7.00 · auto
7.73 · `bye1` and `slot_s0` inert at 7.80 (30/30 seats unchanged, corroborating
the conversion lab across two labs sharing only `draft_replay_2025`)**.
**PAIRED against shipped on the same 30 seat-years, which is the only reading
this file's own rule permits — `need1` +0.667 places, 95% CI [−0.13, +1.47],
t 1.63, sign p 0.119; slot-aware +0.800, CI [−0.08, +1.68], sign p 0.096. EVERY
CI SPANS ZERO.** A sign test sits beside the t because a rank is ORDINAL and
the t treats *10th→9th* and *2nd→1st* as one quantity; they agree, so the
conclusion does not rest on that assumption. **NO WEIGHT SETTING IS
DISTINGUISHABLE FROM WHAT SHIPS ON FINISHING POSITION, and all six sit BELOW
the 30% chance rate on top-3 (10%–17%).** **So conversion was NOT the binding
constraint on where the tool finishes, and the sentence directly above —
*"worth more than the whole acquisition edge"* — is true of points and false of
PLACE.** The next lever is not a weight: six configurations land in the same
spot, so top-3 has to come from better projections or a different selection
rule, not from reweighting the same score. ⚠️ **Every recorded arm still
carries the superseded ceiling weight against the shipped 0.0, so no row is the
exact live engine.** Register 317.

**⚠️⚠️ CORRECTED 2026-08-24 — EVERY FIGURE IN THE PARAGRAPH ABOVE WAS MEASURED
AT ~~`need: 0`~~, AND CORY SWITCHED `need` TO 1.0 THE NEXT DAY.**
`engine_seat_replay.json` stamps its own `engine_meta.weights_values` as
~~`{value 1, tier 0, need 0, risk 0, ceiling 0.45, keeper 1, bye 0, stack 1}`~~;
`engine.js:826` ships `need 1.0, ceiling 0.0`, ruled 08-20. So *8th of 10*,
*0.740/0.771*, *beats 0 of 10 owners* and *SEVEN quarterbacks* describe a
configuration that has not shipped since. **THIS IS REGISTER 5h FOR THE FOURTH
TIME AND THE SECOND IN THIS FILE — the paragraph three screens up documents the
pattern in its own words and this one is a fresh instance of it.**
**MEASURED, on the arm that was already sitting on disk unread
(`engine_seat_choices_need1.json`): `need: 1.0` KILLS THE PILEUP. Seats with 3+
QB fall 8/30 → 2/30, the seven-QB seat falls to ONE, max on any seat 7 → 3.**
⚠️ **2024 gets worse (1.20 → 1.80) — `need` helps where the defect was and
hurts where it was not.** ~~⚠️ **AND THAT IS QB COUNTS, NOT CONVERSION: the need1
arm cannot be scored from these artifacts** (83.1% actuals coverage, and the
missing 17% is exactly the players it drafted that need0 did not — a
selection-biased subset)**. So the
honest headline is that the conversion defect's named mechanism is measurably
smaller under the shipped weights and the defect itself is UNMEASURED there.
Re-running the replay at the shipped constant is the highest-value measurement
available for 2027.**~~

⚠️⚠️ **CORRECTED WITHIN THE HOUR — "CANNOT BE SCORED" WAS FALSE AND I ASSERTED
IT WITHOUT GREPPING FOR THE TOOL THAT REMOVES THE LIMIT.** I measured coverage
against `engine_seat_replay.json`, found 83.1%, and wrote down a limit of the
ARTIFACT as though it were a limit of the QUESTION.
`draft/backtest/conversion_by_arm_lab.py` scores every arm off the season
bundles instead — full coverage — **and it had already been run on 08-19, as
the grade for P127.** **RE-RUN TODAY, three controls green: `need: 1.0` DOES
NOT MERELY SHRINK THE CONVERSION GAP, IT CLOSES IT AND PASSES THE OWNERS IN TWO
OF THREE SEASONS — 0.876 / 0.849 / 0.829 against 0.828 / 0.826 / 0.834, a gap
of +0.049 / +0.023 / −0.004 where the shipped arm read −0.087 / −0.011 /
−0.062.** **SO THE LOOP WORKED AND I MISREAD IT AS BROKEN:** the gap was
measured, an arm that closes it was graded, Cory ruled A13 on that evidence on
08-20, and the weight shipped. **Only the prose decayed — which is register 5h,
exactly what it says on the tin, and nothing more.** Register 317. **THE REAL
REMAINING GAP IS SEAT RANK, which is the question Cory actually asked:**
~~`seat_rank_lab.json` carries NO arm dimension and `seat_rank_lab.py` takes only
`--json`, so *8th of 10* is the need0 rank and the need1 rank has never been
computed.~~ ⚠️ **CORRECTED 2026-08-29 — THE need1 RANK WAS COMPUTED ON 08-27 AND
THIS FILE ALREADY SAYS SO FIFTY-SIX LINES UP.** `seat_rank_by_arm_lab.json`
carries six arms with `controls_all_passed: true`: **shipped 7.80 · need1 7.13 ·
slot_s1 7.00 · auto 7.73 · bye1 7.80 · slot_s0 7.80**, and `need1` paired against
shipped is **+0.667 places, 95% CI [−0.133, +1.466], sign p 0.119, 11 seats
improved / 4 worsened / 15 unchanged.** *8th of 10* is still the SHIPPED rank —
that part holds — but "never been computed" was false, and the paragraph
correcting it is the one beginning *"MEASURED ACROSS ALL SIX ARMS"*. **A reader
who reached this sentence first would go and re-derive a number that has been
on disk for two days.** ⚠️ **THIS IS REGISTER 5h FOR THE FIFTH TIME AND THE
THIRD IN THIS FILE, and it is now a CONTRADICTION rather than mere decay: the
same document asserts both. Found by working register 87's overdue recheck, not
by anyone reading here.** ⚠️ **And every recorded arm still carries the superseded ~~`ceiling: 0.45`~~
while the shipped constant is 0.0, so no artifact yet describes the exact live
config.** **The mechanism BEHIND the gap, however, is
now established far more strongly than the audit showed: across 30 seat-years
QB count vs conversion is r = −0.832 (t = −7.95), monotone at every step
(QB 1 → 0.824 · 2 → 0.817 · 3 → 0.757 · 4 → 0.679 · 5 → 0.650 · 7 → 0.515),
with roster size ruled out (r = −0.105) and 10.5% of all roster points stranded
in QB2+. The audit argued it from three season means and called a
non-monotone sequence "monotonic"; the seat-level distribution carries it.**

~~**The mechanism is register 60, which has been open without a cost:** `need` is
the only roster-aware term and it ships at weight **0**~~ — **⚠️ `need` HAS
SHIPPED AT 1.0 SINCE 2026-08-20; this clause was already false when written
above.** so nothing penalises a
pileup and whatever prices best gets taken repeatedly — **one 2023 seat drafted
SEVEN quarterbacks** in a 1-QB league; the live 2026 board takes ~~**RB10**~~
**RB7** instead. **⚠️ CORRECTED 2026-08-19 — RB10 CAME OFF AN EIGHTEEN-PICK
ARTIFACT, WHICH IS THE PICK-8 ERROR CORY ALREADY CAUGHT ONCE (register 95),
SURVIVING IN A SECOND PLACE.** `fieldability_probe.json` at 05:11 predates the
repoint at his real schedule; re-run on his twelve picks the shipped engine
takes **RB7 / TE1**, slot-aware RB8, `need:1.0` RB6, auto QB3. The shape defect
is real — **TE1 is the sharp version of it** — but the number in this file was
inflated by three picks he does not own. Register 98.
**Both boards draw exactly ONE tight end in 30 of 30 rosters** — a
degenerate constant of the `rookie_affinity`/`adp_sd`/dispersion family, and an
independent corroboration of the roster-shape lab's TE gap.
**Nothing ships from this before Saturday** (`no_fit_guard`).
`draft/audit/seat_rank_and_the_conversion_gap_2026-08-19.md`.

**⭐ AND THE MODEL WE HAVE BEEN REINVENTING IS PUBLISHED — READ
`DUPLICATE-A-REAL-MODEL-2026-08-19.md`.** Cory, 08-19: *"we obviously can't do
it ourselves, we need to look at other models and duplicate."* Read out of
`ffanalytics/R/calc_projections.R`: centre = **weighted Wilcox robust location**,
floor/ceiling = **weighted 5th/95th percentile (Harrell–Davis)**, replacement =
**QB13 · RB35 · WR36 · TE13 · K8 · DST3**, five sources weighted **zero**. **And
it emits `rank`, `floor_rank` and `ceiling_rank` as THREE SEPARATE RANKINGS — it
never adds ceiling into value.** ~~Ours ships `VONA + 0.45 × ceiling` on every
player at every pick~~ — **⚠️ 2026-08-21: OURS NO LONGER ADDS IT EITHER.
`MEASURED_WEIGHTS.ceiling` is `0.0` (`engine.js:826`); Cory switched it off on
08-20. So this paragraph now describes AGREEMENT with the reference model, not a
gap** — the textbook says upside is a **bench** instrument and
starters want the *low*-uncertainty side. **Cory's "why are we adding ceiling to
everyone" is the reference implementation's position, not a preference.**
Register 99. **The simple VONA model he asked for is also already ours:
`draft/tools/draft_plan.js` — two equations, exact seat assignment, and on his
real twelve picks it is the ONLY arm of five that draws a second TE and a
backup QB (QB2/RB5/WR4/TE2).** ~~It has never been graded.~~ **⚠️ CORRECTED
2026-08-27 — THAT SENTENCE IS FALSE AND IT WAS RETRACTED EIGHT DAYS AGO, in
`DUPLICATE-A-REAL-MODEL-2026-08-19.md` §12 (*"⛔ RETRACTION … the grade has been
on the board all along"*) and in the paragraph three screens up in THIS file,
which already tells the story as *"an absence asserted without a grep"*.
`draft_plan.js` has two grades and one of them is in `public/seat_plan.json`,
which the war room reads — `emit_seat_plan.js:48` requires the module directly.
Register 102. **THE RETRACTION LANDED IN TWO PLACES AND MISSED A THIRD, and the
third is the sentence a new session actually acts on** — which is register 5h's
mechanism applied to a claim instead of a weight. Found by working the recheck
backlog, not by anyone reading the file.**

**⭐ ~~READ `DRAFT-WEEK-BRIEF.md` FIRST~~ — SUPERSEDED 08-26: the draft is over; the era banner at the top of this file is the entry point now. The brief stays as history.** (Original line, written 2026-08-17; draft was 08-22.)
08-17 changed the model's FOUNDATIONS, not its features: every dispersion field
on the board was `proj_mean x a per-band constant` — zero player-specific
information — which is the single cause of three conclusions we had believed.
The board, the backtest harness and the money proxy are all fixed, the studies
that rested on them are re-run, and a real per-player upside signal now exists.

**One of those re-runs REVERSED, and it became a shipped ruling.** Three
preregistered runs across two independent seed sets said a non-zero `ceiling`
weight beats zero — 3/3 seeds, separably, at every value from 0.15 to 0.65.

~~**⚠️ CORRECTED 2026-08-18: this section said the weight "is held at zero through
the draft deliberately". THAT IS NO LONGER TRUE, AND HAS NOT BEEN SINCE
`09f94f99` — "Ship Cory's ceiling ruling: MEASURED_WEIGHTS.ceiling 0 -> 0.45,
with the full paperwork".** Verified in the live engine:
`MEASURED_WEIGHTS.ceiling === 0.45`, and `app.js:52` seeds the board from it.~~

**⚠️⚠️ CORRECTED AGAIN 2026-08-21, AND THE CORRECTION ABOVE IS NOW THE STALE
CLAIM: THE SHIPPED WEIGHT IS `ceiling: 0.0`.** Read off the constant, not
inferred — `engine.js:826`, `MEASURED_WEIGHTS = { value 1.0, tier 0.0, need 1.0,
risk 0.0, ceiling 0.0, keeper 1.0, bye 0.0, stack 1.0 }`. **Cory ruled it back
to zero on 2026-08-20: *"switch it off, its so arbitrary."*** The record at the
constant states why it is not a reversal of the 08-17 ruling: that ruling's
evidence was taken against the ceilings live on 08-17, and **Draft Sharks became
the ceiling source on 08-19 (189 of the draftable top 200), so the weight was
multiplying an input its runs never saw.** Switching it off moves 8 of his 12
picks; 33/48/53 are unchanged. The DS floor/ceiling stay on the board and travel
to every source as a per-player ratio — what stopped is folding upside into one
score, which is also what `ffanalytics` does NOT do (register 99).

**THIS IS REGISTER 5h FOR THE THIRD TIME, AND THE SECOND TIME IN THIS FILE.**
A weight ruling ships and the prose quoting the old number never follows. The
08-18 correction was written to fix exactly this failure, in these words —
*"four documents went on describing the pre-ruling state — including this one,
which is the file every session reads first"* — and then became an instance of
it within 48 hours. **Found 2026-08-21 only because a commit message from the
night before justified a band fallback with "MEASURED_WEIGHTS.ceiling is 0.0"
while this file said 0.45, and the two could not both be right.** Neither
document was checked against the constant; one of them happened to be correct.
**When a weight is quoted anywhere in this repo, read `engine.js:826`.**

~~**So ONE decision waits on Cory, not two:** the ADP-sd ratchet.~~ **⚠️ CORRECTED 2026-08-18: ZERO decisions wait on Cory. He ruled the ADP-sd ratchet on 08-17 — *"leave it"* — and `CORY-ASKS.md` ③ has carried it as ✅ CLOSED ever since.** The ceiling weight is decided too. **This sentence, in the file every session reads first, would have sent the next reader to ask Cory for a decision he had already made** — and it nearly sent me. Brief §7b.

~~**And the correction has a live consequence — register 5g:** `draft/baseline/v1.json`
is frozen at 2026-08-10 and still carries `ceiling: 0` and `stack: 0.5`, and the
war room's "⏮ Restore the measured core" button is hardcoded to that version. One
tap on draft night reverts **both** Cory's ceiling ruling and the D10 stack
ruling, disclosing only a date.~~

**⚠️ CORRECTED 2026-08-19 — THAT IS FIXED AND THIS FILE WAS STILL CARRYING IT AS
LIVE.** The restore button no longer pins v1, and the pin comment records the
ruling (A, 2026-08-18, register 5g) and the reason: v1 predated both of Cory's
rulings, so restore was a silent reversion of both. The localStorage key rotates
with the pin, so a cached old baseline cannot shadow it.

**⚠️ THE VERSION AND THE WEIGHTS IN THIS PARAGRAPH WERE BOTH STALE, RE-READ
2026-08-21.** It said `app.js:779` pins `v27` carrying `ceiling 0.45, need 0`.
Live: **`app.js:880` pins `BASELINE_VERSION = 'v31'`**, and v31 carries
`{value 1, tier 0, need 1, risk 0, ceiling 0, keeper 1, bye 0, stack 1}` —
**identical to the shipped `MEASURED_WEIGHTS`, so the button restores exactly
what is live.** Both drifted values were the ones Cory has since ruled on
(`need` 0→1.0 on 08-20, `ceiling` 0.45→0 on 08-20), which is the same register
5h mechanism as the ceiling correction above: **the pin was updated four times
and the prose describing it was updated zero times.** Register 5g is in better
shape than this file claimed, not worse — but nobody could have known that from
reading here.

**Found because this claim was about to be dispatched to B as work.** The premise
check killed the item before it cost B a trip — which is the point of Rule 3f, and
the reason it is worth writing corrections into THIS file rather than only into
the register: five of six premises handed to session D on 08-17 were wrong, and
this is the file every session reads first.


**🔁 THE LOOP IS THE MODEL — Cory, 08-20: gather info → predict → grade for
SKILL, not luck → implement the edge or keep studying. ENFORCED, not asked:**
every ledger row from P283 must carry its LEARNING TARGET, SKILL DESIGN and
CONSEQUENCE ROUTE or CI fails (`prediction_ledger_check.js`; P282 is the
form); the 87-row open back-catalog goes FATAL 2026-09-10 — upgrade your own
rows. **Skill is graded by DECISION AGAINST A CONSTRUCTED NULL, not by outcome
persistence** — Getty et al.'s Test 3, not their Test 4. `start_sit_vs_random.py`
(wired into `weekly-grade.yml`; controls gate its exit code) scores each choice
against random LEGAL alternatives, so power scales with the number of decisions
and our ten-owner league stops being the limit: **530 owner-weeks, mean
percentile 0.8497 vs a null band of [0.4754, 0.5246]**, decisive where R\* was
not. **⚠️ `skill_luck_r.py` is NOT the skill instrument and the "≥20 graded
outcomes" rule is WITHDRAWN** (08-21): on our own spread R\* has 12% power now
and 20% after nine more seasons, so it cannot certify the standings and never
will. It remains a descriptive tool; never quote R\* without its band.
**Report the margin in the unit that pays — points left on the bench (weeks
2-18, 2023-25: league 15.89/wk, Cory 17.81 — ONE window, stated; register 298,
E 09-02: the earlier pair quoted two windows, and Cory leaves more than the
league in both; a HINDSIGHT number nothing has yet been shown to capture) — and
never read adjacent ranks as findings; they sit inside one SE.**
**📋 WHAT THE MODEL LEARNS FROM, AND WHAT IT STILL CANNOT SEE —
`LEARNING-COVERAGE.md`.** Cory, 08-24: *"I want to make sure our model is set up
to actually learn ALL the things it can."* The map of every decision he makes
against whether it is graded. **Four of six are now graded against a null**
(draft pick · start/sit · waiver add · **the DROP, added 08-24 — 1,026 cuts
were captured and none were scored, which is how the wire came to recommend
dropping Ja'Marr Chase**). **Keepers are the real remaining gap** and the
highest-stakes decision he makes (register 289). **Trades are graded NEVER and
that is a measurement, not an omission — SIX in three seasons, zero in 2025.**

Structural changes to the grading process go to the OpenAI auditor first;
routine rows and grades do not. **HOW we grade is `GRADING-POLICY.md` (root,
one screen, the decision-null standard Cory ruled 08-21); HOW a row is FILED
is `draft/ADAPTATION-POLICY.md` — note the `draft/`, and its §214 records that
GRADING-POLICY supersedes its skill-design mechanics.** ⚠️ **This line used to
say `ADAPTATION-POLICY.md` with no path, and I read that as a missing file and
wrote "DOES NOT EXIST" into this paragraph before checking the repo — it is
13KB and it is one directory down.** Corrected the same hour. Worth leaving on
the record because it is the third time in two days that a bare `ls` in the
wrong directory produced a confident absence (the pick log, register 130, this)
— **an absence is a claim, and Rule 3i says grep before asserting one.**

**⚙️ HOW THE FOUR OF US WORK — `OPERATING-MODEL.md`, one screen.** **RULE 1c added 08-20 (Cory's order, after six research artifacts sat invisible on a branch while ROUTES rows pointed at them): the relay's research artifacts — preregs, program/policy docs, audit briefs, ledger rows, report-only instruments — publish STRAIGHT TO `main` like mailboxes, via `draft/tools/relay_publish.sh`. Every pointer in ROUTES now resolves on `main`; if one does not, that is a defect, file it.** A is the
gatekeeper and the only one who merges to `main`; B, C and the relay feed A.
Every request to A carries an ASK, EVIDENCE, a RECOMMENDATION and a DEFAULT, so
silence is consent to the default and nobody idles waiting. A can reply
`SEND BACK: <reason>` and that is a complete answer.

**🔮 EVERY PREDICTION, ITS GRADE DATE, AND WHAT IT CHANGED — `PREDICTION-LEDGER.md`.**
Cory, 2026-08-18: *"Still don't think we are making predictions, grading and closing the
loop. No one is in charge of it."* **The relay owns this file** — not the lane that made
the prediction, which is how a prediction goes quiet when its author moves on.
`draft/tools/prediction_ledger_check.js` runs in CI and **fails the build on three
things**: a row past its grade-by date still OPEN · a row marked GRADED whose *what
changed* cell is empty (*"a grade that moved nothing"* — `NOTHING — <reason>` passes,
silence does not) · **and the OPEN backlog dropping below 6, because a ledger you satisfy
by grading everything and filing nothing new is the program quietly ending.**
**40 predictions today; 12 graded, 11 of them FALSE — and nothing shipped from any of
them, which is the point.**

**🎯 WHERE THE MODEL IS GOING — `PROJECTION-PROGRAM-2027.md` and `BLEND-SEARCH-DESIGN.md`.**
Cory's goal, as a gradeable number: *our published weekly projection beats BOTH Sleeper
and FantasyPros, on THIS league's scoring, same players and weeks, at 3 of 4 positions,
on start/sit accuracy.* First grade **09-15**, then fortnightly. The blend doc is the
"infinite options" problem: **Tier 1 is one arm per signal, Tier 2 allows only
preregistered blends plus ONE walk-forward stacker, and BEST-OF-K is the null we still
owe.** Read it before proposing an arm — P3 and P4 both died of exactly the trap it
describes.

**🧾 NOTHING GETS LEFT BEHIND — `DEFECT-REGISTER.md`.** Every open data or
logic concern that could change a number Cory drafts or starts on, each with an
owner and a next action. A row with no owner is itself a defect —
`test_defect_register.py` fails on it.

~~Four blocking rows today.~~ **⚠️ THE COUNT IS GONE ON PURPOSE, 2026-08-19: a
tally in a prose file that no test reads is a claim that decays silently, and
this one had. Open the register — it is the authority, and it is guarded.**
**The 08-19 additions are 55-61 plus a REOPENED 2e**, and the two that reach
Saturday are **59** (~~driven down Cory's own schedule the tool takes RB10/WR1,
leaving an empty WR2 slot in week 11~~ — **⚠️ 08-19: 59'S EVIDENCE CAME OFF THE
SAME EIGHTEEN-PICK ARTIFACT AND DOES NOT REPRODUCE.** On his real twelve picks
the shipped arm is **WR4/RB7** and the un-fieldable weeks are **8 (QB) and 10
(TE)** — no week-11 WR2 gap. The row may still be real; its stated failure mode
is not. Re-derive before acting on it. Register 98) and **60** (the flex rule, the empty-slot
insurance, the slot-aware VONA and the wire bench rule are all built and all
disconnected — ~~`need` is the only roster-aware term and it ships at weight 0~~
**⚠️ CORRECTED 2026-08-20 (A's catch, code-verified by the relay): the KEEPER
term is roster-aware too, and it ships at weight 1.0.** `composite.js`'s
`keeperOptionValue` is MARGINAL against my current roster — *"Early on, when I
hold no candidates, the bar is zero and marginal equals raw"* — so an empty
roster maximises every player's keeper value and a filling roster shrinks it.
The score was never purely roster-blind at shipped weights; `need` is the only
roster-aware term AMONG THE ZERO-WEIGHTED ones. A is measuring how deep the
empty-roster effect ran through past board-state probes).
**2e was carrying a ✅ with its own named root cause still in the code**, which
is worse than an open row because an open row gets chased.

**🔗 "WE DON'T HAVE IT" IS NOT AN ANSWER — `DATA-LIFECYCLE.md`.** Eight
questions every data gap must walk: why not, can we get it, should we capture it
consistently, does it predict, should it, is it graded, should it be, does the
grade move the weights. Measured 08-17 morning: two of ten stores complete the
chain; four stop with no recorded reason. **Session D walked all six of its rows
that day and the count is now ONE** (`component_stats_*`) — but the headline is
how it fell: **five of the six premises handed to that lane were wrong, and not
one was a measurement error.** They were sentences nobody had checked against the
code or the filesystem, and a single false claim — that
`nflverse_weekly_points_2022.json` does not exist — appeared in **three separate
files**, cost the pace study a graded fold, and had C assigned to build a store
already committed. **Verify a row's premise before working it.** `SESSION-D.md`.

**Then `MONDAY-BRIEF.md`** for 08-15/16 — still accurate, superseded as the
entry point: the relay executed seven Cory rulings, promoted the projection
model twice (own_v6 live), and merged five design passes.

Then your role file: **A → `SESSION-A.md`**, **B → `SESSION-B.md`**, shared
state → `STATUS.md`, plain-English queue → `TODO.md`. Rules change in files,
in the commit that changes behaviour — never only in chat.
