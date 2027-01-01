#!/usr/bin/env python3
# TERRITORY: A
"""THE GENERATORS — they read the repo and WRITE THE PROMPTS. Nobody types one.

Cory, 2026-12-30: *"I don't want to have to do my own prompts this system needs
to be self sustaining and improving."*

⛔ THE RULE THAT MAKES THIS HONEST: A GENERATOR MAY ONLY EMIT WORK IT CAN POINT
AT. Every node it writes names the file whose contents made it emit that node,
and `graph.validate` refuses a node whose evidence does not exist. A generator
that invents plausible work is worse than one that emits nothing, because
plausible work consumes exactly the budget real work needed — and this repo has
measured the shape: 59 of 96 overdue ledger rows named no artifact at all, so
grading them meant reading them by hand first.

── WHAT EACH STREAM READS ───────────────────────────────────────────────────

  study   `ledger_triage.py --json`     overdue rows whose evidence IS on disk
          `projection_breadth.js --emit` axes with no live arm, past their date
  site    routes with no suite naming them · CORY-ASKS rows still on him
  data    `source_registry.json` × DATA-LIFECYCLE's eight questions:
          a class with no control, no cadence, or exactly one source
  meta    a stream that emitted nothing for N days — write it a NEW generator

Each generator is a plain function returning candidate dicts, so each can be
tested on a fixture without the graph, the dispatcher or a network.

⚠️ `--emit` AND `--json` ARE SHELLED OUT TO, NOT REIMPLEMENTED. Rule 11: the
answer already exists in a tool with its own controls, and a second
implementation is a second thing to be wrong. `projection_breadth.js` exits 1
when an axis deadline has passed, which is its normal state and not an error,
so its exit code is ignored and its STDOUT is parsed.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import subprocess

from . import graph
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]

#: Prompts carry this so a fresh agent cannot rediscover a settled question.
#: The text itself lives in graph.STANDING; the dispatcher injects it.
PREAMBLE = (
    "You are one node of a self-sustaining loop in cjsimms09/maga-league. The "
    "work below was generated from the repo's own state — nobody typed it. Do "
    "EXACTLY this node and stop; do not widen the scope.\n")


def _run(cmd: list[str], cwd: pathlib.Path = ROOT) -> str:
    """STDOUT, exit code ignored. Several of these tools exit 1 as their normal
    state (an axis past its date, a ledger with overdue rows) and treating that
    as failure is how a generator goes quiet while everything is fine."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=900)
        return p.stdout or ""
    except (OSError, subprocess.SubprocessError):
        return ""


# ── STUDY ────────────────────────────────────────────────────────────────────

def study_candidates() -> list[dict]:
    out: list[dict] = []

    #: ① the overdue rows whose evidence is ALREADY on disk. ledger_triage was
    #: built on 2026-12-24 for exactly this question and reports its own
    #: controls, so a run that did not pass them is not read.
    raw = _run([sys.executable, "draft/tools/ledger_triage.py", "--json"])
    try:
        tri = json.loads(raw)
    except ValueError:
        tri = {}
    if tri.get("controls_passed"):
        gradeable = [i for i in tri.get("items", [])
                     if i.get("category") == "GRADEABLE NOW"]
        #: oldest first, and only a handful per run — a generator that dumps
        #: 33 opus nodes in one morning is not token-conscious, it is a bill.
        for i in sorted(gradeable, key=lambda x: -(x.get("days_overdue") or 0))[:4]:
            pid = i["pid"]
            ev = [p for p in (i.get("found") or []) if (ROOT / p).exists()]
            if not ev:
                continue
            out.append({
                "stream": "study", "task_class": "study",
                "escalations": ["reopened"] if (i.get("days_overdue") or 0) > 90
                               else None,
                "title": f"Grade {pid} — {i['days_overdue']}d overdue, evidence on disk",
                "dedupe_key": f"grade:{pid}",
                "evidence": ev + ["PREDICTION-LEDGER.md", "GRADING-POLICY.md"],
                "consequence": (
                    f"Write the grade into {pid}'s row in PREDICTION-LEDGER.md: "
                    "the outcome cell AND the what-changed cell, plus a "
                    "successor row or a tombstone. CI fails on a grade that "
                    "moved nothing."),
                "writes": ["PREDICTION-LEDGER.md", "DEFECT-REGISTER.md"],
                "prompt": (
                    f"{PREAMBLE}\n"
                    f"GRADE PREDICTION {pid}. It is {i['days_overdue']} days past "
                    f"its grade-by date and every artifact it names is on disk, "
                    f"so the evidence is not the obstacle:\n"
                    + "".join(f"  - {p}\n" for p in ev) +
                    f"\nRead {pid}'s row in PREDICTION-LEDGER.md in full. It "
                    "states its own SKILL DESIGN and CONSEQUENCE ROUTE — honour "
                    "both; do not invent a different test.\n\n"
                    "GRADE IT AGAINST ITS OWN STATED BAR, and before you write "
                    "any number down, run your probe once against a case whose "
                    "answer you already know (Rule 3f). State the CI. If it "
                    "spans zero, say so in the same sentence as the point "
                    "estimate.\n\n"
                    "THEN: fill the outcome cell and the what-changed cell, and "
                    "add either 'SUCCESSOR: P<n>' with a new preregistered row "
                    "or 'LINE RETIRED: <why no further version is worth "
                    "buying>'. `node draft/tools/prediction_ledger_check.js` "
                    "must pass before you push.\n\n"
                    "If the evidence turns out not to settle it, say so and "
                    "move the date WITH A REASON rather than grading on vibes."),
            })

    #: ② the projection axes with no live arm, past their committed date.
    #: projection_breadth already writes ledger-ready rows; we turn each into a
    #: node rather than asking an agent to re-derive the list.
    emit = _run(["node", "draft/tools/projection_breadth.js", "--emit"])
    axes = re.findall(r"AXIS \"([a-z_]+)\" \(([^)]+)\) has NO LIVE ARM and its "
                      r"committed date (\d{4}-\d{2}-\d{2}) has passed", emit)
    for key, label, date in axes[:2]:
        out.append({
            "stream": "study", "task_class": "study",
            "escalations": ["touches_a_number"],
            "title": f"Build and grade the {key} arm — committed {date}, no live arm",
            "dedupe_key": f"axis:{key}",
            "evidence": ["draft/tools/projection_breadth.js",
                         "BLEND-SEARCH-DESIGN.md",
                         "draft/data/weekly_own/grades_2026.json"],
            "consequence": (
                "Beats the champion on start/sit over four graded weeks → file "
                "for the best-of-K gate. Does not → the axis closes WITH A "
                "NUMBER on WHAT-STUCK.md, and projection_breadth's date moves "
                "with the reason."),
            "writes": ["draft/backtest/", "draft/data/", "PREDICTION-LEDGER.md"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"THE '{label}' AXIS ({key}) HAS NO LIVE ARM AND ITS COMMITTED "
                f"DATE {date} HAS PASSED. `draft/tools/projection_breadth.js` "
                "reports it every run and nobody has acted.\n\n"
                "READ FIRST: BLEND-SEARCH-DESIGN.md. It describes the exact "
                "trap this axis would otherwise die of — P3 and P4 both did. "
                "Tier 1 is ONE arm per signal; BEST-OF-K is the null still "
                "owed.\n\n"
                "BUILD the arm, then GRADE it walk-forward against the live "
                "champion on the SHARED population, paired per player-week. "
                "2023 is a BLIND FOLD held by P347 — "
                "draft/data/blind_folds.json refuses it at the door; do not "
                "route around that.\n\n"
                "CONTROLS ARE NOT OPTIONAL: a known-positive (a planted effect "
                "it must detect) and a known-negative (a case it must call "
                "null). Without both, a null here is evidence of nothing.\n\n"
                "Preregister the claim in PREDICTION-LEDGER.md BEFORE you read "
                "the fold, with its LEARNING TARGET, SKILL DESIGN, CONSEQUENCE "
                "ROUTE and the artifact it will be graded from."),
        })
    return out


# ── SCOREBOARD ───────────────────────────────────────────────────────────────

#: ⛔ THE LOOP HAD A SCOREBOARD AND THE GENERATORS NEVER READ IT (A, 2026-12-31,
#: register 598). `scoreboard.py` knows the one number the whole loop exists to
#: move -- the shipped engine finishes 7.80 of 10 on 30 seat-years, top-3 in 10%
#: of seats against a 30% chance rate -- and it knows what the next lever is,
#: because it carries the finding verbatim: *"every paired CI spans zero across
#: 30 seat-years (register 317); six configurations land in the same place, so
#: reweighting is a closed question -- top-3 needs better projections or a
#: different selection rule."*
#:
#: `generators.py` imported `graph` and never `scoreboard`. So the module that
#: decides WHAT WORK EXISTS could not see the number, and the queue drifted off
#: it: measured the day this was written, 12 of 19 ready nodes were site/review
#: and the number had not moved in 129 days. That is not a lazy loop -- it shipped
#: three things and found six in its first two days -- it is a loop pointed
#: somewhere other than the scoreboard.
#:
#: ⚠️ IT EMITS AT MOST ONE NODE, AND ONLY WHEN THE QUEUE HOLDS NOTHING AIMED AT
#: THE LEVER. A generator that fires on "the number has not moved" every single
#: run would emit one opus study a day forever, which is exactly the failure the
#: 08-19 meta-node bug produced (three spurious opus nodes on the first run, the
#: most expensive mistake this file can make). The number moving is RARE by
#: nature: a seat-rank re-measurement is a month of work, not a daily chore.
STALL_DAYS = 30

#: ⚠️ THIS LIST HELD `axis:` FOR TEN MINUTES AND THAT WOULD HAVE SHIPPED A
#: GENERATOR THAT NEVER FIRES. The real queue holds `axis:efficiency` and
#: `axis:opponent`, so silencing on a live projection-axis node meant the
#: SELECTION RULE -- the half of the lever that has never been tried at all --
#: waited behind two studies that are each a month of work. Caught by running it
#: against the real graph instead of only against the controls, which is the same
#: "installed inert" failure as the publish-gate sweep the same night.
#:
#: It does not need `axis:` anyway: `graph.offer` ALREADY makes a key stick once
#: its node is closed or refused (a finding, a refusal and a wasted premise all
#: stop re-emission -- the comment there records the D8/D16 double-pay bug this
#: prevented). So this generator may be permissive; the graph is what stops the
#: loop buying the same study twice.
_LEVER_KEYS = ("selection_rule",)


