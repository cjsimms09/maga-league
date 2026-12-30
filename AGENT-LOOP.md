# THE LOOP THAT WRITES ITS OWN PROMPTS

**Cory, 2026-12-30:** *"I want agents — loops — graphs — agents that build
agents.. I want a loop where I don't have to do my own prompts. I want some for
experimenting new ways for advantages (studies), some for improving league site
interface, some for looking for more data that's useful."* And: *"It should be
smart and token conscious. Using highest available model and effort when needed
and lowest when not, agents have ability to change based on task."* And:
*"self sustaining and improving. Closed loops agents build agents, constantly
improving, looking for edge, testing edge, looking for data, improving user
interface."*

**Read this before building anything that spawns an agent.** Most of what this
needed was already in the repo and unwired — `projection_breadth.js --emit` has
been writing ledger-ready prompts for one stream since September. Do not
rebuild that; extend it.

---

## THE SHAPE

```
  agent-loop.yml (06:41Z daily, FREE — no model is called)
        │  runs the generators: they read the repo's own state
        │  and write the prompts. Commits the graph.
        ▼
  draft/data/agent_graph.json ── nodes, each with its prompt already written
        │
        │  dispatch trigger (14:23Z daily) reads the ready ones
        ▼
  create_session per node, at the model + effort the POLICY resolved
        │
        ▼
  the agent works, and lands its result as a PREDICTION-LEDGER grade
  or a DEFECT-REGISTER row — the repo's existing instruments
        │
        └──────────▶ ledger_triage.py reads those back, and the study
                     generator turns what is still overdue into the next node
```

The loop closes through instruments that already existed. That is why the whole
system is five short files.

## THE FILES

| file | what it owns |
|---|---|
| `draft/agents/policy.py` | model + effort, from the TASK CLASS, never the asker |
| `draft/agents/graph.py` | nodes, `needs` edges, cycle refusal, validation |
| `draft/agents/generators.py` | the seven streams — they write the prompts |
| `draft/agents/loop.py` | one turn: generate, validate, pick within caps |
| `draft/agents/quiet_streams.py` | which streams stopped producing |
| `.github/workflows/agent-loop.yml` | the free half, on a timer |
| `draft/tests/test_agent_loop.py` | 24 controls, including three by name |

## THE FIVE STREAMS — and only one of them ships

Cory, 2026-12-30, twice: *"will this model get better?"* and *"built to
continually improve and get better by any means."* Those are two different
questions and they needed two different streams.

| stream | reads | output |
|---|---|---|
| `study` | overdue ledger rows whose evidence is on disk; uncovered axes | a finding |
| `site` | routes with no suite; asks still on Cory | a finding |
| `data` | registry gaps: dead fallback, no fallback, **a source nothing runs** | a finding |
| `football` | **FUTURE-PROOF-2027's twelve-claim queue** | a finding |
| `fix` | **DEFECT-REGISTER rows past their recheck, evidence on disk** | a repair |
| `promote` | **a row graded TRUE whose change never shipped** | **A CHANGE** |
| `review` | **a closed finding nobody independently re-checked** | a confirmation, or an OVERTURN |
| `site` | **a page never seen on a phone; a site unreviewed for 14d** | a better page |
| `meta` | a silent stream, a wasteful one, **or a node that stopped for want of a capability** | a new generator or instrument |

**`promote` exists because finding is not improving, and the number says so:
45 ledger rows are graded TRUE and only 11 record a consequence executed.**
Thirty-four true findings changed nothing. Three streams that find faster,
pointed at that pile, just grow it. It is hard-capped at ONE a turn, it takes
the dear slot ahead of studies, and **it may not ship a Tier 0/1 change** — it
builds, proves, states the Tier, and files the decision to Cory.

