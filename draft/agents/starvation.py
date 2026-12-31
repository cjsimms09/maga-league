#!/usr/bin/env python3
"""Does the loop actually EXPERIMENT, or only look busy?

⛔ WHY THIS EXISTS (register 611). Cory asked on 2026-12-31 whether the loop was
testing projections and looking for edge — *"that is almost more important"* —
and the measured answer was no: the `study` stream had FOUR nodes ready and ZERO
ever closed, while `site` had closed five.

⚠️ AND THE FAILURE WAS NAMED ON DAY ONE, IN THE LOOP'S OWN FOUNDING REGISTER ROW
(571), in these words: *"Cheap work starved the experiments to zero — cheapest-
first plus a turn cap filled the turn with four site nodes and held all three
studies; run daily that is a loop that never experiments, which is the first
thing Cory asked for. The dear slot is now RESERVED, not competed for."*

So the diagnosis was right, a fix was applied to the CAP half (experiments get a
reserved slot), and **nothing was ever built to check that the fix worked**. It
did not: within a tier `graph.ready()` sorted by node ID, so the reserved slot
went to whichever dear node sorted first alphabetically and the `study` nodes —
ids beginning with "S" — sat at positions 8 to 11 of eleven in a queue that
moves one a turn. The same outcome, through a different mechanism, with the row
naming it sitting unread.

**That is the lesson this file is: a fix with no instrument is a hope.** The loop
already measured its spend (`budget.py`) and the engine's standing
(`scoreboard.py`), and `budget.py` even recorded the stream on every node — and
nothing aggregated it, so a stream with four ready and no closures sat in a JSON
file that three instruments opened every day.

RUN:  python3 draft/agents/starvation.py [--json] [--controls]
      exits 1 when a stream is starved, so the GO sweep lists it as red
"""

from __future__ import annotations

import datetime as dt
import json
import sys

#: A stream with work queued and nothing EVER finished is the loud case: it has
#: never once produced, whatever the queue says it is doing.
NEVER_PRODUCED_READY = 2

#: A stream that used to produce and has gone quiet while others ship. Three
#: weeks is longer than any single node should take and short enough to act on.
QUIET_DAYS = 21

#: ⚠️ The streams this is ABOUT. Cory's priority, not an even-handed audit:
#: `site` going quiet is a preference, `study` going quiet is the loop failing
#: at the first thing he asked it for. Bookkeeping streams are reported for
#: context and never redden the sweep.
EDGE_STREAMS = ("study", "football", "promote", "data")


def _last_closure(node: dict) -> str | None:
    best = None
    for h in node.get("history") or []:
        if h.get("event") in ("closed", "graded") or h.get("outcome"):
            d = h.get("date") or (h.get("at") or "")[:10]
            if d and (best is None or d > best):
                best = d
    return best


def measure(graph_doc: dict, today: str) -> dict:
    """Per stream: what is queued, what has ever finished, and how long ago."""
    streams: dict[str, dict] = {}
    for n in graph_doc.get("nodes", []):
        s = n.get("stream") or "(none)"
        row = streams.setdefault(s, {"ready": 0, "running": 0, "closed": 0,
                                     "useful": 0, "last_closed": None})
        st = n.get("status")
        if st == "ready":
            row["ready"] += 1
        elif st == "running":
            row["running"] += 1
        elif st in ("closed", "graded"):
            row["closed"] += 1
            #: a node closed `wasted` or `nothing` is a real outcome but it is
            #: not production — a stream that only ever wastes is still starved
            #: of results, and saying otherwise would hide the thing we measure.
            if n.get("outcome") in ("shipped", "found"):
                row["useful"] += 1
            lc = _last_closure(n)
            if lc and (row["last_closed"] is None or lc > row["last_closed"]):
                row["last_closed"] = lc

    t = dt.date.fromisoformat(today)
    starved, noted = [], []
    for s, row in sorted(streams.items()):
        row["days_since_closure"] = (
            (t - dt.date.fromisoformat(row["last_closed"])).days
            if row["last_closed"] else None)
        queued = row["ready"] + row["running"]
        why = None
        if row["closed"] == 0 and queued >= NEVER_PRODUCED_READY:
            why = (f"{queued} queued and NOTHING has ever closed — this stream "
                   f"has never once produced")
        elif queued and row["days_since_closure"] is not None \
                and row["days_since_closure"] >= QUIET_DAYS:
            why = (f"{queued} queued and nothing closed in "
                   f"{row['days_since_closure']}d")
        elif row["closed"] and row["useful"] == 0 and queued:
            why = (f"{row['closed']} closed, NONE of them shipped or found "
                   f"anything, {queued} still queued")
        if why:
            (starved if s in EDGE_STREAMS else noted).append({"stream": s, "why": why, **row})
    return {"today": today, "streams": streams, "starved": starved,
            "noted": noted}