def scoreboard_candidates(graph_doc: dict, today: dt.date | None = None) -> list[dict]:
    """One node aimed at the scoreboard's own named lever, when it has stalled."""
    today = today or dt.date.today()
    try:
        from . import scoreboard
        s = scoreboard.read(today)
    except Exception:                                          # noqa: BLE001
        return []
    if not s.get("available"):
        return []
    #: ⚠️ rule 3e: an unverified lab is not evidence of anything. The scoreboard
    #: reports its own controls; a run that did not pass them is not read.
    if not s.get("controls_all_passed"):
        return []
    days = s.get("days_since_scoreboard_moved")
    if days is None or days < STALL_DAYS:
        return []
    #: already aimed at the lever? then the loop is not off target and this
    #: generator must stay silent, whatever the number says.
    live = [n for n in (graph_doc.get("nodes") or []) if n.get("status") == "ready"]
    if any(str(n.get("dedupe_key", "")).startswith(_LEVER_KEYS) for n in live):
        return []

    rank = s.get("shipped_mean_rank")
    top3 = s.get("shipped_top3_rate")
    chance = s.get("top3_chance_rate")
    return [{
        "stream": "study", "task_class": "study",
        "escalations": ["touches_a_number"],
        "title": (f"The scoreboard has not moved in {days}d — vary the SELECTION "
                  f"RULE, the one lever never tested"),
        "dedupe_key": "selection_rule",
        "evidence": ["draft/backtest/seat_rank_by_arm_lab.json",
                     "draft/agents/scoreboard.py",
                     "draft/tools/draft_plan.js",
                     "DEFECT-REGISTER.md"],
        "consequence": (
            "A selection rule that beats the shipped rule on mean seat rank "
            "across the same 30 seat-years, paired, with a CI that does NOT span "
            "zero → it is the first thing in 129 days with a claim on the engine. "
            "It does not → the rule is exonerated WITH A NUMBER on WHAT-STUCK.md "
            "and the lever moves to projections, which already has arms queued."),
        "writes": ["draft/backtest/", "PREDICTION-LEDGER.md", "WHAT-STUCK.md"],
        "prompt": (
            f"{PREAMBLE}\n"
            f"THE NUMBER THIS LOOP EXISTS TO MOVE HAS NOT MOVED IN {days} DAYS. "
            f"The shipped engine finishes {rank} of 10 on 30 seat-years and lands "
            f"top-3 in {top3} of seats against a {chance} chance rate — BELOW "
            f"LUCK.\n\n"
            "⛔ DO NOT TOUCH THE WEIGHTS. That question is CLOSED and re-opening "
            "it is the single most common waste in this repo: six configurations "
            "were measured across 30 seat-years (`seat_rank_by_arm_lab.json`, "
            "register 317) and EVERY paired CI spans zero — shipped 7.80, need1 "
            "7.13, slot-aware 7.00, auto 7.73, and two arms inert on 30/30 seats. "
            "A seventh weight vector is not an experiment, it is a re-run.\n\n"
            "WHAT HAS NEVER BEEN VARIED IS THE RULE THAT CONSUMES THE SCORE. "
            "Every arm in that lab scores players the same way and then takes the "
            "argmax at each pick. The repo already holds a DIFFERENT rule that "
            "nobody has raced against it: `draft/tools/draft_plan.js`, two "
            "equations with exact seat assignment, which on Cory's real twelve "
            "picks is the only arm of five that draws a second TE and a backup QB. "
            "It has a grade; it has never been put through the seat replay.\n\n"
            "RUN IT THROUGH THE SAME HARNESS, not a new one. "
            "`seat_rank_by_arm_lab.py` is the instrument and its five controls "
            "are what license the comparison — including the one that matters "
            "most: the shipped arm recomputed there must reproduce the committed "
            "replay PER SEAT, so the harness is the same one and not a second "
            "that agrees by luck. Report the result PAIRED against shipped on the "
            "same 30 seat-years, with a sign test beside the t — a rank is "
            "ORDINAL and the t treats 10th→9th and 2nd→1st as one quantity.\n\n"
            "⚠️ EVERY RECORDED ARM CARRIES THE SUPERSEDED `ceiling: 0.45` WHILE "
            "THE SHIPPED CONSTANT IS 0.0 (`engine.js:826`), so no artifact on "
            "disk describes the exact live config. Read the constant; do not "
            "quote a weight from prose.\n\n"
            "2023 is a BLIND FOLD for another lane's prereg "
            "(`draft/data/blind_folds.json`) — the harness refuses it at the "
            "door. Do not route around that.\n\n"
            "Preregister the claim in PREDICTION-LEDGER.md BEFORE you read the "
            "result, with its LEARNING TARGET, SKILL DESIGN, CONSEQUENCE ROUTE "
            "and the artifact it will be graded from. If the rule does not win, "
            "say so plainly and put the number on WHAT-STUCK.md — a null that is "
            "measured and written down is the point of this loop, not a failure "
            "of it."),
    }]


def _scoreboard_controls() -> list[tuple[bool, str]]:
    """Rule 3e/3f: a generator that has never emitted has not been tested."""
    base = {"nodes": []}
    stale = scoreboard_candidates(base, dt.date.today())
    yield_ = [
        (len(stale) == 1,
         f"KNOWN POSITIVE — a stalled scoreboard and an empty queue emits 1 "
         f"node (got {len(stale)})"),
    ]
    #: KNOWN NEGATIVE ① — a node already aimed at the lever silences it.
    aimed = {"nodes": [{"status": "ready", "dedupe_key": "selection_rule"}]}
    yield_.append((scoreboard_candidates(aimed) == [],
                   "KNOWN NEGATIVE — a live selection_rule node silences it"))
    #: KNOWN NEGATIVE ② — a live projection-axis node must NOT silence it: the
    #: two halves of the lever are different experiments, and the real queue
    #: holds both axis nodes, so this is the case that decides whether the
    #: generator ever fires in production.
    axis = {"nodes": [{"status": "ready", "dedupe_key": "axis:efficiency"}]}
    yield_.append((len(scoreboard_candidates(axis)) == 1,
                   "KNOWN NEGATIVE — a live projection-axis node does NOT "
                   "silence it (this is the case that reds if the generator "
                   "is wired inert)"))
    #: AND THE REAL GRAPH, not a synthetic one — the check that caught the
    #: inert wiring.
    try:
        real = json.loads((ROOT / "draft" / "data" / "agent_graph.json").read_text())
        yield_.append((len(scoreboard_candidates(real)) == 1,
                       "KNOWN POSITIVE — fires against the REAL 19-node queue"))
    except Exception:                                          # noqa: BLE001
        yield_.append((False, "could not read the real graph"))
    return yield_


# ── DATA AND CALCULATION SANITY ───────────────────────────────────────────────

def sanity_candidates(graph_doc: dict, today: dt.date | None = None) -> list[dict]:
    """Raise a node only when a number stops making macro sense.

    ⛔ WHY (register 616). Cory, 2026-12-31: *"we also need agents constantly
    checking our data and calculations, we cant afford mistakes. always need to
    ask if we are applying or calculating data correctly, does it make sense
    from a macro, common sense point of view."*

    ⚠️ IT IS SILENT WHEN THE SWEEP IS CLEAN, ON PURPOSE. `sanity.py` runs every
    turn and reports into the GO sweep; a node is only cut when something
    ESCALATING is found. A generator that files a node daily to prove it is
    alive is how a channel becomes wallpaper (register 319), and the loop moves
    one dear node a turn (register 610) -- a decorative node costs a real day of
    experimenting.
    """
    today = today or dt.date.today()
    try:
        raw = _run([sys.executable, "draft/agents/sanity.py", "--json"])
        doc = json.loads(raw) if raw else {}
    except Exception:
        return []
    hits = doc.get("escalating") or []
    if not hits:
        return []

    live = {str(n.get("dedupe_key") or "") for n in graph_doc.get("nodes", [])}
    out = []
    for h in hits[:2]:
        key = f"sanity:{h['file']}:{h['where']}"
        if key in live:
            continue
        out.append({
            "stream": "fix",
            "task_class": "fix",
            "title": f"Does this number make sense? {h['kind']} in {h['file']}",
            "dedupe_key": key,
            "evidence": ["draft/agents/sanity.py", h["file"]],
            "consequence": ("Either the number is corrected and the artifact "
                            "rewritten, or the value is VERIFIED correct and "
                            "added to sanity.VERIFIED_NOT_A_DEFECT with the "
                            "reason it is not a defect -- in the open, where "
                            "the next reader sees it. Silence is not an outcome."),
            "writes": [h["file"], "draft/agents/sanity.py"],
            "escalations": [],
            "created_by": "sanity_candidates",
            "prompt": f"""A MACRO SANITY CHECK FIRED. Decide whether it is a real defect.

  WHERE: {h['file']} :: {h['where']}
  KIND:  {h['kind']}
  WHY IT WAS RAISED: {h['detail']}

⚠️ THE SWEEP IS WRONG MORE OFTEN THAN THE REPO IS. On the day it was built it
raised 4,687 questions, then 89, then 2, and EVERY ONE of those was a naming
collision rather than a defect: `_pct` in this repo means percentage of baseline
(`upside_pct = 238` is correct), `conversion_gap` and `d_brier` are DIFFERENCES
that may be negative, and `{{hits: 3, mae: 1, brier: 12}}` in
exp_analyzer_prior.json are COUNTS of crossovers per metric, not a Brier score.
So your first job is not to fix the number.

DO THIS:
1. OPEN the artifact and read the surrounding keys. What is this quantity
   actually measuring? A name does not tell you its domain -- that is the whole
   lesson behind this tool.
2. Find the code that WRITES it and read how it is computed.
3. Then decide, and do exactly one of:
   a. REAL DEFECT -> fix the calculation, rewrite the artifact, file a register
      row with the before/after numbers, and check whether anything downstream
      consumed the wrong value.
   b. NOT A DEFECT -> add (file, where) to `VERIFIED_NOT_A_DEFECT` in
      draft/agents/sanity.py with a comment naming what the quantity really is
      and that you opened and read it. Do NOT widen a regex to make the noise
      go away: an exception is recorded in the open so the next reader can
      audit it.
4. If it is a defect of a CLASS (every artifact written by one tool), say so --
   one fix to the writer beats N fixes to its output.

⛔ Do not change a weight, a projection or anything the board reads beyond
   correcting the defective value itself.""",
        })
    return out[:1]


# ── OPEN-SOURCE MODELS WORTH COPYING ──────────────────────────────────────────

