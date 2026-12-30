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
| `draft/agents/generators.py` | the three streams — they write the prompts |
| `draft/agents/loop.py` | one turn: generate, validate, pick within caps |
| `draft/agents/quiet_streams.py` | which streams stopped producing |
| `.github/workflows/agent-loop.yml` | the free half, on a timer |
| `draft/tests/test_agent_loop.py` | 24 controls, including three by name |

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