def controls(out=None) -> bool:
    o = out or sys.stdout
    ok, bad = [], []

    def ck(label, cond):
        (ok if cond else bad).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=o)

    #: KNOWN POSITIVE — the exact state Cory's question exposed. Four study
    #: nodes queued, none ever closed, while site ships. This MUST red, or the
    #: instrument does not detect the thing it was written for.
    g = {"nodes": [
        {"id": f"S{i}", "stream": "study", "status": "ready"} for i in range(4)
    ] + [
        {"id": "T1", "stream": "site", "status": "closed", "outcome": "shipped",
         "history": [{"event": "closed", "date": "2026-12-30"}]},
    ]}
    m = measure(g, "2026-12-31")
    ck("KNOWN POSITIVE — 4 study ready / 0 ever closed is reported as starved",
       [x["stream"] for x in m["starved"]] == ["study"])

    #: KNOWN NEGATIVE — a healthy edge stream must NOT red, or the sweep learns
    #: to ignore it. This is the failure that matters most: an alarm that is
    #: always on is register 319's wallpaper.
    g2 = {"nodes": [
        {"id": "S1", "stream": "study", "status": "ready"},
        {"id": "S2", "stream": "study", "status": "closed", "outcome": "found",
         "history": [{"event": "closed", "date": "2026-12-29"}]},
    ]}
    ck("KNOWN NEGATIVE — a study stream that closed something 2d ago is clean",
       measure(g2, "2026-12-31")["starved"] == [])

    #: KNOWN NEGATIVE — one queued node and nothing closed is NOT yet a finding;
    #: a brand-new stream has to be allowed to start.
    g3 = {"nodes": [{"id": "S1", "stream": "study", "status": "ready"}]}
    ck("KNOWN NEGATIVE — a single queued node is not called starved",
       measure(g3, "2026-12-31")["starved"] == [])

    #: KNOWN POSITIVE — a stream that closes nodes but never produces anything
    #: is starved of RESULTS, which is the quieter half of the same question.
    g4 = {"nodes": [
        {"id": "S1", "stream": "study", "status": "ready"},
        {"id": "S2", "stream": "study", "status": "closed", "outcome": "wasted",
         "history": [{"event": "closed", "date": "2026-12-30"}]},
    ]}
    ck("KNOWN POSITIVE — closed but never shipped/found is reported",
       [x["stream"] for x in measure(g4, "2026-12-31")["starved"]] == ["study"])

    #: KNOWN NEGATIVE — a starved BOOKKEEPING stream is context, never a red.
    #: Cory's priority is the point; `site` going quiet is a preference.
    g5 = {"nodes": [{"id": "T%d" % i, "stream": "site", "status": "ready"}
                    for i in range(4)]}
    m5 = measure(g5, "2026-12-31")
    ck("KNOWN NEGATIVE — a quiet `site` stream is noted, not reddened",
       m5["starved"] == [] and [x["stream"] for x in m5["noted"]] == ["site"])

    #: KNOWN POSITIVE — it reads the REAL graph without raising.
    try:
        sys.path.insert(0, "draft")
        from agents import graph as _g
        real = measure(_g.load(), dt.date.today().isoformat())
        ck("KNOWN POSITIVE — reads the live graph", isinstance(real["streams"], dict)
           and len(real["streams"]) >= 3)
    except Exception as e:  # pragma: no cover
        ck(f"KNOWN POSITIVE — reads the live graph (raised {type(e).__name__})", False)

    print(f"\n  {len(ok)} passed, {len(bad)} failed", file=o)
    return not bad


def main(argv) -> int:
    as_json = "--json" in argv
    if "--controls" in argv:
        return 0 if controls() else 1
    #: ⚠️ controls to STDERR under --json: go_status parses stdout, and a tool
    #: that prints its controls into its own JSON ships inert (register 596 did
    #: exactly that and the alarm reached nobody).
    if not controls(out=sys.stderr if as_json else sys.stdout):
        print("::error::starvation controls failed — reporting nothing", file=sys.stderr)
        return 1

    sys.path.insert(0, "draft")
    from agents import graph

    m = measure(graph.load(), dt.date.today().isoformat())
    if as_json:
        print(json.dumps(m, indent=1))
        return 1 if m["starved"] else 0

    print("\n  stream      ready  run  closed  useful  last closure")
    for s, r in sorted(m["streams"].items()):
        print(f"  {s:<11} {r['ready']:>5} {r['running']:>4} {r['closed']:>7} "
              f"{r['useful']:>7}  {r['last_closed'] or 'never'}")
    if m["starved"]:
        print("\n  🔴 THE LOOP IS NOT DOING THE THING IT IS FOR:")
        for x in m["starved"]:
            print(f"     {x['stream']}: {x['why']}")
    else:
        print("\n  ✅ every edge stream is producing")
    for x in m["noted"]:
        print(f"     (noted, not red) {x['stream']}: {x['why']}")
    return 1 if m["starved"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