def scout_candidates(graph_doc: dict, today: dt.date | None = None) -> list[dict]:
    """Go read somebody else's model and report what it does differently.

    ⛔ WHY (register 617). Cory, 2026-12-31: *"we need to be constantly looking
    for new models on github.. see what things these other models are doing that
    we should copy or use.. there are tons of open source fantasy models out
    there"*. The precedent is the best read this repo ever did -- 2026-08-19,
    `ffanalytics/R/calc_projections.R`, which produced
    `DUPLICATE-A-REAL-MODEL-2026-08-19.md` and changed a shipped weight. It
    happened once, by hand. This makes it a standing stream.
    """
    today = today or dt.date.today()
    try:
        #: ⚠️ --no-write IS LOAD-BEARING (register 617). scout.py marks a repo
        #: "seen" when it PROPOSES one, so calling it without this burned both
        #: proposals on a manual run and the stream then offered zero forever
        #: -- a generator silently producing nothing, which is the exact
        #: failure register 611 exists about. Dedupe is the graph's own
        #: dedupe_key, which a closed or refused node keeps for good.
        raw = _run([sys.executable, "draft/agents/scout.py", "--json",
                    "--no-write"])
        doc = json.loads(raw) if raw else {}
    except Exception:
        return []
    #: ⚠️ rule 3e — an unreachable network is a bug report, not "nothing out
    #: there", and it must NOT silently produce zero candidates forever.
    if not doc.get("reachable"):
        return []

    live = {str(n.get("dedupe_key") or "") for n in graph_doc.get("nodes", [])}
    out = []
    for r in doc.get("proposals", []):
        key = f"scout:{r['full_name']}"
        if key in live:
            continue
        out.append({
            "stream": "study",
            "task_class": "study",
            "title": f"Read {r['full_name']} — what does it do that we do not?",
            "dedupe_key": key,
            #: ⚠️ FILES ONLY — the graph validator checks every evidence entry
            #: exists on disk and REFUSED to write the graph when the repo URL
            #: was listed here. The url travels in the prompt instead, which is
            #: where the agent reads it anyway.
            "evidence": ["draft/agents/scout.py",
                         "DUPLICATE-A-REAL-MODEL-2026-08-19.md"],
            "consequence": ("A short written comparison in the shape of "
                            "DUPLICATE-A-REAL-MODEL-2026-08-19.md: what it "
                            "does differently, what is worth copying, and what "
                            "we already do better. Any technique worth taking "
                            "becomes a preregistered arm with its own grade -- "
                            "never a weight change argued from someone else's "
                            "README."),
            "writes": ["DEFECT-REGISTER.md"],
            "escalations": [],
            "created_by": "scout_candidates",
            "prompt": f"""READ A PUBLISHED FANTASY MODEL AND REPORT WHAT IT DOES DIFFERENTLY.

  REPO:     {r['full_name']}  ({r['stars']} stars, {r['language']})
  PUSHED:   {r['pushed_at']}
  LICENCE:  {r['license']}
  WHAT IT SAYS IT IS: {r['description']}
  {r['url']}

THE MODEL FOR THIS WORK IS `DUPLICATE-A-REAL-MODEL-2026-08-19.md`. Read it
first. That read of ffanalytics' calc_projections.R found the reference
implementation uses a weighted Wilcox robust location for the centre, weighted
Harrell-Davis percentiles for floor/ceiling, replacement at
QB13/RB35/WR36/TE13/K8/DST3, and -- the finding that changed a shipped weight --
that it emits rank, floor_rank and ceiling_rank as THREE SEPARATE rankings and
never folds ceiling into value.

WHAT TO PRODUCE:
1. How does it compute a projection? Name the actual estimator, read from the
   code, not the README.
2. What does it do that we do NOT? Be concrete and cite file and function.
3. What do WE do that it does not? An honest comparison runs both ways, and a
   model with 95 stars is not automatically ahead of one built for one league's
   exact scoring.
4. Anything worth copying becomes a PREREGISTERED arm with a grade date -- never
   a weight change argued from someone else's defaults. Say which of our open
   questions it would speak to.

⛔ LICENCE: it is `{r['license']}`. Copying a TECHNIQUE you have read and
   understood is not copying CODE. If you would lift code, say so explicitly and
   stop -- that is a decision for Cory, not for this node.
⛔ Do not install it, do not run it, do not add a dependency. Read it.""",
        })
    return out[:1]


# ── LEAGUE-SPECIFIC HYPOTHESES ────────────────────────────────────────────────

def hypothesis_candidates(graph_doc: dict, today: dt.date | None = None) -> list[dict]:
    """Propose a study the DATA suggested, not one a human wrote down.

    ⛔ WHY (register 612). Cory, 2026-12-31: *"how are we going to make sure we
    are looking for new things to study, look for correlations, look for
    advantages in THIS league specifically?"* Measured that day: every study
    idea in this loop came from a human-written list — `study_candidates` reads
    the ledger backlog, `football_candidates` reads FUTURE-PROOF's twelve named
    claims, `data_candidates` reads a registry of the five classes already in
    use. When those drain, the loop stops experimenting. This is the only
    generator whose input is the league's own history.

    ⚠️ IT PROPOSES A PREREGISTRATION, NEVER A FINDING. `hypotheses.py` scans
    grain-matched (feature, outcome) pairs over THIS league's owner-weeks, holds
    the newest season out, and judges the best pair against a BEST-OF-K
    permutation bar — the null `BLEND-SEARCH-DESIGN.md` calls *"the one this
    program does not yet have and needs most"*. If nothing clears the bar it
    proposes nothing, which is the right answer most days.
    """
    today = today or dt.date.today()
    try:
        raw = _run([sys.executable, "draft/agents/hypotheses.py", "--json"])
        props = json.loads(raw) if raw else []
    except Exception:
        return []
    if not props:
        return []

    live = {str(n.get("dedupe_key") or "") for n in graph_doc.get("nodes", [])}
    out = []
    for pr in props:
        key = f"hypothesis:{pr['feature']}->{pr['outcome']}"
        #: ⚠️ a closed or refused node's key STICKS, so a hypothesis that was
        #: already graded is never re-proposed — that is the whole point of
        #: holding the fold.
        if key in live:
            continue
        grade_by = (today + dt.timedelta(days=14)).isoformat()
        out.append({
            "stream": "study",
            "title": (f"THIS league: does {pr['feature']} predict "
                      f"{pr['outcome']}? (candidate, best of K={pr['K']})"),
            "dedupe_key": key,
            "created_by": "hypothesis_candidates",
            "touches": ["draft/backtest/", "PREDICTION-LEDGER.md"],
            "prompt": f"""PREREGISTERED TEST OF A CANDIDATE THE DATA PROPOSED — NOT A FINDING.

`draft/agents/hypotheses.py` scanned this league's own owner-weeks and this pair
was the best of K={pr['K']} grain-matched (feature, outcome) pairs. It cleared a
best-of-K permutation bar of {pr['best_of_k_bar']} over {pr['permutations'] if 'permutations' in pr else 400} shuffles.

  HYPOTHESIS: {pr['hypothesis']}
  TRAIN: seasons {', '.join(pr['train_seasons'])}, n = {pr['n']}, r = {pr['r_train']}
  HELD OUT FOR THIS TEST: {', '.join(pr['holdout'])} — the scan has NEVER read it.
  {pr['null']}

WHAT TO DO, AND NOTHING MORE:
1. Read `draft/agents/hypotheses.py` first, especially the GRAIN comment. The
   first run of this tool proposed `waiver_position -> season_rank` at r = -0.94
   and it was ARITHMETIC: this league's waiver order is inverse standings
   (measured waiver_position = 11 - rank in all four seasons), and both sides
   were season constants repeated across 18 weeks, so its "n = 540" was
   pseudo-replication over 40 owner-seasons. Check your pair is not a cousin of
   that before you spend a run on it.
2. Compute the SAME association on the held-out season only. Report the holdout
   r beside the train r. Expect shrinkage; a candidate that does not shrink at
   all is more suspicious than one that halves.
3. CONTROL FOR THE NAMED CONFOUND: {pr.get('grade_must_control_for', 'none recorded')}
   Report the partial association as well as the raw one. If the association
   vanishes once the confound is partialled out, say so plainly — that is a
   complete and valuable result.
4. File a PREDICTION-LEDGER row with the learning target, the skill design and
   the consequence route (CI fails without all three), and a DEFECT-REGISTER row
   with the numbers. A null is a finding: write `NOTHING — <reason>`, never
   silence.
5. Do NOT change a weight, a projection or anything the board reads. This is a
   measurement. If it survives the holdout AND the confound, the consequence is
   a follow-up node that proposes the change, with its own prereg.

⛔ Refuse any fold `draft/data/blind_folds.json` says another prereg holds blind.
⛔ Do not scan for more pairs and report the best one you find. The K above is
   the number this candidate was judged against; widening the search without
   widening K is how P3 and P4 died.""",
            #: `study` is the policy table's own class for a preregistered
            #: measurement — the loop resolves model and effort from it, never
            #: from what the generator thinks the work deserves (register 571:
            #: a generator that picks its own model picks the big one).
            "task_class": "study",
            "evidence": [
                "draft/agents/hypotheses.py",
                "draft/data/league_history.json",
                "draft/data/blind_folds.json",
                "BLEND-SEARCH-DESIGN.md",
                "GRADING-POLICY.md",
            ],
            "consequence": (
                f"A PREDICTION-LEDGER row carrying the holdout r beside the "
                f"train r ({pr['r_train']}) and the partial association with "
                f"the confound removed, plus a DEFECT-REGISTER row. If it "
                f"survives both, a follow-up node proposes the change with its "
                f"own prereg; if it does not, the row says NOTHING — <reason>, "
                f"which closes the loop just as well. Grade by {grade_by}."),
            "writes": ["PREDICTION-LEDGER.md", "DEFECT-REGISTER.md"],
            "escalations": [],
        })
    return out[:1]


# ── SITE ─────────────────────────────────────────────────────────────────────

#: ⛔ THE TRIAGE SIGNAL WAS BROKEN AND A REVIEW NODE CAUGHT IT (R19, register
#: 580): the rule was a table cell reading exactly `CORY`, which "returns 0 on
#: the file both before and after S7, so as written it cannot fire" — rule 3e,
#: pointed at code written the same day. The earlier rule it replaced (any `A<n>`
#: row mentioning Cory in its first 160 characters) returns 11 and is ALSO
#: wrong: most of those are already ruled, closed or delegated, which is why S7
#: asked Cory to create an API key for a service he had CLOSED on 08-29 saying
#: *"Fantasy nerds cost money"* — a cheap node brushing against the standing
#: no-purchase ruling because its premise was false.
#:
#: The real signal is a row in the WAITING ON CORY section with no terminal
#: marker in it. Controlled both directions below: A26 must read OPEN, A24 —
#: which is itself a standing ruling — must read CLOSED.
_ASK_TERMINAL = re.compile(r"✅|RULED|CLOSED|ANSWERED|WITHDRAWN|SUPERSEDED", re.I)


