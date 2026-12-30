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


# ── SITE ─────────────────────────────────────────────────────────────────────

def site_candidates() -> list[dict]:
    out: list[dict] = []
    suites = list((ROOT / "draft" / "tests").glob("*.test.js"))
    blob = "\n".join(p.read_text(errors="replace") for p in suites)

    untested = []
    for f in sorted((ROOT / "src" / "routes").glob("*.js")):
        if f"routes/{f.stem}" not in blob and f.stem not in ("index",):
            untested.append(f.stem)

    #: one node per untested route, dearest-looking first — a route nobody
    #: tests is where the memberweek win-odds defect lived for months.
    for stem in untested[:3]:
        rel = f"src/routes/{stem}.js"
        out.append({
            "stream": "site", "task_class": "surface",
            #: a route can carry a Cory-facing number, so the agent is told to
            #: escalate itself if it finds one — the node cannot know yet
            "escalations": None,
            "title": f"/{stem} has no suite naming it — characterise it, then guard it",
            "dedupe_key": f"route:{stem}",
            "evidence": [rel, "draft/tests"],
            "consequence": (
                f"A committed suite that names {rel} and fails if the page "
                "stops rendering or a number it shows changes silently. If the "
                "route is dead, DELETE it and say so — an untested route that "
                "nothing reaches is not a gap, it is litter."),
            "writes": [f"draft/tests/", rel, "views/"],
            "prompt": (
                f"{PREAMBLE}\n"
                f"THE ROUTE `{rel}` HAS NO TEST SUITE NAMING IT. Measured by "
                "scanning all 496 suites in draft/tests for the string "
                f"'routes/{stem}'.\n\n"
                "WHY THIS MATTERS HERE SPECIFICALLY: on 2026-12-24 the member "
                "win-odds line in src/routes/memberweek.js was found to be "
                "computing odds from a FABRICATED projection column for 519 "
                "players, and it had been for months. A route with no suite is "
                "where that kind of thing lives.\n\n"
                "DO, in this order:\n"
                "1. READ the route and list every NUMBER it puts on screen and "
                "where each comes from. A number whose source you cannot name "
                "is the finding.\n"
                "2. RENDER it — boot the app and hit the page. Check it at "
                "390px and 320px wide; this repo has an iPhone-overflow "
                "standard (0 pages overflow at 320px) and a 11px minimum text "
                "size. Launch chromium through "
                "`require('./rehearsal-browser').launchChromium` — NEVER a "
                "hardcoded executablePath; rehearsal_browser_portability.test.js "
                "exists to catch that and caught me doing it.\n"
                "3. WRITE a suite that fails if the page stops rendering, and "
                "ASSERT each on-screen number against its source.\n\n"
                "⚠️ ESCALATE YOURSELF IF YOU FIND A NUMBER: if this route puts "
                "a value from the board, the weekly projection or the money "
                "ledger on screen, it is no longer a `surface` task — stop, "
                "file a DEFECT-REGISTER row naming what you found, and say in "
                "your report that it needs a `fix`-class node. Do not fix a "
                "Cory-facing number at this model tier."),
        })

    #: CORY-ASKS rows still sitting on him. An agent cannot answer these — but
    #: it CAN find the ones where the only thing missing is a measurement.
    asks = (ROOT / "CORY-ASKS.md")
    if asks.exists():
        pending = re.findall(r"^\| (A\d+) \|(.{0,160})", asks.read_text(), re.M)
        waiting = [(a, t) for a, t in pending if "CORY" in t.upper()]
        if waiting:
            out.append({
                "stream": "site", "task_class": "triage",
                "escalations": None,
                "title": f"{len(waiting)} ask(s) wait on Cory — find the ones that only need a measurement",
                "dedupe_key": "asks:waiting-sweep",
                "evidence": ["CORY-ASKS.md"],
                "consequence": (
                    "For each ask whose answer depends on a number nobody has "
                    "measured, emit the measurement as its own node and say so "
                    "in the row. An ask waiting on Cory for a fact is not "
                    "waiting on Cory."),
                "writes": ["CORY-ASKS.md"],
                "prompt": (
                    f"{PREAMBLE}\n"
                    f"{len(waiting)} row(s) in CORY-ASKS.md carry status CORY — "
                    "nobody but Cory can move them. That is correct for a "
                    "preference and WRONG for a fact.\n\n"
                    "FOR EACH ONE, decide which it is: does answering require a "
                    "RULING (his taste, his money, his risk) or a MEASUREMENT "
                    "(a number nobody has taken)? Say which, per row, with the "
                    "sentence from the row that decides it.\n\n"
                    "Where it is a measurement, write the measurement down as a "
                    "task someone could run tomorrow — the evidence it needs "
                    "and the bar that would settle it — and note it in the row. "
                    "Do NOT answer the ruling ones; do not guess his "
                    "preference.\n\n"
                    "This is a triage node. Read, classify, write the rows. Do "
                    "not start any of the measurements."),
            })
    return out


# ── DATA ─────────────────────────────────────────────────────────────────────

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
        #: the row must NAME a change, or there is nothing to promote. A TRUE
        #: finding whose route is "record it and move on" is already finished.
        if not re.search(r"→\s*(ship|file|enter|the arm|promote|re-?base|becomes)",
                         cells[1], re.I):
            continue
        out.append({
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
    #: HARD CAP AT ONE. These are opus/xhigh and they ship code Cory drafts on;
    #: a backlog of 34 must drain one a day with a human reading each, not four
    #: in a morning.
    return out[:1]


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
    #: ⚠️ `promote` IS WATCHED TOO, AND IT WAS LEFT OUT ON THE FIRST WIRING.
    #: It is the only stream whose output is a CHANGE rather than a finding, so
    #: a promote stream that goes silent is the project's largest measured
    #: failure quietly resuming — 45 rows graded TRUE, 11 with a consequence
    #: executed. A quiet finder is a slow month; a quiet promoter is the pile.
    for stream in ("study", "site", "data", "promote"):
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
