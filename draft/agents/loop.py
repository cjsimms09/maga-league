#!/usr/bin/env python3
# TERRITORY: A
"""ONE TURN OF THE LOOP: generate work, then hand the ready nodes to agents.

Cory, 2026-12-30: *"Closed loops agents build agents, constantly improving,
looking for edge, testing edge, looking for data, improving user interface."*

    generate  →  graph  →  dispatch  →  agent runs  →  grade  →  generate
                   ↑                                            │
                   └────────────────────────────────────────────┘

The loop closes through the repo's OWN existing instruments, not a new one:
an agent's work lands as a PREDICTION-LEDGER grade or a DEFECT-REGISTER row,
`ledger_triage.py` reads those back, and the study generator turns what is
still overdue into the next node. That is why this file is short — almost
everything it needs was already here and unwired.

── WHAT THIS FILE WILL AND WILL NOT DO BY ITSELF ────────────────────────────

`--plan` (the default) generates and prints, and writes the graph. It spends
nothing and is safe on a timer.

`--dispatch` additionally emits, for each ready node, the exact
`create_session` call to run it at the model and effort the policy resolved.
⚠️ IT PRINTS THEM; IT DOES NOT CALL. A python file cannot reach the session
API, and more importantly: the thing that spawns paid agents from
machine-written prompts should be a step somebody can read the morning it runs,
not a side effect buried in a cron. The runner that makes those calls is
`.github/workflows/agent-loop.yml`, which is where the budget and the caps
live, visibly.

── THE BUDGET, WHICH IS THE WHOLE TOKEN-CONSCIOUSNESS STORY ─────────────────

Cory: *"smart and token conscious. Using highest available model and effort
when needed and lowest when not."*

  · the policy table decides model and effort from the TASK, never the asker;
  · `graph.ready()` returns CHEAPEST FIRST, so sweeps run before studies and a
    cheap node can make a dear one unnecessary;
  · `MAX_PER_TURN` and `MAX_DEAR_PER_TURN` cap a single turn, and the dear cap
    is separate because one opus/xhigh node can cost more than twenty haiku
    ones — a single count is the metric that lets that through;
  · every generator caps its own emissions per run, so a backlog of 33
    gradeable rows does not become 33 dispatches in one morning.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "draft"))

from agents import (budget, context, generators, graph, policy,  # noqa: E402
                    reconcile, scoreboard)

#: A turn's ceiling. Deliberately small: the loop runs daily, so the throughput
#: that matters is per-week, and a small cap means a bad generator wastes one
#: morning instead of a month.
MAX_PER_TURN = 4
#: Separately capped, because a count cannot see that one of these is 50x the
#: others. tier >= 4 is opus.
#: ⬆️ 1 -> 2 on 2026-12-31 (register 623). This was THE binding constraint on
#: everything Cory has asked for all month: 14 dear nodes (every study, every
#: fix) queued behind a one-per-turn cap is a two-week wait, while the week's
#: budget ran at 100 units of 400. I flagged raising it earlier in the session as
#: a spend decision that was his to make; *"I have tons of usage left ... we
#: might as well use them in a productive way"* is that decision.
MAX_DEAR_PER_TURN = 2
DEAR_TIER = 4


def generate(d: dict, today: dt.date) -> dict:
    """Run every generator; add what is new. Returns a per-stream tally."""
    tally: dict[str, dict[str, int]] = {}
    #: ⚠️ LAZY, AND IT IS A BUG FIX. This was a list literal, so all four
    #: generators ran before a single node was added — and `meta_candidates`
    #: reads the graph to decide which streams are quiet. It therefore saw an
    #: EMPTY graph on every run and emitted a "this stream produced nothing"
    #: node for all three streams, on the same turn those streams each produced
    #: work. Three spurious synthesis nodes at opus/xhigh, which is the single
    #: most expensive mistake this file could make, and it was in the first run.
    #: Caught by reading the output instead of the exit code.
    batches = [
        #: SCOREBOARD RUNS FIRST, because it is the only generator accountable to
        #: the number the loop exists to move (register 598). It emits at most one
        #: node and only when that number has stalled, so it costs nothing on the
        #: runs where the loop is already aimed at it.
        ("scoreboard", lambda: generators.scoreboard_candidates(d, today)),
        #: the only generator whose input is the league's own history
        #: rather than a list a human wrote (register 612)
        ("hypothesis", lambda: generators.hypothesis_candidates(d, today)),
        #: checks our own numbers make macro sense; silent when clean (615)
        ("sanity", lambda: generators.sanity_candidates(d, today)),
        #: reads other people's published models for technique (616)
        ("scout", lambda: generators.scout_candidates(d, today)),
        ("study", generators.study_candidates),
        ("site", lambda: generators.site_candidates(today)),
        ("data", generators.data_candidates),
        ("football", generators.football_candidates),
        ("fix", lambda: generators.fix_candidates(today)),
        #: PROMOTE RUNS BEFORE META and after the finders, because it reads
        #: what the finders produced on earlier turns. It is the only stream
        #: whose output is a CHANGE; the rest only find.
        ("promote", generators.promote_candidates),
        #: REVIEW RUNS AFTER the finders and before meta: it reads what
        #: earlier turns CLOSED, and meta must see its nodes.
        ("review", lambda: generators.review_candidates(d)),
        ("meta", lambda: generators.meta_candidates(d, today)),
    ]
    offered_keys: set[str] = set()
    for stream, make in batches:
        cands = make()
        added = dup = 0
        for c in cands:
            _node, how = graph.add(
                d,
                stream=c["stream"], task_class=c["task_class"],
                title=c["title"], prompt=c["prompt"],
                evidence=c["evidence"], consequence=c["consequence"],
                needs=c.get("needs"), writes=c.get("writes"),
                escalations=c.get("escalations"),
                dedupe_key=c.get("dedupe_key"),
                created_by=f"{stream}_candidates",
            )
            added += how == "added"
            dup += how == "duplicate"
        tally[stream] = {"added": added, "already_open": dup,
                         "offered": len(cands)}
        offered_keys.update(c.get("dedupe_key") or c["title"] for c in cands)
    #: ⚠️ carried out so the turn can spot a RENAMED key: a `wasted` or
    #: `refused` verdict sticks only to a key, so a generator rewrite silently
    #: resurrects declined work under a new name (S7 -> S27, found in the first
    #: full CI run). Reported, not blocked — retiring a signal is a real thing.
    tally["_offered_keys"] = offered_keys
    return tally


def pick(d: dict) -> tuple[list[dict], list[str]]:
    """The nodes this turn would run, and why the rest were held."""
    #: ⚠️ THE DEAR SLOT IS RESERVED, AND THE FIRST VERSION STARVED IT TO ZERO.
    #: Taking `graph.ready()` cheapest-first and stopping at the turn cap meant
    #: four cheap site nodes filled the turn and every study was held — on a
    #: graph holding three of them. Run daily that is a loop that never
    #: experiments, which is the one thing Cory asked for first.
    #:
    #: Cheapest-first is still right for the ORDER work runs in (a sweep can
    #: make a study unnecessary) but it must not decide WHO GETS IN. So the
    #: turn reserves MAX_DEAR_PER_TURN slots for tier >= DEAR_TIER and fills the
    #: rest with the cheapest ready work.
    rdy = graph.ready(d)
    dear_ready = [n for n in rdy if n["policy"]["tier"] >= DEAR_TIER]
    cheap_ready = [n for n in rdy if n["policy"]["tier"] < DEAR_TIER]

    take_dear = dear_ready[:MAX_DEAR_PER_TURN]
    cheap_slots = MAX_PER_TURN - len(take_dear)

    #: ⛔ REVIEW MUST NOT EAT THE TURN. `review_candidates` emits at most ONE
    #: node per run, so generation is capped — but EXECUTION was not, and a
    #: review backlog accrues: three findings closed on 2026-12-30 and the next
    #: turn's table came back R21 / R30 / R31 / F12, i.e. THREE OF FOUR SLOTS
    #: re-checking old work and one slot doing new work.
    #:
    #: Review earns its place — R19 overturned S7 on the first run, which is the
    #: only reason that generator's waste rate is honest — but a loop that
    #: spends three quarters of its day auditing itself has stopped looking for
    #: edge, and reviews beget reviews, so the ratio does not self-correct. Half
    #: the cheap slots is the cap; the rest wait their turn and are reported as
    #: held, not dropped.
    review_cap = max(1, cheap_slots // 2)
    take_cheap, reviews_taken = [], 0
    for n in cheap_ready:
        if len(take_cheap) >= cheap_slots:
            break
        if n.get("stream") == "review":
            if reviews_taken >= review_cap:
                continue
            reviews_taken += 1
        take_cheap.append(n)

    chosen = sorted(take_cheap + take_dear, key=lambda n: n["policy"]["tier"])
    picked = {n["id"] for n in chosen}
    held = []
    for n in rdy:
        if n["id"] in picked:
            continue
        if n["policy"]["tier"] >= DEAR_TIER:
            held.append(f"{n['id']}: dear slot taken "
                        f"({MAX_DEAR_PER_TURN}/turn at {n['model']}/{n['effort']})")
        elif n.get("stream") == "review" and reviews_taken >= review_cap:
            held.append(f"{n['id']}: review cap ({review_cap} of {cheap_slots} "
                        "cheap slots) — review must not eat the turn")
        else:
            held.append(f"{n['id']}: turn cap ({MAX_PER_TURN}), "
                        f"{cheap_slots} cheap slot(s) this turn")
    return chosen, held


def session_call(n: dict, standing: list[str]) -> dict:
    """The create_session arguments for one node. The prompt is assembled here
    so the standing rulings and the write-scope reach EVERY agent, whatever
    generator wrote the body."""
    scope = ("\n\nYOU MAY WRITE: " + ", ".join(n["writes"])
             if n["writes"] else
             "\n\nTHIS NODE IS READ-ONLY. Report; change nothing.")

    #: ⚠️ WHAT THE REPO ALREADY KNOWS, LOOKED UP HERE SO EVERY STREAM GETS IT.
    #: Two of the first four prompts ever dispatched needed a HUMAN to patch in
    #: a fact the register already held (478: CBS/ESPN switched from season
    #: totals to weekly rows; 463/471: the props arm already beats the
    #: champion). That human is the thing this loop exists to remove, so the
    #: lookup they did by hand runs for every node — and it goes in ABOVE the
    #: standing rulings, because a prior row is likelier to change the work than
    #: a ruling the node was never going to break.
    prior = context.block(n["title"], n["prompt"][:900])
    return {
        "title": f"[{n['id']}] {n['title'][:70]}",
        "model": n["model"],
        "effort": n["effort"],
        #: DE-DUPLICATED, and that is not cosmetic: the session API REFUSES a
        #: duplicate tag outright ("values must be unique"), so every node whose
        #: stream equals its task class was UN-SPAWNABLE by a session. That is
        #: all 8 ready `study/study` and `fix/fix` nodes -- the two streams Cory
        #: asked for by name ("things studied and graded", "errors caught
        #: fixed"). It never surfaced because the only path that could run them,
        #: the unattended runner, uses --emit-top/--emit-prompt and carries no
        #: tags, and it was capped at tier 2 -- below both classes -- until
        #: 2026-12-31. Two independent blocks on the same two streams.
        #: Register 640.
        "tags": list(dict.fromkeys(["agent-loop", n["stream"], n["task_class"]])),
        "prompt": (
            n["prompt"]
            + scope
            + "\n\nEVIDENCE (read these, do not go looking elsewhere first):\n"
            + "".join(f"  - {p}\n" for p in n["evidence"])
            + "\nWHERE THIS ROUTES WHEN YOU ARE DONE:\n  " + n["consequence"]
            + (("\n\n" + prior) if prior else "")
            + "\n\nSTANDING RULINGS — these are settled; do not re-open them:\n"
            + "".join(f"  ⛔ {s}\n" for s in standing)
            + "\nBRANCH: work on claude/agent-" + n["id"].lower()
            + " and push there. Do not push to main except the mailbox files "
              "(DEFECT-REGISTER.md, PREDICTION-LEDGER.md, CORY-ASKS.md).\n"
            + "\nWHEN YOU FINISH, TWO THINGS, IN THIS ORDER:\n"
              "  1. File a DEFECT-REGISTER row (`node "
              "draft/tools/file_register_row.js`) naming what you found and "
              "what you changed. A node that ends without one is "
              "indistinguishable from a node that never ran.\n"
              "  2. CLOSE YOUR OWN NODE, or the loop cannot improve. Run:\n"
              "       python3 -c \"import sys;sys.path.insert(0,'draft');"
              "from agents import graph;d=graph.load();"
              f"graph.close(d,'{n['id']}','<outcome>','<what you produced>',"
              "note='<why>',today='<YYYY-MM-DD>');graph.save(d)\"\n"
              "     and commit draft/data/agent_graph.json.\n"
              "     ⚠️ AND WRITE THAT ONE WORD TO /tmp/node-outcome.txt as well "
              "(`echo found > /tmp/node-outcome.txt`). It is the SAME word; the "
              "duplication is deliberate. Four of the first seven agents did "
              "their work, filed a register row and skipped this closing "
              "command, because a bookkeeping step at the end of a turn gets "
              "skipped — so an unattended runner reads that file and closes the "
              "node for you. Skip BOTH and the loop records your work as "
              "`found` off the diff, which may undersell it.\n"
              "     OUTCOMES: `shipped` (a change landed or a Tier decision was "
              "filed with its proof) · `found` (a real finding something else "
              "can act on) · `nothing` (ran honestly, the answer was no — A "
              "GOOD OUTCOME, a graded null is knowledge) · `wasted` (the "
              "premise was wrong, the file was not there, it had already "
              "shipped) · `refused` (out of scope, a standing ruling, or it "
              "needed a Tier decision you may not take).\n"
              "     ⚠️ BE HONEST ABOUT `wasted`. It is the only outcome counted "
              "against the generator that emitted you, and that is the whole "
              "mechanism by which this loop stops producing work nobody "
              "needed. Marking a wrong premise `found` to look productive "
              "breaks the one measurement that makes the system improve.\n"
              "     ⚠️ IF YOU STOPPED FOR WANT OF A CAPABILITY — no store, no "
              "harness, no fetcher — close `refused` with a note that says "
              "`needs a store: <the thing>` in those words. That exact phrasing "
              "is what makes the loop build it for you; a vague note builds "
              "nothing."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dispatch", action="store_true",
                    help="also print the create_session calls for ready nodes")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--today")
    ap.add_argument("--dry-run", action="store_true",
                    help="generate and report, write nothing")
    #: ⛔ THE UNATTENDED PATH NEEDS THE PROMPT ON STDOUT AND NOTHING ELSE. A
    #: scheduled Actions job pipes this straight into headless Claude, so one
    #: stray banner line becomes part of the agent's own instructions.
    ap.add_argument("--emit-prompt", metavar="NODE_ID",
                    help="print one node's full assembled prompt to stdout and "
                         "exit; nothing else goes to stdout")
    ap.add_argument("--emit-top", action="store_true",
                    help="print the id of the node this turn would run first, "
                         "honouring the caps and the reserved dear slot")
    ap.add_argument("--max-tier", type=int, default=None,
                    help="skip nodes above this tier — an unattended runner is "
                         "ONE model, so it must not be handed an opus node")
    ap.add_argument("--prefer-dear", action="store_true",
                    help="take the DEAREST node this turn allows instead of the "
                         "cheapest — for the unattended runner, which takes one "
                         "node a day and must not spend every day on cheap work")
    a = ap.parse_args(argv)
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()

    if a.emit_prompt or a.emit_top:
        import sys as _s
        pf0 = policy.controls()
        if pf0:
            print("policy controls failed: " + "; ".join(pf0), file=_s.stderr)
            return 1
        d0 = graph.load()
        reconcile.apply(d0, today.isoformat())
        generate(d0, today)
        if graph.validate(d0):
            print("graph invalid — refusing to emit", file=_s.stderr)
            return 2
        graph.save(d0)
        chosen0, _h = pick(d0)
        if a.max_tier is not None:
            chosen0 = [c for c in chosen0
                       if int((c.get("policy") or {}).get("tier", 99)) <= a.max_tier]
        if not chosen0:
            return 3
        if a.emit_top:
            #: ⛔ WHY --prefer-dear EXISTS (register 618). Cory, 2026-12-31:
            #: *"errors need to be caught fixed, data found when available,
            #: things studied and graded, then decisions made on wether to use
            #: ... all without input from me."* Measured that day: THREE of
            #: those five steps could not run unattended at all. `pick()`
            #: reserves a dear slot, but `chosen0[0]` is the CHEAPEST node, and
            #: the unattended runner takes exactly one node a day -- with 11
            #: cheap nodes queued ahead of 14 dear ones, a study would not have
            #: been reached for eleven days, and `--max-tier 2` filtered it out
            #: before then anyway. That is register 571's starvation returning
            #: through a second door: the dear slot was reserved for the
            #: DISPATCH turn and never for this path.
            #:
            #: Cheap work is NOT being starved by this: the watched dispatch
            #: turn clears four a turn, and `site` and `review` have both
            #: produced (2 shipped, 3 closed) while `study` has closed NOTHING.
            pool = chosen0
            if a.prefer_dear:
                pool = sorted(chosen0, key=lambda c: -int(
                    (c.get("policy") or {}).get("tier", 0)))
            print(pool[0]["id"])
            return 0
        n0 = graph.by_id(d0).get(a.emit_prompt)
        if n0 is None:
            print(f"no such node: {a.emit_prompt}", file=_s.stderr)
            return 4
        #: session_call returns the create_session ARGUMENTS; the unattended
        #: runner wants only the prompt, which is the field that carries the
        #: standing rulings and the write-scope.
        print(session_call(n0, d0["_standing"])["prompt"])
        return 0

    #: Rule 3f, before anything is dispatched on the table.
    pf = policy.controls()
    if pf:
        print("⛔ POLICY CONTROLS FAILED — refusing to generate or dispatch:")
        for f in pf:
            print("   ·", f)
        return 1

    d = graph.load()
    tally = generate(d, today)

    bad = graph.validate(d)
    if bad:
        #: A generator that emitted an invalid node must not have its work
        #: written: the store is what the dispatcher trusts.
        print(f"⛔ {len(bad)} invalid node(s) — NOT writing the graph:")
        for b in bad[:12]:
            print("   ·", b)
        return 1

    if not a.dry_run:
        graph.save(d)

    chosen, held = pick(d)

    if a.json:
        print(json.dumps({
            "today": today.isoformat(), "controls_passed": True,
            #: ⛔ `_offered_keys` IS A SET AND json.dumps CANNOT SERIALISE IT, SO
            #: THIS WHOLE PATH CRASHED (A, 2026-12-31, register 605). The text
            #: report below already skips `_`-prefixed keys -- whoever added
            #: `_offered_keys` special-cased the human path and missed this one.
            #: `--dispatch --json` is the ONLY path the daily dispatch routine
            #: uses, so the dispatcher had never once emitted a list: the first
            #: real dispatch turn died here with
            #: `TypeError: Object of type set is not JSON serializable`.
            #: The internal bookkeeping key is not part of the report either way.
            "generated": {k: v for k, v in tally.items()
                          if not k.startswith("_")},
            "ready": len(graph.ready(d)),
            "dispatch": [session_call(n, d["_standing"]) for n in chosen],
            "held": held,
        }, indent=1))
        return 0

    print("=" * 74)
    print(f"AGENT LOOP — {today}   (policy controls green)")
    print("=" * 74)
    #: ⚠️ THE OBJECTIVE FUNCTION, PRINTED FIRST, EVERY TURN. Measured on
    #: 2026-12-30: zero of the six streams referenced the draft outcome at all.
    #: The loop was busy and not accountable — every stream answering to its own
    #: signal and none to whether Cory drafts better. A scoreboard nobody reads
    #: is a scoreboard nobody is accountable to, so it goes above the work.
    print("\n── THE NUMBER THIS LOOP EXISTS TO MOVE ──")
    for line in scoreboard.report(today):
        print("  " + line)

    #: ⛔ BEFORE ANYTHING ELSE: bring the graph into line with verdicts the
    #: register already holds. Review node R19 overturned S7 in register 580 and
    #: did NOT run `graph.correct`, so S7 kept reading `found` and the
    #: generator that produced it kept a clean yield — the one mechanism that
    #: makes this loop improve never saw the correction. Any step that depends
    #: on an agent voluntarily running a bookkeeping command at the end of its
    #: turn gets skipped some of the time. Read it off the artifact instead,
    #: which is what `ledger_triage.py` has always done with grades.
    applied = reconcile.apply(d, today.isoformat())
    if applied:
        print("\n── RECONCILED FROM THE REGISTER ──")
        for line in applied:
            print("  " + line)

    #: ⚠️ SPEND AGAINST YIELD, not spend. A loop that spends its whole allowance
    #: on work that lands is doing what it should; one that spends a tenth of it
    #: on nothing is the failure, and a ceiling cannot tell those apart.
    print("\n── WHAT IT HAS SPENT, AND WHETHER IT BOUGHT ANYTHING ──")
    for line in budget.report(d, today):
        print("  " + line)

    #: a ceiling breach stops the turn. The per-turn caps cannot produce one on
    #: their own, so a breach means they were raised, bypassed, or something is
    #: dispatching outside the loop — none of which should keep spending.
    hard = [a for a in budget.alarms(d, today) if a.startswith("⛔")]
    if hard:
        print("\n⛔ DISPATCH HELD — the loop will not spend through this:")
        for a in hard:
            print("   " + a)
        return 2
    print("\n── GENERATED (prompts written from the repo's own state) ──")
    for stream, t in tally.items():
        if stream.startswith("_"):
            continue
        print(f"  {stream:<6} offered {t['offered']:>2} · new {t['added']:>2} · "
              f"already open {t['already_open']:>2}")
    orphans = graph.orphaned_keys(d, tally.get("_offered_keys") or set())
    if orphans:
        print("\n⚠️ CLOSED NODES WHOSE SIGNAL NO GENERATOR OFFERS ANY MORE")
        print("   (a renamed key voids its verdict — declined work can return)")
        for o in orphans:
            print(f"   {o['id']} [{o['outcome']}] key={o['key']} — {o['title']}")

    print(f"\n── THE GRAPH ── {len(d['nodes'])} node(s), "
          f"{len(graph.ready(d))} ready")

    print(f"\n── THIS TURN WOULD RUN {len(chosen)} "
          f"(cap {MAX_PER_TURN}, dear cap {MAX_DEAR_PER_TURN}) ──")
    for n in chosen:
        esc = n["policy"]["escalations_applied"]
        print(f"  → {n['id']:<5} {n['model']:>6}/{n['effort']:<6} "
              f"{n['stream']:<6} {n['title'][:52]}")
        print(f"      tier {n['policy']['base_tier']}→{n['policy']['tier']}"
              + (f" via {', '.join(esc)}" if esc else " (no escalation)"))
    for h in held:
        print(f"  · HELD {h}")

    if a.dispatch:
        print("\n── create_session CALLS (printed, not made — see "
              "agent-loop.yml) ──")
        for n in chosen:
            c = session_call(n, d["_standing"])
            print(f"\n  {n['id']}  model={c['model']} effort={c['effort']} "
                  f"tags={c['tags']}")
            print(f"      prompt: {len(c['prompt'])} chars, "
                  f"{len(n['evidence'])} evidence path(s)")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