def _asks_waiting_on_cory() -> list[str]:
    """Row ids in CORY-ASKS.md that genuinely still need a ruling."""
    f = ROOT / "CORY-ASKS.md"
    if not f.exists():
        return []
    lines = f.read_text(errors="replace").split("\n")
    try:
        start = next(i for i, l in enumerate(lines)
                     if l.startswith("## WAITING ON CORY"))
    except StopIteration:
        return []
    end = next((i for i, l in enumerate(lines[start + 1:], start + 1)
                if l.startswith("## ")), len(lines))
    out = []
    for l in lines[start + 1:end]:
        s = l.strip()
        if not s.startswith("|") or re.match(r"^\|[\s:|-]+\|$", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if not cells or not re.match(r"^\*{0,2}[A-Z]+-?\d+", cells[0]):
            continue
        #: ⚠️ ONLY THE HEAD OF THE DESCRIPTION CELL. The first version searched
        #: the WHOLE row and A26 — genuinely open — read as closed because its
        #: thousand-character body DISCUSSES a prior ruling. Matching a keyword
        #: anywhere in an essay is the same mistake as quoting a number without
        #: its distribution (Rule 3i). The convention these rows actually use is
        #: a marker at the START of the cell: `**✅ RULED 2026-09-02 —`,
        #: `**✅ CLOSED —`, `✅ **RULED BY CORY`.
        head = (cells[1] if len(cells) > 1 else "")[:70]
        if _ASK_TERMINAL.search(head):
            continue
        out.append(re.sub(r"[^A-Za-z0-9-]", "", cells[0]))
    return out


def _ask_controls() -> list[tuple[bool, str]]:
    """Rule 3e for the signal a review node found could not fire."""
    got = _asks_waiting_on_cory()
    return [
        (bool(got), "KNOWN POSITIVE — the ask signal returns something; the "
                    "rule it replaced returned 0 on this file (register 580)"),
        ("A26" in got, "KNOWN POSITIVE — A26 (the member win-odds line, "
                       "unanswered and only Cory's) reads as OPEN"),
        ("A24" not in got, "KNOWN NEGATIVE — A24 is itself a standing ruling "
                           "('Keep everything private form other owners') and "
                           "must NOT read as waiting"),
        ("A23" not in got, "KNOWN NEGATIVE — A23 is the no-paid-props ruling, "
                           "closed, and asking it again is the exact failure "
                           "register 580 found"),
    ]


#: ── THE DESIGN AGENT'S JOB, IN CORY'S WORDS (2026-12-30) ────────────────────
#:
#: "desgin agents job is to ensure a fun, clean, professional website for league
#:  members at all times. should not be too busy, easy to use and understand and
#:  fun for the league. it has ability to change everything from theme, to
#:  design overhauls when needed to improve fun, clean, professional site"
#:
#: This is a STANDING CHARTER, not a task. It is quoted into every site node so
#: the agent is judged on the five things he named — fun · clean · professional ·
#: not too busy · easy to understand — and knows it may change the theme and do
#: a real overhaul rather than only patch a margin.
#:
#: ⚠️ TWO LIMITS, AND NEITHER IS A STYLE OPINION:
#:
#:  ① THE WAR ROOM IS NOT THE MEMBER SITE. His charter says "for league
#:    members". The member pages — history, standings, money, matchup — are
#:    where it has free rein. The draft board and the in-season decision
#:    surfaces are governed by LEARNING-CONSTITUTION: a change to the ORDERING,
#:    DEFAULTS or SALIENCE of a decision surface carries a Tier and is a
#:    decision for Cory, not an agent. Making those pages prettier is allowed;
#:    moving what the eye lands on first is not.
#:
#:  ② MEMBERS GET RESULTS, NEVER TOOLS (A24, ACCESS-RULE.md — Cory,
#:    2026-09-02: "Keep everything private form other owners.. trust wire"). A
#:    redesign that surfaces a commissioner instrument to members breaks a
#:    standing ruling, however clean it looks.
DESIGN_CHARTER = (
    "THE DESIGN AGENT'S JOB, IN CORY'S OWN WORDS (2026-12-30): \"desgin agents "
    "job is to ensure a fun, clean, professional website for league members at "
    "all times. should not be too busy, easy to use and understand and fun for "
    "the league. it has ability to change everything from theme, to design "
    "overhauls when needed to improve fun, clean, professional site\"\n\n"
    "YOU ARE JUDGED ON THE FIVE THINGS HE NAMED: fun · clean · professional · "
    "NOT TOO BUSY · easy to use and understand. You MAY change the theme and "
    "you MAY do a real overhaul — he said so explicitly. A timid margin patch "
    "when the page is genuinely cluttered is not doing the job.\n\n"
    "⚠️ 'NOT TOO BUSY' IS THE ONE THAT CONSTRAINS THE OTHERS. Adding a badge, a "
    "sparkline and a tooltip makes a page look designed and harder to read. If "
    "your change adds elements, say what you REMOVED.\n\n"
    "⛔ TWO LIMITS, NEITHER A STYLE OPINION:\n"
    "  ① THE WAR ROOM IS NOT THE MEMBER SITE. His charter says 'for league "
    "members'. Member pages — history, standings, money, matchup — are yours. "
    "The draft board and in-season decision surfaces are governed by "
    "LEARNING-CONSTITUTION: changing the ORDERING, DEFAULTS or SALIENCE of a "
    "decision surface carries a Tier and is Cory's call, not yours. Making "
    "those pages prettier is allowed; moving what the eye lands on first is "
    "not. If your change would, build it and FILE THE TIER DECISION instead of "
    "shipping it.\n"
    "  ② MEMBERS GET RESULTS, NEVER TOOLS (A24, ACCESS-RULE.md — Cory, "
    "2026-09-02: 'Keep everything private form other owners.. trust wire'). A "
    "redesign that surfaces a commissioner instrument to members breaks a "
    "standing ruling however clean it looks.\n\n"
    "⚠️ AND HE HAS BEEN SHOWN A FIX THAT WAS NOT ONE. After the first attempt "
    "at the phone layout he replied: \"You didn't really fix the cut off "
    "margins..\" — so a capture that records a problem and leaves it has moved "
    "nothing. Measure, change, then measure again and quote both numbers.")


def _page_routes() -> list[str]:
    """Page routes the app actually registers — not route FILE names.

    ⚠️ The file stems and the URLs are different sets: `memberweek.js` serves
    `/matchup`, `/scoreboard`, `/races`. A generator that mapped stems to URLs
    would emit work for paths that do not exist.
    """
    out: set[str] = set()
    for f in list((ROOT / "src").glob("*.js")) + list((ROOT / "src" / "routes").glob("*.js")):
        for m in re.finditer(r"""(?:app|router)\.get\(\s*['"`](/[^'"`]*)['"`]""",
                             f.read_text(errors="replace")):
            out.add(m.group(1))
    return sorted(p for p in out
                  if not p.startswith("/api/") and "/api/" not in p
                  and ":" not in p and not p.endswith("-data")
                  and not p.endswith(".csv") and not p.endswith(".json"))


def _phone_checked() -> set[str]:
    """URLs some `shots-*.js` harness actually visits.

    ⚠️ READ FROM THE PATH LISTS, NOT FROM `goto(`. The harnesses call
    `goto(base + url)` with the path in a variable, so matching a literal inside
    `goto(` returns ZERO — which reads exactly like 'the harnesses visit
    nothing' and is how this probe failed the first time it ran. Rule 3e: that
    null was a bug report, and `/matchup` is the known-positive that proves the
    fix (it is visibly listed in shots-member.js).
    """
    out: set[str] = set()
    for f in (ROOT / "draft" / "tests").glob("shots-*.js"):
        src = f.read_text(errors="replace")
        #: A query string is the same page: `/watch?preview=1` covers `/watch`.
        out |= set(re.findall(r"""'(/[a-z][a-z0-9/_-]*)(?:\?[^'\s]*)?'""", src))
        #: `/` counts only as a `['slug', '/']` list entry -- a bare '/' is
        #: also what `split('/')` looks like (register 603).
        if re.search(r"""\[\s*'[\w-]+'\s*,\s*'/(?:\?[^'\s]*)?'\s*\]""", src):
            out.add("/")
    return out


#: How long the site may go unreviewed. Two weeks is short enough that a page
#: cannot rot through a whole season and long enough that it is not a standing
#: opus charge.
DESIGN_REVIEW_DAYS = 14


def _last_design_review() -> dt.date | None:
    """Most recent dated design review on disk, from the filename."""
    best = None
    for f in (ROOT / "draft" / "audit").glob("DESIGN-REVIEW-*.md"):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", f.name)
        if not m:
            continue
        try:
            d = dt.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        best = d if best is None or d > best else best
    return best


#: Cory's own priorities, in his words. `/` because it is the first thing he
#: sees; the money pages because of *"needs to be very obvious to everyone that
#: all money was paid out to right people"*; the rest after.
_SITE_PRIORITY = ("/", "/history/money", "/bank", "/keepers", "/records",
                  "/history/records", "/owners", "/projections", "/rules")


def site_candidates(today: dt.date | None = None) -> list[dict]:
    """⛔ THE SITE STREAM WAS PRODUCING TRIAGE, NOT INTERFACE WORK.

    Its first signal was *"this route has no suite naming it"*, which generates
    a test, not a better page — and Cory's site asks were never about test
    coverage. In his words: *"improve iphone design (too much overflow
    currently)"*, *"you didn't really fix the cut off margins"*, *"make this
    site easier to use and understand"*, *"very obvious to everyone that all
    money was paid out to right people"*.

    MEASURED 2026-12-30: the capability he needs already exists and nothing
    aims it. `draft/tests/shots-*.js` boot the real app and assert **zero
    horizontal overflow and zero console errors at phone 390**, which is
    precisely his complaint — and they cover **11 of 52 page routes.** The other
    **37 have never been looked at on a phone at all**, including `/` and
    `/history/money`.
    (Wrong about `/`: the probe could not match it. Register 603.)

    So the signal is now: a page route no phone-width harness visits. Ordered by
    what he said matters, not alphabetically.
    """
    today = today or dt.date.today()
    out: list[dict] = []
    checked = _phone_checked()
    routes = _page_routes()
    never = [p for p in routes if p not in checked]
    total, covered = len(routes), len(routes) - len(never)
    rank = {p: i for i, p in enumerate(_SITE_PRIORITY)}
    never.sort(key=lambda p: (rank.get(p, 99), p))

    for path in never[:3]:
        why = ("the first page he sees" if path == "/"
               else "a money page — he asked for payouts to be obvious to "
                    "everyone" if "money" in path or path == "/bank"
               else "never looked at on a phone")
        out.append({
            "stream": "site", "task_class": "surface", "escalations": None,
            "title": f"{path} has never been checked on a phone — {why}",
            "dedupe_key": f"phone:{path}",
            #: ⚠️ `src/app.js` DOES NOT EXIST and the first version cited it.
            #: The suite's own evidence guard caught it before dispatch — a
            #: generator may only emit work it can point at, and a node sent to
            #: read a file that is not there burns its whole budget on the
            #: discovery. The entry point is dev-server.js (package.json start).
            "evidence": ["draft/tests/shots-member.js", "dev-server.js"],
            "consequence": (
                f"{path} captured at phone 390 and desktop 1440 with zero "
                "horizontal overflow and zero console errors asserted, and "
                "whatever that surfaced FIXED — or a written finding that the "
                "page cannot be seeded without the whole season fixture, which "
                "is a real answer and tells the next node not to try."),
            "writes": ["draft/tests/", "views/", "public/", "src/routes/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"{DESIGN_CHARTER}\n\n"
                f"THIS NODE: **{path} HAS NEVER BEEN LOOKED AT ON A PHONE.** Measured: the "
                "repo's screenshot harnesses assert zero horizontal overflow and "
                f"zero console errors at phone 390, and they cover {covered} of {total} page "
                f"routes. This is one of the {len(never)} they do not — and it is {why}.\n\n"
                "CORY'S ASK, IN HIS WORDS: *\"improve iphone design (too much "
                "overflow currently)\"*, then after one attempt: *\"You didn't "
                "really fix the cut off margins..\"* — he has raised this twice. "
                "He also asked that it be *\"very obvious to everyone that all "
                "money was paid out to right people\"*.\n\n"
                "⚠️ DO NOT WRITE A NEW HARNESS. `draft/tests/shots-member.js` "
                "already boots the REAL app on a temp store, seeds a mid-season "
                "Sunday through the documents the app actually reads with no "
                "module stubbed, captures phone FIRST, and asserts both "
                "properties. Copy that pattern and point it at this route. A "
                "second harness that seeds differently would disagree with the "
                "first and neither would be trustworthy.\n\n"
                "⚠️ AND LAUNCH CHROMIUM VIA `require('./rehearsal-browser')"
                ".launchChromium` — NEVER a hardcoded executablePath. "
                "`rehearsal_browser_portability.test.js` guards exactly that and "
                "will fail you.\n\n"
                "THEN FIX WHAT YOU FIND. A capture that records overflow and "
                "leaves it there has moved nothing — he has already been shown "
                "one of those. If the page renders clean at both widths, say so "
                "WITH the measured scrollWidth against clientWidth, because "
                "'looks fine' is indistinguishable from not looking.\n\n"
                "⚠️ IF THE PAGE NEEDS SEASON DATA YOU CANNOT SEED, that is a "
                "real finding — write it down so the next node does not spend "
                "its budget discovering the same wall."),
        })

    #: ── THE PERIODIC OVERHAUL, because "at all times" is a cadence ──────────
    #:
    #: Overflow and console errors are the MEASURABLE part of his charter, and
    #: they are not the charter. Nothing in this repo measures whether the site
    #: is fun, clean, or too busy — those need a look, by something capable of
    #: judging a page, and they decay silently as pages accrete. So a whole-site
    #: design review fires on a cadence when none has happened recently.
    #:
    #: ⚠️ PRICED AT THE TOP OF THE LADDER ON PURPOSE. "Is this page too busy"
    #: cannot be answered by a cheap model, and a cheap model asked it will say
    #: yes and add a card. This is the one site node that gets a dear slot.
    last = _last_design_review()
    age = (today - last).days if last else 999
    if age >= DESIGN_REVIEW_DAYS:
        out.append({
            "stream": "site", "task_class": "study",
            "escalations": None,
            "title": (f"Whole-site design review — none in {age}d"
                      if last else "Whole-site design review — never done"),
            "dedupe_key": f"design-review:{today.isoformat()[:7]}",
            "evidence": ["draft/tests/shots-member.js", "ACCESS-RULE.md",
                         "LEARNING-CONSTITUTION.md"],
            "consequence": (
                "A dated verdict in draft/audit/DESIGN-REVIEW-<date>.md against "
                "each of his five words, naming what you CHANGED and what you "
                "REMOVED — plus any Tier decision filed rather than shipped. A "
                "review that changes nothing is a review that found the site "
                "perfect, and it has to say so in those words."),
            "writes": ["draft/audit/", "views/", "public/", "src/routes/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"{DESIGN_CHARTER}\n\n"
                "THIS NODE IS THE PERIODIC REVIEW, not a bug fix. "
                + (f"The last one was {age} days ago."
                   if last else "There has never been one.")
                + " Pages accrete; nothing in this repo measures whether the "
                "site is fun, clean or too busy, so it decays silently.\n\n"
                "DO THIS:\n"
                "1. CAPTURE the member site as a member sees it — phone 390 "
                "FIRST, then desktop 1440 — using the existing harness pattern "
                "in draft/tests/shots-member.js. Do not write a new harness and "
                "do not stub a module: what renders must be what production "
                "renders.\n"
                "2. LOOK AT THE SCREENSHOTS. Grade each page against his five "
                "words, one line each, and name the single worst offender.\n"
                "3. FIX THE WORST ONE PROPERLY. He gave you authority over the "
                "theme and over overhauls — use it where the page needs it, and "
                "if your change adds elements, say what you removed.\n"
                "4. RE-CAPTURE and put the before and after side by side.\n\n"
                "⚠️ A REVIEW THAT CHANGES NOTHING IS A REVIEW THAT FOUND THE "
                "SITE PERFECT. If that is your finding, write it in those words "
                "and it is a real answer. What is not an answer is a list of "
                "observations with nothing done — he has had those."),
        })

    #: the Cory-asks triage stays: it is cheap and it clears his queue
    waiting = _asks_waiting_on_cory()
    if waiting:
        n = len(waiting)
        if True:
            out.append({
                "stream": "site", "task_class": "triage", "escalations": None,
                "title": f"{n} ask(s) wait on Cory — find the ones that only "
                         "need a measurement",
                "dedupe_key": "cory-asks-triage",
                "evidence": ["CORY-ASKS.md"],
                "consequence": (
                    "For each ask whose answer depends on a number nobody has "
                    "measured, emit the measurement as its own node and say so "
                    "in the row. An ask waiting on Cory for a fact is not "
                    "waiting on Cory."),
                "writes": ["CORY-ASKS.md"],
                "prompt": (
                    f"{PREAMBLE}\n"
                    f"{n} row(s) in CORY-ASKS.md's WAITING ON CORY section "
                    f"carry no terminal marker — {', '.join(waiting)}. Nobody "
                    "but Cory can move them. That is correct for a preference "
                    "and WRONG for a fact.\n\n"
                    "⚠️ CHECK EACH ROW IS GENUINELY OPEN BEFORE YOU WRITE "
                    "ANYTHING. The last node to do this job asked Cory to "
                    "create an API key for a service he had CLOSED four months "
                    "earlier with \"Fantasy nerds cost money\" — it read a "
                    "closed row as open and nearly re-opened a purchase "
                    "decision against a standing ruling (register 580). If a "
                    "row is already ruled, say so and mark it; that is a real "
                    "answer.\n\nFOR EACH ONE, decide which it is: "
                    "does answering require a RULING (his taste, his money, his "
                    "risk) or a MEASUREMENT (a number nobody has taken)? Say "
                    "which, per row, with the sentence from the row that decides "
                    "it.\n\nWhere it is a measurement, write the measurement "
                    "down as a task someone could run tomorrow — the evidence it "
                    "needs and the bar that would settle it — and note it in the "
                    "row. Do NOT answer the ruling ones; do not guess his "
                    "preference.\n\nThis is a triage node. Read, classify, "
                    "write the rows. Do not start any of the measurements."),
            })
    return out

def data_candidates() -> list[dict]:
    """⚠️ THE FIRST VERSION OF THIS RETURNED ZERO, AND THE ZERO WAS HONEST —
    WHICH MADE IT USELESS. It looked for a class with no `control` or no
    `fallback`, and all 14 classes carry both; the registry is well kept on
    exactly those two fields, so the generator would have emitted nothing
    forever while real gaps sat in the file. A signal that is already satisfied
    is not a safe signal, it is a silent stream (Rule 3e: a null is a bug report
    until the probe has returned a positive — this one could not).

    The two signals below both FIRE on today's registry:

      NO SOURCE AT ALL   `primary.source` reads 'none — unwired', 'manual', or
                         is blank. `weather` is the live example.
      A DEAD FALLBACK    `fallback.status` says RED, dead, or 0 rows. The
                         registry records these honestly and nothing reads
                         them: season_projections' fallback is "RED upstream —
                         CBS/ESPN 0 rows (register 442)". A fallback that does
                         not work is not a fallback, and the class is
                         single-sourced without saying so.

    ⚠️ AND ONE SIGNAL WAS DROPPED FOR BEING A FALSE POSITIVE. 'the workflow file
    does not exist' fires on six classes, every one of which records TWO
    workflows in one string ("week-brief.yml · draft-data.yml") that no single
    path lookup resolves. Emitting those as missing would have been six
    confident wrong nodes on the first run — Rule 3f, caught by printing the
    table before trusting it.
    """
    out: list[dict] = []
    reg = ROOT / "draft" / "data" / "source_registry.json"
    if not reg.exists():
        return out
    classes = json.loads(reg.read_text()).get("classes") or []

    DEAD = re.compile(r"\bRED\b|\bdead\b|\bunwired\b|0 rows|not wired|none",
                      re.I)
    NO_SOURCE = re.compile(r"^\s*$|none|unwired|manual", re.I)

    for c in classes:
        name = c.get("class") or "?"
        primary = c.get("primary") or {}
        src = str(primary.get("source") or "")
        fb = c.get("fallback") or {}
        fb_status = str(fb.get("status") or "")

        wf = str(primary.get("workflow") or "")
        if NO_SOURCE.match(src.strip()):
            gap, kind = (f"no automated source at all (registry says "
                         f"{src.strip()!r})"), "nosource"
        elif src.strip() and NO_SOURCE.match(wf.strip()):
            #: ⚠️ THE SHARPEST OF THE THREE, AND IT WAS NEARLY MISSED. `weather`
            #: has a real source (open-meteo) and working code
            #: (draft/backtest/game_weather.py) and `workflow: "none — unwired"`.
            #: The data is fetchable today and nothing fetches it. That is this
            #: repo's single most-repeated pattern, in CLAUDE.md's own words
            #: about register 60: "built and all disconnected". I only found it
            #: because the no-source signal did NOT fire on weather and I
            #: checked why instead of accepting the miss.
            gap, kind = (f"the source works and NOTHING RUNS IT — source is "
                         f"{src.strip()!r} but workflow is {wf.strip()!r}"), "unwired"
        elif fb_status and DEAD.search(fb_status):
            gap, kind = (f"its fallback is recorded DEAD — {fb_status.strip()} "
                         f"— so the class is single-sourced without saying so"), "deadfb"
        else:
            continue

        out.append({
            "stream": "data", "task_class": "probe",
            "escalations": (["unbackfillable"]
                            if re.search(r"weekly|props|realized", name) else None),
            "title": f"{name}: {gap[:62]}",
            "dedupe_key": f"source:{name}:{kind}",
            "evidence": ["draft/data/source_registry.json", "DATA-LIFECYCLE.md",
                         "draft/tools/weekly_capture_audit.py"],
            "consequence": (
                "A named FREE second source with its overlap against the "
                "primary MEASURED, or a written decision in "
                "source_registry.json saying why none is worth it. Either is an "
                "answer; leaving the field reading 'RED' or 'unwired' is not."),
            "writes": ["draft/data/source_registry.json", "draft/tools/",
                       "draft/tests/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"DATA CLASS '{name}' HAS A GAP: {gap}.\n"
                f"It feeds: {c.get('feeds') or 'unrecorded'}\n"
                f"Primary: {src or '(blank)'} (workflow "
                f"{primary.get('workflow') or '—'}, cadence "
                f"{primary.get('cadence') or '—'})\n"
                f"Fallback: {fb.get('source') or '(none)'} — status "
                f"{fb_status or '(none recorded)'}\n\n"
                "The registry RECORDS this honestly and nothing acts on it. "
                "That is the defect: a dead fallback is indistinguishable from "
                "a live one to every consumer of this class.\n\n"
                "DATA-LIFECYCLE.md asks eight questions of every data gap. "
                "Answer each in one line for this class: why not · can we get "
                "it · should we capture it consistently · does it predict · "
                "should it · is it graded · should it be · does the grade move "
                "the weights.\n\n"
                "⛔ STANDING RULING, DO NOT RE-ASK: no paid props, no odds API, "
                "ever (Cory 2026-09-01). If 'can we get it' resolves to a "
                "purchase, the answer is no — find a free source instead. His "
                "words: 'we will find more sources'.\n\n"
                "SHIP ONE OF THREE, not a report:\n"
                "  (a) a FREE second source, with the overlap against the "
                "primary MEASURED on real rows — not assumed, and not a "
                "coverage count that hides a scale difference;\n"
                "  (b) a control that FAILS when this class goes wrong, with a "
                "known-positive proving it can fail;\n"
                "  (c) a written decision in source_registry.json saying why "
                "neither is worth it — a real answer, and the one this repo "
                "keeps not writing down.\n\n"
                "Rule 3e applies to whatever you build: a probe that has never "
                "returned a positive has not been tested, only run."),
        })
    #: cheapest first and only a few — 14 classes emitting at once is the bill.
    return out[:3]


# ── FIX: the register — the repo's own list of what is broken ────────────────

#: A row whose body names one of these can change a value Cory drafts, starts
#: or is paid on, so it is priced as a `fix` and carries the escalation. Narrow
#: on purpose: everything else is a `probe`, which is cheaper and is what most
#: register rows actually need.
_NUMBER_WORDS = re.compile(
    r"\bboard\b|\bweight\b|\bprojection\b|\bVORP\b|\bADP\b|\bpayout\b|"
    r"\bledger\b|\bodds\b|\bkeeper\b|proj_|MEASURED_WEIGHTS", re.I)


def _row_is_closed(status: str, voc: dict) -> bool:
    """True when the FIRST vocabulary word in a row's STATUS CELL is terminal.

    First, not any: `OPEN — the PROSE half is closed` is open, and `RESOLVED —
    ...; runner-up statistic open` is closed. No vocabulary word at all (`FIXED`,
    `BUILT`) is open, the same as register_recheck_check.js.
    """
    m = re.search(r"\b(" + "|".join(voc["live"] + voc["terminal"]) + r")\b",
                  status, re.I)
    return bool(m) and m.group(1).upper() in voc["terminal"]


def fix_candidates(today: dt.date | None = None) -> list[dict]:
    """Cory, 2026-12-30: *"We need agents that are going to fix these things
    constantly."*

    ⛔ AND NOTHING IN THE LOOP WAS READING THE LIST. `DEFECT-REGISTER.md` IS the
    list of what is broken — CLAUDE.md calls the GO sweep's red list "the
    agenda" — and the first four streams all read somewhere else.

    ⛔ A ROW IS OPEN OR CLOSED BY ITS STATUS CELL ONLY. This searched the whole
    row for "open" until 2026-12-31, so 50 of the 171 rows it could pick were
    already closed, and they sorted first: F12 was dispatched on a row closed
    four months earlier because its prose ended "not in an open defect row".

    The same discipline as the study stream: a row is only emitted if the file
    it names is actually there. `register_recheck_check.js` already fails the
    build on an overdue row; what it cannot do is the work.
    """
    out: list[dict] = []
    reg = ROOT / "DEFECT-REGISTER.md"
    if not reg.exists():
        return out
    today = today or dt.date.today()

    #: the one shared word list (register 313). Missing file = a loud crash, not
    #: a private fallback list that drifts.
    voc = json.loads((ROOT / "draft" / "config" /
                      "register_status_vocabulary.json").read_text())
    cands = []
    for line in reg.read_text().split("\n"):
        s = line.strip()
        if not re.match(r"^\| \d+ \|", s):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))]
        if len(cells) < 5:
            continue
        rid, body, owner, action = cells[0], cells[1], cells[2], cells[4]
        if _row_is_closed(cells[3], voc):
            continue
        #: the recheck date, parsed the way the guard itself parses it
        m = re.search(r"recheck\b[\s:]*[*_~`]*\s*(?:[a-z]+-)?(?:(\d{4})-)?"
                      r"(\d{2})-(\d{2})", action, re.I)
        if not m:
            continue
        year = int(m.group(1)) if m.group(1) else 2026
        try:
            due = dt.date(year, int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        if due >= today:
            continue
        #: only rows whose evidence EXISTS — same bar as every other stream
        paths = re.findall(r"`([A-Za-z0-9_./-]+\.(?:py|js|json|jsonl|yml|md))`", body)
        found = [q for q in paths if (ROOT / q).exists()]
        if not found:
            continue
        cands.append((rid, body, re.sub(r"[*_`]", "", owner), action,
                      (today - due).days, found))

    #: OLDEST FIRST. A row overdue by 92 days has outlasted every mechanism
    #: built to chase it, which is the strongest evidence it needs a person —
    #: or in this case an agent — rather than another reminder.
    cands.sort(key=lambda c: -c[4])

    for rid, body, owner, action, days, found in cands[:2]:
        touches = bool(_NUMBER_WORDS.search(body))
        out.append({
            "stream": "fix",
            "task_class": "fix" if touches else "probe",
            "escalations": ["touches_a_number"] if touches else None,
            "title": f"Register {rid} — {days}d past its recheck, evidence on disk",
            "dedupe_key": f"register:{rid}",
            "evidence": found + ["DEFECT-REGISTER.md"],
            "consequence": (
                f"Row {rid} closes with a terminal word (CLOSED / RESOLVED / "
                "RULED / WITHDRAWN / SUPERSEDED / RETRACTED) and the sha, or it "
                "gets a NEW recheck date WITH A REASON. ⚠️ `FIXED`, `BUILT`, "
                "`GRADED` and `MEASURED` are deliberately NOT terminal — they "
                "claim the work is done without closing the row, and a fixed "
                "defect can still owe a test or a follow-up."),
            "writes": ["DEFECT-REGISTER.md", "draft/", "src/", "views/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"DEFECT-REGISTER ROW {rid} IS {days} DAYS PAST ITS OWN RECHECK "
                "DATE and every artifact it names is on disk, so the evidence "
                "is not what is stopping it.\n\n"
                f"OWNER AS RECORDED: {owner or '(none)'}\n"
                f"NEXT ACTION AS RECORDED: {action[:400]}\n\n"
                "THE ROW ITSELF:\n"
                f"{body[:1400]}\n\n"
                "⚠️ VERIFY THE ROW'S PREMISE BEFORE WORKING IT. This is the "
                "repo's most expensive repeated mistake: five of six premises "
                "handed to one lane on 08-17 were wrong, and not one was a "
                "measurement error — they were sentences nobody had checked "
                "against the code or the filesystem. A single false claim "
                "appeared in three files and cost a graded fold. **If the "
                "premise is false, that IS the finding**: say so, correct the "
                "row, and stop. Do not build the fix for a defect that is not "
                "there.\n\n"
                "IF THE PREMISE HOLDS: fix it, prove the fix with a "
                "known-positive (revert your change and watch the guard fail), "
                "and close the row with a terminal word and the sha.\n\n"
                "IF IT CANNOT BE CLOSED TODAY: give it a NEW recheck date with "
                "the reason, and say what would unblock it. A 'no' is only "
                "finished with a measurement, an unblock condition, an owner "
                "and a date.\n\n"
                "⛔ NO ROUTING. Cory, 2026-10-07: 'Don't route from here on out. "
                "Fix yourselves.' 'Routed to D' is not an outcome, it is a "
                "deferral, and register 504 measured what deferral costs — "
                "twenty-two days waiting on a human who never came, with the "
                "answer in the CI log the whole time."),
        })
    return out


# ── FOOTBALL: the substance — teams, coaches, usage, schedule ────────────────

#: Subjects this repo has ALREADY TESTED AND LOST. A football generator that
#: does not read this list will re-buy a measured negative, which is the most
#: expensive thing it can do: it costs the budget AND it looks like progress.
#: Sourced from WHAT-STUCK.md's "DID NOT STICK" section, which is the record.
_PROE_DEAD = ("WHAT-STUCK #16 — a team's pass rate over expectation, on top of the "
              "player lines at WR and TE, was worth +0.0002 start/sit accuracy "
              "with a CI spanning zero (P384). P380's usage-share forecast is a "
              "different question and stays open.")
MEASURED_DEAD = {
    "pace": "WHAT-STUCK #8 — pace of play was tested as a draft signal AND as a "
            "weekly tilt, and lost both times.",
    "vegas tilt": "WHAT-STUCK #6 — the Vegas game-total tilt adds almost nothing "
                  "on top of the prior.",
    "ceiling on everyone": "WHAT-STUCK #7, and Cory ruled the weight to 0.0 on "
                           "2026-08-20: 'switch it off, its so arbitrary.'",
    "weather on top of player lines": "WHAT-STUCK #9 — weather and the game total "
                                      "on top of the player lines was Cory's own "
                                      "question and it lost.",
    "reweight": "CLOSED by register 317 — six weight configurations were "
                "measured across 30 seat-years (shipped 7.80, need1 7.13, "
                "slot_s1 7.00, auto 7.73, bye1 and slot_s0 inert) and EVERY "
                "paired CI spans zero. CLAUDE.md's own conclusion: top-3 has to "
                "come from better projections or a different selection rule, "
                "not from reweighting the same score.",
    "weight arm": "CLOSED by register 317 — see 'reweight'.",
    "one-knob season ceiling": "WHAT-STUCK #10 — turning weekly swings into a "
                               "season ceiling with one knob.",
    "pass rate over expect": _PROE_DEAD,
    "proe": _PROE_DEAD,
}


def measured_dead(claim: str) -> str | None:
    """The citation that already killed this claim, or None. Hyphens and case are
    ignored on both sides, so `Pass-rate-over-expected` meets `pass rate over
    expect`. It matches NAMES: a paraphrase that uses none of them gets through,
    and the prompt's did-not-stick list is what is left to catch it.
    """
    def norm(s: str) -> str:
        return re.sub(r"[-\s]+", " ", s.lower())
    return next((why for k, why in MEASURED_DEAD.items()
                 if norm(k) in norm(claim)), None)


def football_candidates() -> list[dict]:
    """Cory, 2026-12-30: *"It should be looking at everything, teams, coaches,
    pace of play, plays ran, target share, bye weeks. To help me draft a winning
    team next year."*

    ⛔ IT IS ALREADY WRITTEN DOWN AND NOTHING DISPATCHES IT. `FUTURE-PROOF-2027
    .md` §2 holds TWELVE football claims — K2 is the coaching/OC change, K1 is
    pass-rate-over-expectation and team context, K12 is usage against Sleeper,
    K10 is the late-season schedule. They have sat in a markdown table with no
    mechanism behind them. This generator is the mechanism.

    ⚠️ AND IT REFUSES TWO THINGS CORY NAMED, ON HIS OWN EVIDENCE. **Pace of play
    is measured dead here** — WHAT-STUCK #8, tested as a draft signal and as a
    weekly tilt. So is the Vegas game-total tilt. A node for either would spend
    opus re-buying a negative this repo already paid for. K1 was
    let through once for its other half, pass rate over expectation; that half
    was graded FALSE on 2026-12-30 (P384, WHAT-STUCK #16), so the exception that
    carried it is gone and both halves are refused.

    ⚠️ AND IT SKIPS WHAT IS ALREADY GRADED. K4 and K9 were graded on 2026-12-24
    (P371 TRUE, P372 FALSE) and the queue did not know until today. A generator
    that cannot see a grade re-runs finished science.
    """
    out: list[dict] = []
    src = ROOT / "FUTURE-PROOF-2027.md"
    if not src.exists():
        return out

    for line in src.read_text().split("\n"):
        s = line.strip()
        m = re.match(r"^\|\s*(K\d+)\s*\|", s)
        if not m:
            continue
        kid = m.group(1)
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        claim, needs_data = cells[1], cells[2]
        tail = " ".join(cells[3:])

        #: already graded — the queue now carries it, so read it
        if "GRADED" in tail.upper():
            continue

        #: already measured dead — refuse, loudly, with the citation
        if measured_dead(claim):
            continue

        #: does the data it names exist? If not, the study BLOCKS on a data node
        #: and the graph's `needs` edge is what makes that real rather than a
        #: note. K2 is the live example: team_context_2026.json carries no coach
        #: or scheme field at all, so "did the OC change" cannot be asked yet.
        paths = re.findall(r"`([A-Za-z0-9_./-]+\.(?:py|js|json|jsonl))`", needs_data)
        missing = [q for q in paths if not (ROOT / q).exists()
                   and not list(ROOT.rglob(pathlib.Path(q).name))]

        out.append({
            "stream": "football", "task_class": "study",
            "escalations": ["touches_a_number"],
            "title": f"{kid}: {claim[:62]}",
            "dedupe_key": f"claim:{kid}",
            "evidence": ["FUTURE-PROOF-2027.md", "WHAT-STUCK.md",
                         "GRADING-POLICY.md", "LEARNING-COVERAGE.md"],
            "consequence": (
                f"A graded verdict on {kid} written into PREDICTION-LEDGER.md "
                f"AND back into {kid}'s row in FUTURE-PROOF-2027.md — the queue "
                "did not know K4 and K9 were graded for six days because "
                "nothing wrote back. Zero effects are KEPT as knowledge on "
                "WHAT-STUCK; a dead claim that nobody records gets re-bought."),
            "writes": ["PREDICTION-LEDGER.md", "FUTURE-PROOF-2027.md",
                       "WHAT-STUCK.md", "draft/backtest/", "draft/data/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"FOOTBALL CLAIM {kid}, from FUTURE-PROOF-2027.md §2 — the queue "
                "Cory asked for on 2026-12-30 when he said the model should be "
                "'looking at everything, teams, coaches, pace of play, plays "
                "ran, target share, bye weeks. To help me draft a winning team "
                "next year.'\n\n"
                f"THE CLAIM: {claim}\n"
                f"THE DATA IT NAMES: {needs_data}\n"
                f"PRIOR / STATUS: {tail[:300] or '(none recorded)'}\n"
                + ("\n\n⛔ THE DATA DOES NOT EXIST YET: " + ", ".join(missing) +
                 ". Do NOT fabricate a proxy and grade on it. Either build the "
                 "store FIRST with its own controls, or report that the claim is "
                 "blocked on a named store and stop — a blocked claim honestly "
                 "reported is worth more than a graded one built on a substitute."
                 if missing else "") +
                "\n\n⚠️ READ WHAT-STUCK.md's 'DID NOT STICK' SECTION BEFORE YOU "
                "DESIGN ANYTHING. Six things have been tested here and lost — "
                "pace of play (as a draft signal AND a weekly tilt), the Vegas "
                "game-total tilt, ceiling-on-everyone, weather on top of the "
                "player lines, the one-knob season ceiling, and how much more a "
                "team passes than expected (on top of the player lines at WR "
                "and TE). If your design "
                "reduces to one of those, the answer is already measured and you "
                "are about to re-buy it.\n\n"
                "GRADE IT TO GRADING-POLICY'S STANDARD: a DECISION against a "
                "CONSTRUCTED NULL, not outcome persistence. Paired on identical "
                "cells. State the CI; if it spans zero, say so in the same "
                "sentence as the point estimate. A known-positive AND a "
                "known-negative, or the null is a bug report (Rule 3e).\n\n"
                "2023 is a BLIND FOLD held by P347 — draft/data/blind_folds.json "
                "refuses it at the harness door. Do not route around that.\n\n"
                "PREREGISTER the claim in PREDICTION-LEDGER.md BEFORE you read "
                "the fold, with its LEARNING TARGET, SKILL DESIGN, CONSEQUENCE "
                f"ROUTE and the artifact it is graded from. Then write the "
                f"verdict back into {kid}'s row."),
            #: the id of the data node this blocks on is resolved by the loop,
            #: which knows what the data stream emitted this turn
            "_blocked_on_data": missing,
        })
    #: ONE a turn. These are opus studies on real football questions; twelve of
    #: them in a morning is a bill, and the queue is a year's work by design.
    return out[:1]


# ── PROMOTE: the stream that turns a TRUE finding into a shipped change ──────

def promote_candidates() -> list[dict]:
    """⛔ THE GAP THAT MAKES EVERYTHING ELSE DECORATION.

    Cory, 2026-12-30: *"So will this model get better? Look for more data? Look
    for edge? Experiment?"*

    The other three streams FIND things. Finding is not improving, and this repo
    has the number: **45 ledger rows are graded TRUE and only 11 record a
    consequence actually executed.** Thirty-four true findings changed nothing.
    CLAUDE.md says the same thing about an earlier snapshot in its own words —
    *"12 graded, 11 of them FALSE — and nothing shipped from any of them, which
    is the point."*

    A loop that generates studies faster, into that, just grows the pile. So
    this stream reads the pile: a row GRADED TRUE whose consequence route names
    a change, with nothing recorded as executed. It is the only stream whose
    output is a CHANGE rather than a finding.

    ⚠️ IT DOES NOT SHIP A NUMBER BY ITSELF, AND MUST NOT. `LEARNING-CONSTITUTION
    .md` is ratified: any change that alters a number, or the ordering,
    defaults or salience of a decision surface, carries a Tier. So a promote
    node BUILDS the change, states its Tier, proves it on the same evidence that
    graded the row TRUE, and routes the Tier-0/1 decision to Cory instead of
    taking it. Shipping without that is not improvement, it is an unreviewed
    edit to the thing he drafts on.
    """
    out: list[dict] = []
    led = ROOT / "PREDICTION-LEDGER.md"
    if not led.exists():
        return out

    for line in led.read_text().split("\n"):
        s = line.strip()
        if not s.startswith("| P"):
            continue
        if not re.search(r"\*\*TRUE", s):
            continue
        #: already acted on — the phrase this repo uses when it ships from a grade
        if re.search(r"CONSEQUENCE EXECUTED", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2:
            continue
        pid = cells[0]
        #: ⛔ THE ROUTE VERB WAS A HARD FILTER AND IT DROPPED THE ENTIRE BACKLOG
        #: (register 627). It required `TRUE → (ship|file|enter|the arm|promote|
        #: re-base|becomes)` in the BODY cell, and measured against the real
        #: ledger that matched **0 of 65** rows graded TRUE with no consequence
        #: recorded. P317 -- the only promote node this stream has ever produced
        #: -- matched because its row happens to read "TRUE → ship call to A",
        #: and once it was executed the stream went silent with 65 rows waiting.
        #:
        #: ⚠️ AND WIDENING THE VERB LIST WOULD NOT HAVE FIXED IT. Of those 65,
        #: **55 carry no `TRUE →` arrow in the body cell at all** and the other 10
        #: use ten different words (register, this, ADP, proposed, confirm, ...).
        #: The premise -- that a promotable row announces itself in one phrase --
        #: is false for 85% of the population, so no pattern recovers them.
        #:
        #: A TRUE row with nothing recorded as executed IS the signal. Whether its
        #: route is still worth running is a judgement the NODE makes: step 5 of
        #: the prompt already says to write "no longer worth executing" into the
        #: row, with the measurement, and calls that a real answer. Deciding it
        #: here, with a regex, is how 65 findings became invisible.
        named_route = bool(re.search(
            r"(→|->|=>)\s*(ship|file|enter|the arm|promote|re-?base|becomes)",
            cells[1], re.I))
        out.append({
            "_named_route": named_route,
            "stream": "promote", "task_class": "fix",
            "escalations": ["touches_a_number"],
            "title": f"{pid} graded TRUE and nothing shipped — build the change it names",
            "dedupe_key": f"promote:{pid}",
            "evidence": ["PREDICTION-LEDGER.md", "LEARNING-CONSTITUTION.md",
                         "GRADING-POLICY.md", "WHAT-STUCK.md"],
            "consequence": (
                f"Either the change {pid}'s route names, SHIPPED with its Tier "
                "stated and its proof on the same evidence that graded the row "
                "TRUE — or a written finding that the route is no longer worth "
                "executing, in the row itself. Both are answers. Leaving a TRUE "
                "row with no executed consequence is the one thing that is not."),
            "writes": ["PREDICTION-LEDGER.md", "DEFECT-REGISTER.md",
                       "CORY-ASKS.md", "WHAT-STUCK.md"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"PREDICTION {pid} IS GRADED **TRUE** AND NOTHING SHIPPED FROM "
                "IT. Its own row names a consequence route and no part of this "
                "repo records that route being executed.\n\n"
                "THIS IS THE PROJECT'S LARGEST MEASURED FAILURE AND YOU ARE "
                "FIXING ONE INSTANCE OF IT: 45 ledger rows are graded TRUE and "
                "only 11 record a consequence executed. Finding is not "
                "improving.\n\n"
                f"1. READ {pid}'s row in full, and WHAT-STUCK.md. Say exactly "
                "what its route promised, in one sentence.\n"
                "2. CHECK WHETHER IT ALREADY SHIPPED UNDER ANOTHER NAME before "
                "building anything. This repo has retracted 'never been graded' "
                "and 'does not exist' claims five times for want of a grep "
                "(Rule 3i). If it shipped, the defect is the ROW, not the code: "
                "fix the row, cite the commit, and stop.\n"
                "3. IF IT GENUINELY DID NOT SHIP: build the change, and prove "
                "it on THE SAME EVIDENCE THAT GRADED THE ROW TRUE — not a new "
                "test that happens to agree.\n"
                "4. STATE ITS TIER from LEARNING-CONSTITUTION.md. ⛔ If the "
                "change alters a number, or the ordering, defaults or salience "
                "of a decision surface, it is Tier 0 or 1 and **IT IS NOT YOURS "
                "TO SHIP**. Build it, prove it, and file the decision in "
                "CORY-ASKS.md with an ASK, the EVIDENCE, a RECOMMENDATION and a "
                "DEFAULT, so silence is consent and nobody idles. An unreviewed "
                "edit to the board Cory drafts on is not improvement.\n"
                "5. IF THE ROUTE IS NO LONGER WORTH EXECUTING, say so IN THE "
                "ROW with the measurement that makes it not worth it. That is a "
                "real answer and this repo keeps failing to write it down.\n\n"
                "⚠️ READ `WHAT-STUCK.md`'s 'DID NOT STICK' SECTION FIRST. Six "
                "things have been tested and lost — ceiling-on-everyone, pace, "
                "weather on top of player lines, the one-knob season ceiling. "
                "If this route points at one of those, the answer is already "
                "measured and you are about to re-buy it."),
        })
    #: RANKED, THEN HARD-CAPPED AT ONE (register 627). These are opus/xhigh and
    #: they ship code Cory drafts on, so the backlog drains one a day with a human
    #: reading each, not four in a morning. The cap is unchanged; what changed is
    #: that there is now a queue BEHIND it instead of a regex that emptied it.
    #:
    #: Rows that NAME their route go first -- they are the cheapest to act on,
    #: because the row already says what was promised -- and within each group the
    #: OLDEST debt goes first, since a finding that has sat longest is the one the
    #: loop has most clearly failed to close.
    def _pnum(c):
        m = re.search(r"\d+", c.get("title", "") or "")
        return int(m.group()) if m else 10 ** 9
    out.sort(key=lambda c: (not c.get("_named_route"), _pnum(c)))
    for c in out:
        c.pop("_named_route", None)
    return out[:1]


# ── REVIEW: nothing was checking the agents' work ────────────────────────────

def review_candidates(graph_doc: dict) -> list[dict]:
    """⛔ THE LARGEST OPEN RISK IN THE WHOLE SYSTEM, and it is not a bug.

    On the first dispatch (2026-12-30) four agents produced four findings —
    registers 573, 574, 575, 576 — self-reported them, and self-closed their own
    nodes. **Nothing verified a single claim.** That is fine at four nodes a day
    with somebody reading; it is not fine as a standing loop, because this
    repo's own record is nine confident wrong probes in ONE evening, not one of
    which crashed and every one of which printed clean plausible output headed
    for a register row.

    An unverified loop that scales manufactures plausible findings faster than
    anyone can disbelieve them. So one closed node per turn gets its central
    number re-checked by a DIFFERENT agent that was not told the answer is
    probably right.

    ── WHAT MAKES THIS REVIEW AND NOT APPLAUSE ─────────────────────────────

    · it is adversarial by instruction — the reviewer's job is to try to break
      the claim, and "I agree" is only an answer once it has said what WOULD
      have changed its mind;
    · it can OVERTURN the record: `graph.correct` rewrites the node's outcome
      to `wasted`, which flows into `yield_report` and penalises the generator
      that emitted it. Without that, review is commentary and the loop keeps
      buying from a signal that is wrong;
    · and Rule 3f applies to the reviewer too — a review that found nothing has
      to say what it checked, or it is indistinguishable from one that did not
      look.

    ⚠️ PRICED OFF THE ORIGINAL, NOT FLAT. Re-checking a triage node's count is a
    `probe`; re-checking an opus study's design is a `study`, because a reviewer
    too cheap to understand the design will agree with it. A review cheaper than
    the work it reviews is a rubber stamp with a budget line.
    """
    out: list[dict] = []
    for n in graph.unreviewed(graph_doc)[:1]:
        heavy = n.get("policy", {}).get("tier", 0) >= 4
        out.append({
            "stream": "review", "task_class": "study" if heavy else "probe",
            "escalations": ["touches_a_number"] if heavy else None,
            "title": f"Re-check {n['id']}'s central claim — nobody has",
            "dedupe_key": f"review:{n['id']}",
            "evidence": [p for p in n.get("evidence", [])
                         if (ROOT / p).exists()] or ["DEFECT-REGISTER.md"],
            "consequence": (
                f"Either {n['id']}'s claim CONFIRMED with the independent "
                "number you got, or OVERTURNED — in which case run "
                "`graph.correct` to set its outcome to `wasted` with your "
                "reason, which is what penalises the generator that emitted it. "
                "A review that cannot change the record is commentary."),
            "writes": ["DEFECT-REGISTER.md", "draft/data/agent_graph.json"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"RE-CHECK WORK NODE {n['id']}. ANOTHER AGENT DID THIS WORK, "
                "REPORTED IT, AND CLOSED ITS OWN NODE. Nobody has verified it.\n\n"
                f"WHAT IT CLAIMED: {n['title']}\n"
                f"WHAT IT SAYS IT PRODUCED: {n.get('produced', '(unrecorded)')}\n"
                f"ITS OWN NOTE: "
                + " ".join(h.get("note", "") for h in (n.get("history") or []))[:400]
                + "\n\n"
                "⚠️ YOU ARE NOT HERE TO AGREE. This repo has NINE confident wrong "
                "probes from a single evening on record — not one crashed, every "
                "one printed clean plausible output, and every one was headed "
                "for a register row. A missing `year` argument that exempted "
                "every row and printed OK. A name collision that reported a "
                "known defect absent. `ctx.starters` where the code reads "
                "`ctx.league.starters`. Three were caught only by running the "
                "probe against a case whose answer was already known, and ONE "
                "was caught by luck.\n\n"
                "DO THIS:\n"
                "1. Find the ONE number or claim the finding rests on. If you "
                "cannot name it in a sentence, that is the finding: a report "
                "with no central claim cannot be right or wrong.\n"
                "2. Re-derive it YOURSELF, by a different route if one exists. "
                "Do not re-run their script and report that it agrees with "
                "itself.\n"
                "3. Check the PREMISE, not just the arithmetic. Five of six "
                "premises handed to one lane were wrong and not one was a "
                "measurement error — they were sentences nobody had checked "
                "against the code or the filesystem.\n"
                "4. Look at the DISTRIBUTION behind any single value (Rule 3i). "
                "An extreme, a count or an absence quoted without its "
                "population is the most common wrong finding here.\n\n"
                "THEN, ONE OF TWO THINGS:\n"
                "  · CONFIRMED — say what you independently got, AND what would "
                "have changed your mind. 'I agree' without that is applause.\n"
                "  · OVERTURNED — say what is wrong, then run:\n"
                "      python3 -c \"import sys;sys.path.insert(0,'draft');"
                "from agents import graph;d=graph.load();"
                f"graph.correct(d,'{n['id']}','wasted','review',"
                "'<why>',today='<YYYY-MM-DD>');graph.save(d)\"\n"
                "    and commit the graph. THAT is what penalises the generator "
                "that produced it; a review that cannot change the record "
                "changes nothing.\n\n"
                "⚠️ AND IF YOU FIND NOTHING, SAY WHAT YOU CHECKED. A review that "
                "reports 'looks fine' is indistinguishable from one that did not "
                "look, which is Rule 3e pointed at you.\n\n"
                "EITHER WAY, MARK THE ORIGINAL AS REVIEWED so the next turn "
                "moves down the queue instead of re-checking this one:\n"
                "      python3 -c \"import sys;sys.path.insert(0,'draft');"
                "from agents import graph;d=graph.load();"
                f"[n.__setitem__('reviewed',True) for n in d['nodes'] "
                f"if n['id']=='{n['id']}'];graph.save(d)\""),
        })
    return out


# ── META: the generator that writes generators ───────────────────────────────

def meta_candidates(graph_doc: dict, today: dt.date, quiet_days: int = 14) -> list[dict]:
    """A stream that has stopped producing gets a node whose job is to write it
    a NEW generator.

    ⚠️ THIS IS THE RAREST NODE ON PURPOSE. 'Agents that build agents' is the
    part of this that is genuinely useful and also the part that runs away: a
    system that spends its budget building tools to build tools has stopped
    improving and started nesting. A meta node fires only when a stream has
    emitted NOTHING for `quiet_days`, and only one per stream at a time.
    """
    out = []

    #: ── AGENTS THAT CREATE AGENTS WHEN A PROBLEM NEEDS ONE ──────────────────
    #: Cory, 2026-12-30: *"agents that create other agents when needed to solve
    #: problems"*. A node that stopped because the CAPABILITY did not exist —
    #: no store, no harness, no fetcher — is the only honest trigger for
    #: building a new one. The node says so itself when it closes `refused` with
    #: a note naming what was missing; nothing here guesses.
    #:
    #: ⚠️ THIS IS NOT "SPAWN A TOOL-BUILDER WHENEVER SOMETHING IS HARD." That is
    #: how a football project becomes a framework project. The gate is a node
    #: that ALREADY RAN, already spent its budget, and reported the specific
    #: thing it needed.
    for n in graph_doc.get("nodes", []):
        if n.get("outcome") != "refused":
            continue
        note = " ".join(h.get("note", "") for h in (n.get("history") or []))
        m = re.search(r"needs?(?: a)? (?:new )?(?:capability|tool|store|harness|"
                      r"fetcher|instrument)[:\s]+([^.;\n]{6,90})", note, re.I)
        if not m:
            continue
        want = m.group(1).strip()
        out.append({
            "stream": "meta", "task_class": "probe",
            "escalations": None,
            "title": f"{n['id']} stopped for want of: {want[:52]}",
            "dedupe_key": f"capability:{n['id']}",
            "evidence": ["draft/agents/generators.py", "AGENT-LOOP.md",
                         "DEFECT-REGISTER.md"],
            "consequence": (
                f"Either the instrument {n['id']} needed, with a known-positive "
                "proving it works, after which that node is re-opened — or a "
                "written finding that it is not worth building, which unblocks "
                "nothing but stops the node being re-attempted forever."),
            "writes": ["draft/tools/", "draft/backtest/", "draft/tests/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"WORK NODE {n['id']} RAN, SPENT ITS BUDGET, AND STOPPED because "
                f"a capability did not exist: **{want}**.\n\n"
                f"Its own note: {note[:400]}\n\n"
                "BUILD THE SMALLEST THING THAT UNBLOCKS IT. Not a framework, "
                "not a general solution — the one instrument that node needed, "
                "with a known-positive proving it can return a real answer and a "
                "known-negative proving it can say no (Rule 3e). A probe that "
                "has never returned a positive has not been tested, only run.\n\n"
                "⚠️ CHECK IT DOES NOT ALREADY EXIST UNDER ANOTHER NAME FIRST. "
                "This repo has retracted 'does not exist' five times for want of "
                "a grep, including a 13KB file somebody called missing because "
                "they ran `ls` in the wrong directory (Rule 3i). If it exists, "
                "the finding is the NODE's premise, not the gap — say so.\n\n"
                "IF IT IS NOT WORTH BUILDING, say that with the reason. An "
                "honest 'no' with a measurement is a real answer and stops the "
                "node being re-attempted forever."),
        })

    #: ⚠️ `promote` IS WATCHED TOO, AND IT WAS LEFT OUT ON THE FIRST WIRING.
    #: It is the only stream whose output is a CHANGE rather than a finding, so
    #: a promote stream that goes silent is the project's largest measured
    #: failure quietly resuming — 45 rows graded TRUE, 11 with a consequence
    #: executed. A quiet finder is a slow month; a quiet promoter is the pile.
    from . import graph as _g  # one definition, see graph.WATCHED_STREAMS
    for stream in _g.WATCHED_STREAMS:
        emitted = [n for n in graph_doc.get("nodes", [])
                   if n["stream"] == stream]
        if emitted:
            continue
        out.append({
            "stream": "meta", "task_class": "synthesis",
            "escalations": None,
            "title": f"The {stream} stream has emitted nothing — write it a new generator",
            "dedupe_key": f"meta:{stream}:{today.isoformat()[:7]}",
            "evidence": ["draft/agents/generators.py", "draft/agents/graph.py",
                         "DATA-LIFECYCLE.md"],
            "consequence": (
                f"A new `{stream}_candidates()`-shaped function in "
                "draft/agents/generators.py that emits from a signal the "
                "current one cannot see, with a test proving it emits on a "
                "fixture where the answer is known — or a written finding that "
                "the stream is genuinely done, which is also an answer."),
            "writes": ["draft/agents/generators.py", "draft/tests/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"THE '{stream}' STREAM HAS EMITTED NO WORK. Either the repo "
                "genuinely has nothing to do there, or the generator is "
                "reading the wrong signal. Both are findings; only one is a "
                "defect.\n\n"
                f"READ draft/agents/generators.py and find {stream}"
                "_candidates(). Say exactly what signal it reads and what it "
                "would take for that signal to be empty while real work "
                "exists.\n\n"
                "THEN: either write a SECOND signal into that function, with a "
                "test that proves it emits on a fixture whose answer you know "
                "and stays silent on one where there is nothing (Rule 3e, both "
                "directions) — or write down, with the measurement, that the "
                "stream is done.\n\n"
                "⚠️ DO NOT build a framework. One function, one new signal, one "
                "test. A generator that generates generators is how this stops "
                "being about football."),
        })
    return out