**`football` is the substance** — teams, coaches, usage, schedule — and it was
already written down as twelve claims with nothing dispatching them. **It
refuses what WHAT-STUCK records as measured dead:** Cory named pace of play on
12-30 and pace of play is WHAT-STUCK #8, tested as a draft signal *and* a
weekly tilt, and lost. K1 was let through once for its other half, pass rate
over expectation; that was graded FALSE on 12-30 (P384, WHAT-STUCK #16), so it
is on the dead list too and the exception that carried it is gone.

## `fix` — THE LIST NOTHING WAS READING

**`DEFECT-REGISTER.md` IS the list of what is broken** — CLAUDE.md calls the GO
sweep's red list "the agenda" — and the first four streams all read somewhere
else. Measured 2026-12-30: **412 live rows, 343 past their own recheck date,
and 171 of those name an artifact that still exists.** The evidence is not the
obstacle.

`register_recheck_check.js` already fails the build on an overdue row. What it
cannot do is the work. This stream does the work, oldest first — a row overdue
by 133 days has outlasted every mechanism built to chase it.

**Its prompt leads with: VERIFY THE PREMISE.** Five of six premises handed to
one lane on 08-17 were wrong and not one was a measurement error — they were
sentences nobody had checked against the code. A single false claim appeared in
three files and cost a graded fold. **If the premise is false, that IS the
finding**: correct the row and stop. Do not build a fix for a defect that is
not there.

## AGENTS THAT CREATE AGENTS — the gate is a node that already paid

Cory, 2026-12-30: *"agents that create other agents when needed to solve
problems."*

`meta` builds a new instrument when a node **that already ran, already spent its
budget, and closed `refused`** names the specific thing it needed — a store, a
harness, a fetcher. The node says so itself; nothing here guesses.

**⚠️ It is NOT "spawn a tool-builder whenever something is hard."** That is how
a football project becomes a framework project. A refusal naming no capability
spawns nothing, and that is asserted both directions in the suite. The prompt
also has to check the thing does not already exist under another name — this
repo has retracted "does not exist" five times for want of a grep, once for a
13KB file somebody called missing after running `ls` in the wrong directory.

## `review` — NOTHING WAS CHECKING THE AGENTS' WORK

On the first dispatch four agents produced four findings, self-reported them,
and self-closed their own nodes. **Nothing verified a single claim.** That is
fine at four a day with somebody reading; it is not fine as a standing loop,
because this repo's own record is **nine confident wrong probes in ONE
evening** — not one crashed, every one printed clean plausible output, three
were caught only by running the probe against a known answer, and **one was
caught by luck**.

An unverified loop that scales manufactures plausible findings faster than
anyone can disbelieve them. So one closed finding per turn is re-checked by a
different agent that was **not told the answer is probably right**.

Three things make it review rather than applause:

* **it is adversarial by instruction** — "I agree" is only an answer once it has
  said what WOULD have changed its mind;
* **it can overturn the record.** `graph.correct` rewrites the node's outcome to
  `wasted`, which flows into `yield_report` and penalises the generator that
  emitted it. Without that, review is commentary and the loop keeps buying from
  a signal that is wrong. The original verdict is kept in `history` — a
  correction that erases what it corrected makes the second mistake
  unauditable;
* **it is never cheaper than the work it reviews.** Re-checking a triage count
  is a `probe`; re-checking an opus study's design is a `study`. A reviewer too
  cheap to understand the design will agree with it.

⚠️ And it must not head-of-line block. The first version left a node in
`unreviewed` after its reviewer existed; the dedupe key then stopped a second
review of it, so **nothing else got reviewed until that one closed**.

## WHAT THE REPO ALREADY KNOWS — `draft/agents/context.py`

⛔ **THIS IS THE GAP THAT MADE A PERSON NECESSARY.** Two of the first four
prompts ever dispatched needed hand-patching before they were safe to send, and
both patches were facts the register already held:

* **D8** was told its fallback was "recorded DEAD". True — and **register 478**
  says CBS and ESPN did not break, they stopped serving SEASON totals and serve
  WEEKLY rows. Without it, an agent re-requests season totals, gets 0 rows, and
  reports an outage that is not one.
* **F11** was told to beat "the props arm", without knowing the props arm
  already beat the champion at all four positions in two backtests (463, 471) —
  so it could have graded against the wrong baseline and declared victory.

A person caught both by reading the prompts. **That person is what this loop
exists to remove**, so the lookup they did by hand now runs for every node, in
`session_call`, above the standing rulings.

It returns **rows, never conclusions** — several hundred register rows are
wrong, superseded or retracted, and the prompt says so: *if a row contradicts
your premise, THAT is your finding.*

⚠️ **Three of its five controls failed on the first run, and two were real
bugs.** The token rule required 4+ characters and **silently dropped `CBS`** —
the most load-bearing term in the example that motivated the whole module.
Scoring by match *count* let a common word tie with the subject's own
identifier, and the tie broke **alphabetically**, which is how the
known-positive returned registers 100/197/203 instead of 478. Rarity is now
measured against the file rather than hand-listed. **The third failure was the
control itself**: a "pure nonsense" known-negative containing the word
`subject`, which is in 18 register rows — Rule 3f, the control needed
controlling.

## THE DESIGN AGENT'S CHARTER — Cory, 2026-12-30, verbatim

> *"desgin agents job is to ensure a fun, clean, professional website for league
> members at all times. should not be too busy, easy to use and understand and
> fun for the league. it has ability to change everything from theme, to design
> overhauls when needed to improve fun, clean, professional site"*

Quoted into **every** site node. The agent is judged on the five things he named
— fun · clean · professional · not too busy · easy to understand — and is told
it may change the theme and do a real overhaul rather than patch a margin.

**"Not too busy" is the criterion that constrains the other four.** Adding a
badge, a sparkline and a tooltip makes a page look designed and harder to read,
so a node that adds elements must say what it **removed**.

⛔ **Two limits, and neither is a style opinion:**

1. **The war room is not the member site.** His charter says *for league
   members*. Member pages are the agent's. The draft board and in-season
   decision surfaces are governed by `LEARNING-CONSTITUTION`: changing the
   **ordering, defaults or salience** of a decision surface carries a Tier and
   is Cory's call. Making those pages prettier is allowed; moving what the eye
   lands on first is not — build it and **file the Tier decision instead of
   shipping it**.
2. **Members get results, never tools** (A24). A redesign that surfaces a
   commissioner instrument to members breaks a standing ruling however clean it
   looks.

**What it measures.** The capability he needs already existed and nothing aimed
it: `shots-*.js` boot the real app and assert **zero horizontal overflow and
zero console errors at phone 390** — exactly his complaint — and they covered
**11 of 52 page routes**. The other 37 had never been looked at on a phone,
including `/` and `/history/money`. Ordered by what he said matters: the home
page, then the money pages.

**And a periodic overhaul**, because *"at all times"* is a cadence. Overflow is
the measurable part of the charter and it is not the charter; nothing measures
whether a page is fun or cluttered, and that decays silently as pages accrete.
Fires when no dated review exists within 14 days, **priced at the top of the
ladder** — a cheap model asked *"is this page too busy"* says yes and adds a
card.

⚠️ **The phone-coverage probe returned ZERO the first time it ran.** The
harnesses call `goto(base + url)` with the path in a variable, so matching a
literal inside `goto(` found nothing — which reads exactly like *the harnesses
visit nothing* and would have had the generator emit work for all 52 pages
including the 11 already covered. Rule 3e: that null was a bug report.
`/matchup` is the known-positive. **And the suite's own evidence guard then
caught the replacement citing `src/app.js`, which does not exist.**

## READING THE VERDICT OFF THE ARTIFACT — `draft/agents/reconcile.py`

**Review works.** The first two ever dispatched split: R20 **confirmed** D8
(register 578, re-derived without Sleeper or any scoring), R19 **overturned**
S7 (register 580). The adversarial framing is not a rubber stamp.

⛔ **But R19 wrote OVERTURNED into the register and did not run
`graph.correct`.** S7 kept reading `found`, `site_candidates` kept a clean
yield, and the one mechanism that makes this loop improve never saw the
correction — exactly what that node's own prompt warned about, in those words.

**That is a design failure, not an agent failure.** Any step that depends on an
agent voluntarily running a bookkeeping command at the end of its turn gets
skipped some fraction of the time, and the fraction is not small.

Fixed by the rule this repo already learned: `ledger_triage.py` never asks the
lane that made a prediction whether it came true — it reads the grade off the
artifact. `reconcile` reads `OVERTURNED` / `CONFIRMED` out of the review's
register row and applies it, first thing, every turn. The voluntary command
stays as the fast path.

It will not guess: a row with neither word, or **both**, is left alone — a
review that confirms one claim and overturns another is a real thing to write
and an impossible thing to apply automatically, and an unjust `wasted` poisons
the yield measure in the other direction.

⚠️ **It cost three bugs in five minutes, two the same class.** Register 578
opens `**REVIEW OF D8 ...**` in full capitals and both `of` and `review` were
matched case-sensitively; the fix then shadowed the outer regex match so
`m.group(1)` raised. The register's house style is a shouted bold headline, so
every keyword match over it is folded in one place now — with the node id left
case-sensitive, because folding that lets a token like `a1` in prose read as a
node.

## WHAT THE FIRST REVIEW ACTUALLY FOUND

Worse than a miscount, and only one of the three is about the loop:

1. **S7 asked Cory to create an API key for a service he closed on 08-29** — in
   that same row, verbatim: *"Fantasy nerds cost money"*. A16's body recorded
   the closure and its **head** went on presenting an open ask, so a haiku node
   read it as live and brushed the standing no-purchase ruling. Head now marked.
2. **`weekly-recap.yml` has failed all twelve of its newest runs** (weeks 5-16)
   on a Resend 403, unverified sending domain — **the league has had no
   recaps**. Filed as "set the secrets" by someone who had not read a log.
3. **The triage signal shipped that morning could not fire at all** — a cell
   reading exactly `CORY` returns 0 on the file. Rule 3e pointed at same-day
   code. Rebuilt on the cell **head**, because the first attempt searched the
   whole row and read genuinely-open A26 as closed off a body that merely
   *discusses* a ruling. **7 of 24 rows genuinely wait on Cory.**

## IT RUNS WITH NO SESSION AND NO HUMAN (register 587)

`agent-loop.yml` wrote the prompts for free every morning and **nothing could
RUN one without a live Claude session holding MCP tools.** The moment that
session ended, prompts piled up unspawned.

**The obvious fix was measured and it failed.** A scheduled task firing a FRESH
session does not get the repository — an environment's `repositories` list makes
the environment *discoverable for* a repo, it does not check the code out. The
control session (sonnet, $0.20) **stalled at "Waiting on permission: Add Repo"**:
it did not fail, it sat waiting for a human, which is the worst mode there is for
unattended work. Child sessions created BY a running session do inherit the
checkout — that is why the four live dispatches worked — but that path needs a
parent alive.

So execution runs in **GitHub Actions**, where the repo is always present and
nothing can prompt: `agent-execute.yml`, headless `claude-code -p` reading
`ANTHROPIC_API_KEY` from a GitHub environment.

⚠️ **That harness was not as proven as its own comment claimed.** `annual.yml`
says *"the harness … is proven now"* and **has never run — zero runs.** What was
proven is the KEY PATH, once, on 2026-08-09; re-dispatched 2026-12-30, still
green. The headless RUN had never executed. Rule 3e.

| run | what it proved |
|---|---|
| dry | picked a node, assembled **6,136 bytes** in CI, both guards passed |
| live 2 | executed **S27** and pushed — first unattended turn; caught that A25's own 09-05 default is 16 weeks past |
| live 3 | generated a NEW node **D29**, 7,374 bytes, ran it, **and the agent closed its own node** — the closer correctly left it alone |

D29's finding is register 586: the weather capture asks open-meteo for
**precipitation only** and takes wind from nflverse `games.csv`, which carries it
only *after* a game is played — so every upcoming game gets no wind.

**Token-conscious by construction:** one node per run · `--max-tier 2` keeps this
path on cheap work, so a study stays with a watched session that can give it opus
· the model comes from `policy.py` via the node, never from the workflow and
never from whoever triggered it · 07:17Z daily, ~42 of 400 weekly units. The real
limit is API tokens, not units, so the cadence rises only on measured yield.

## AGENTS DO NOT CLOSE THEIR OWN NODES — FOUR OF THE FIRST SEVEN DIDN'T

An open node holds its dedupe key so the work cannot be re-offered, counts as
neither useful nor wasted, and is then requeued by `retry_stale` — **paying twice
for finished work.**

`close_from_runner.py` reads the outcome word the agent was asked to write and,
when it did not, **infers from the diff — observation, not a guess**: changed →
`found` (conservative), clean → `nothing` (an honest null). Both err toward
underselling, review can overturn either, and a node the agent DID close is left
exactly as it left it.

⚠️ **Its first six controls all passed while it was broken.** They exercised two
pure functions and never called `graph.close`, whose fourth POSITIONAL argument
is `produced` — so it raised `TypeError` on the first real node with six green
controls saying nothing. Rule 3f: the controls tested the parts, not the path.
Eight now, two running the whole close against a real graph.

## A RENAMED DEDUPE KEY VOIDS THE VERDICT ATTACHED TO IT

Found in the first full CI run. A `wasted` or `refused` verdict is supposed to
stick **forever** — that is the mechanism stopping a declined question coming
back every morning, and it is why Cory's rulings are written closed rather than
dated.

**But the verdict sticks to a KEY, and a generator rewrite silently changes
keys.** S7 was overturned by review and closed `wasted` under
`asks:waiting-sweep`; rewriting `site_candidates` renamed that signal to
`cory-asks-triage`, so the identical work came straight back as S27 and dedupe
could not see it. That re-emission happened to be legitimate — the signal was
broken and had just been fixed — but **legitimate by accident**, and the next
rename will not be.

`graph.orphaned_keys` reports, every turn, any closed node whose key no
generator offers any more. **It does not block**: retiring a signal is a real
thing to do, so the rename is made visible rather than refused.

⚠️ **Its own first output was noise.** Two of three hits were correct
retirements — `claim:K1` went because K1 graded FALSE and its subject joined
`MEASURED_DEAD`, and `design-review:2026-12` rolls over by month by design.
Reporting those teaches the reader to skip the list, which is register 319
committed by the tool built to prevent it. Narrowed to `wasted`/`refused`, with
periodic keys excluded.

## THE FIRST DESIGN REVIEW — what the charter produced

`draft/audit/DESIGN-REVIEW-2026-12-30.md`, measured before and after on phone
390 and desktop 1440:

| | before | after |
|---|---|---|
| effectively invisible text (under 2:1) | **604** pieces on 14 pages | **0** |
| below the 4.5:1 accessibility bar | **1,904** of 11,025 | **0** of 10,945 |
| text within 6px of its card's edge | **329** on 10 pages | **0** |
| home page height (phone / desktop) | 5,297 / 3,477px | **−26% both** |
| type sizes on home (phone / desktop) | 21 / 25 | **7 / 7** |

That third row is *"you didn't really fix the cut off margins"*, measured for
the first time. And it **root-caused the class, not the instance**: the site
went dark→light in August and ~60 CSS rules kept their pale text — register 531
generalised. The context block handed it that row as the closest prior instance
of its own job.

It also honoured the charter's hardest clause and named what it **removed**: a
duplicate vote notice, two large nav buttons, and the buy-in/pot/weekly-high
tiles (all three numbers still live below).

**Verified rather than relayed:** on `main` (25 files, 634 insertions),
`every_route_renders` green after a 25-view edit, and `access_guard` /
`member_access_rule` / `commissioner_self_prize_route` green — no commissioner
tool leaked to members in a redesign that touched the member header.

## THE OBJECTIVE FUNCTION — `draft/agents/scoreboard.py`

Printed above the work on every turn, because measured on 2026-12-30 **zero of
the streams referenced the draft outcome at all.** The loop was busy and not
accountable.

The shipped engine finishes **8th of 10** (7.80 mean rank over 30 seat-years)
and takes a top-3 seat in **10%** of them against a 30% chance rate — below
luck. **Reweighting is a CLOSED question**: six configurations were measured
and every paired CI spans zero, so `reweight` and `weight arm` are on the
refusal list. Top-3 needs better projections or a different selection rule.

## SPEND — `draft/agents/budget.py`

Cory asked for *"smart and token conscious"*. The per-turn caps answered the
first half: 4 nodes, 1 opus, cheapest-first, priced by task class so no
generator can award itself the big model. **Nothing answered the second half** —
4 a day is ~28 a week and ~120 a month, and nothing was counting.

⚠️ **A ceiling alone is the wrong instrument.** A loop that spends its whole
allowance on work that lands is doing exactly what it should; one that spends a
tenth of it on nothing is the failure. So spend is reported **against yield**,
and the thing it escalates on is **cost per useful node**. A ceiling breach
**holds the turn** rather than warning, because the caps cannot produce one on
their own — a breach means they were raised, bypassed, or something is
dispatching outside the loop.

An honest `nothing` counts as useful. A budget that punished nulls would teach
every generator to manufacture positives.

⛔ **The honest limit, stated rather than papered over: it counts NODES AND
THEIR TIER, not tokens.** The dispatcher gets a session id back and no
accounting, so tier is a cost proxy weighted by the ladder — a node that runs an
hour and one that exits in a minute count the same. It is still the right shape
for catching *more opus than the cap allows* and *a month of spend with nothing
to show*.

⚠️ **Its own known-positive caught the bug that mattered**: zero useful nodes
made `cost_per_useful` return `None`, and the alarm guarded on `is not None` —
so **spend that bought nothing was the one case the "buying nothing" alarm
could not fire in.** It reads `inf` now, with a regression control.

Today: **44 units in 7 days against a 400 ceiling, 11.0 units per useful node,
4 of 4 closed useful.**

## THE LOOP MEASURES ITS OWN YIELD, OR IT CANNOT IMPROVE

A node ends with an OUTCOME and **what it produced** — a register row, a ledger
id, a commit. `yield_report` groups that by the SIGNAL that emitted it, because
the signal is the thing that can be changed.

**⚠️ `nothing` IS A GOOD OUTCOME AND IS NOT COUNTED AS WASTE.** A graded null is
knowledge — Rule 3e, GRADING-POLICY, and every "we tested it and it LOST" entry
on WHAT-STUCK. A yield measure that punished nulls would teach every generator
to emit work that *looks* productive, which is worse than a quiet stream. Only
`wasted` — the premise was wrong, the file was not there, the claim had already
shipped — counts against a signal, because that is the generator's fault.

`meta` fires on a stream that is silent **or** one whose waste rate is over 40%
across 5+ closed nodes. Both bars matter: a rate off two nodes is noise, and
this repo has a rule about reading numbers inside one SE.

**And a refusal sticks.** A node the agent correctly declined, or whose premise
was wrong, is never re-emitted — otherwise it returns every morning forever,
which is the Odds API coming back three times, mechanised. An honest `nothing`
*may* return, because the evidence underneath it moves.

## ONE DEFINITION OF ANYTHING THAT LISTS THE STREAMS

`graph.WATCHED_STREAMS`. Three separate hand-written tuples existed and adding
`promote` broke two of them, adding `football` broke a third — correctly, and
expensively. **A list of streams written by hand in N places goes stale the
moment stream N+1 exists.**

## THE SPEND, WHICH IS THE WHOLE TOKEN-CONSCIOUSNESS STORY

**A generator that picks its own model picks the big one, every time, because
the big one is never *wrong* — only expensive, and the cost lands where nobody
is looking.** So the model is a FUNCTION of the task's declared class:

| class | model / effort | floor reason |
|---|---|---|
| `sweep` | haiku / low | a count over a committed store; re-running it catches a wrong one |
| `triage` | haiku / medium | a misfiled row is invisible rather than wrong |
| `probe` | sonnet / medium | must ship a known-positive AND a known-negative (Rule 3e) |
| `surface` | sonnet / medium | site work that moves no number; wrong is visible at once |
| `study` | opus / high | graded against a constructed null, paired, with a CI |
| `fix` | opus / high | changes a number Cory acts on; the proving is the expensive half |
| `synthesis` | opus / xhigh | a confident wrong summary is caught by nothing downstream |

Three named escalation rules buy one tier each — `touches_a_number`,
`unbackfillable`, `reopened` — **capped at two**, because a task that keeps
failing at opus does not need more opus. **There is no de-escalation rule on
purpose:** "this looks easy" is the judgement the table exists to replace.

And four caps that are not negotiable by a generator:
* `MAX_PER_TURN = 4`
* `MAX_DEAR_PER_TURN = 1`, and **the dear slot is RESERVED** — see below
* each generator caps its own emissions per run
* the dedupe key, so a daily generator does not re-emit yesterday's work

## WHAT THIS GOT WRONG ON ITS FIRST RUN — read these before changing it

Four defects, every one found by **reading the output instead of the exit
code**, and every one of them passed its own happy path:

1. **The data stream emitted zero, honestly and uselessly.** It looked for a
   class with no `control` or no `fallback`; all 14 carry both, so it could not
   have fired on any registry this repo would ever have — while three real gaps
   sat in the same file. *A signal that is already satisfied is a silent
   stream, and a silent stream reads exactly like a healthy one.*
2. **Meta fired for all three streams on the turn each produced work.** The
   batch list was eager, so `meta_candidates` read an empty graph — three
   spurious `synthesis` nodes at opus/xhigh, the most expensive mistake the
   file can make.
3. **Cheap work starved the experiments to zero.** Cheapest-first plus a turn
   cap filled the turn with four site nodes and held all three studies. Run
   daily that is a loop that never experiments, which is the first thing Cory
   asked for. Cheapest-first still governs the ORDER work runs in; it must not
   decide who gets in.
4. **The workflow did not parse.** A `python3 - <<'PY'` body must start at
   column 0 and a `run: |` scalar needs every line indented. **A workflow that
   does not parse fails SILENTLY** — GitHub never runs it and nothing says so.

2 and 3 are pinned by name in the suite. 1 has
`test_THE_DATA_SIGNAL_CAN_ACTUALLY_FIRE`. 4 has a guard whose own first version
matched the literal `<<EOF` and fired on the `$GITHUB_OUTPUT` delimiter and on
the comment explaining the ban — Rule 3f's "sweep that matched on vocabulary",
arriving inside the fix for it.

## THE SIGNALS EACH STREAM READS

* **study** — `ledger_triage.py --json` (overdue rows whose evidence IS on
  disk) · `projection_breadth.js --emit` (axes past their committed date)
* **site** — routes with no suite naming them (7 of 26 on 12-30, including
  `memberweek`, where the fabricated win-odds column lived for months) ·
  CORY-ASKS rows still on him
* **data** — `source_registry.json`: a fallback recorded DEAD, a class with no
  independent fallback, and **a source that works with nothing running it**
  (`weather`: open-meteo + `game_weather.py`, `workflow: "none — unwired"`).
  That third signal is the sharpest and was nearly missed — found only because
  the no-source signal did NOT fire on weather and somebody asked why.
* **meta** — a stream that has emitted nothing. **Deliberately the rarest node:
  a system that spends its budget building tools to build tools has stopped
  improving and started nesting.**

## THE RULES EVERY DISPATCHED AGENT INHERITS

`graph.STANDING` is injected into every prompt, because **a fresh agent has no
memory of a ruling and the Odds API came back three times.** It carries: no paid
props ever · tools stay commissioner-only · a null is a bug report until the
probe returns a positive · a number is not a finding without its distribution ·
read the constant not the prose · 2023 is a blind fold · do not backfill.

Add a ruling to that list and every future agent gets it. That is the only
place it needs to go.

## WHAT IS NOT AUTOMATED, AND WHY

`loop.py` **prints** the `create_session` calls; it does not make them. A python
file cannot reach the session API — but more to the point, the step that turns
machine-written prompts into paid agents should be a thing somebody can read on
the morning it runs, not a side effect buried in a cron.
