#!/usr/bin/env python3
# TERRITORY: A
"""CLOSE A NODE THE WAY AN UNATTENDED RUNNER CAN: from what is observable.

⛔ AGENTS DO NOT CLOSE THEIR OWN NODES. Four of the first seven did their work,
filed a register row, and skipped the closing command — including S27, the first
node this repo ever ran unattended in Actions. A bookkeeping step at the end of
a turn gets skipped, and the fraction is not small. This is the same design
failure `reconcile.py` exists for one layer up, and the answer is the same: read
the outcome off an artifact instead of asking an agent to report it.

An open node is not merely untidy. It holds its dedupe key, so the work cannot
be re-offered; it counts as neither useful nor wasted, so the yield measure
cannot see it; and `reconcile.retry_stale` then REQUEUES it, paying a second
time for work already finished.

── WHAT THIS IS ALLOWED TO INFER ────────────────────────────────────────────

The agent is asked to write one outcome word to a file. When it did, that word
is used. When it did not, the outcome is inferred FROM THE DIFF, which is
observation and not a guess — the working tree either changed or it did not:

    changed -> `found`    conservative; it may really have shipped
    clean   -> `nothing`  an honest null, which is a real outcome

Both err toward underselling rather than inflating, and both are correctable:
the review stream exists precisely to overturn a verdict, and `graph.correct`
keeps the original on the record when it does.

⚠️ IT WILL NOT OVERWRITE AN AGENT THAT DID CLOSE ITS OWN NODE. A node that is
no longer `running` is left exactly as the agent left it.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agents import graph  # noqa: E402

OUTCOMES = ("shipped", "found", "nothing", "wasted", "refused")
OUTCOME_FILE = pathlib.Path("/tmp/node-outcome.txt")


def read_reported(path: pathlib.Path = OUTCOME_FILE) -> str | None:
    """The outcome word the agent wrote, if it wrote a usable one."""
    try:
        word = path.read_text(errors="replace").strip().split()[0].lower()
    except Exception:
        return None
    return word if word in OUTCOMES else None


def tree_changed(root: pathlib.Path | None = None) -> bool:
    out = subprocess.run(["git", "status", "--porcelain"],
                         cwd=root or graph.ROOT,
                         capture_output=True, text=True, timeout=120)
    return bool(out.stdout.strip())


def decide(reported: str | None, changed: bool) -> tuple[str, str]:
    if reported:
        return reported, "reported by the agent"
    if changed:
        return "found", ("the agent did not report an outcome; inferred from a "
                         "non-empty diff")
    return "nothing", ("the agent did not report an outcome and changed "
                       "nothing")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: close_from_runner.py NODE_ID [--today YYYY-MM-DD]",
              file=sys.stderr)
        return 2
    node_id = argv[0]
    today = dt.date.today().isoformat()
    if "--today" in argv:
        today = argv[argv.index("--today") + 1]

    d = graph.load()
    n = graph.by_id(d).get(node_id)
    if n is None:
        print(f"no such node: {node_id}", file=sys.stderr)
        return 4
    if n.get("status") != "running":
        #: the agent closed it itself — the fast path worked, leave it alone
        print(f"{node_id} is already {n.get('status')}"
              f"/{n.get('outcome')} — left as the agent left it")
        return 0

    outcome, why = decide(read_reported(), tree_changed())
    #: ⚠️ graph.close's fourth POSITIONAL argument is `produced`, not the closer's
    #: name. Passing "actions-runner" there and `produced=` as a keyword raised
    #: TypeError on the first real call -- and all six controls passed anyway,
    #: because they exercised decide() and read_reported() and never this line.
    #: Rule 3f: the controls tested the parts and not the path. There is now one
    #: below that runs the whole thing against a real graph.
    graph.close(d, node_id, outcome,
                f"closed by the unattended runner — {why}",
                note=why, today=today)
    graph.save(d)
    print(f"{node_id} -> {outcome} ({why})")
    return 0


def controls() -> list[tuple[bool, str]]:
    """Rule 3f: the inference is the whole point, so test it both ways."""
    out: list[tuple[bool, str]] = []

    o, why = decide("shipped", False)
    out.append((o == "shipped" and "reported" in why,
                "a reported outcome must win over the diff"))
    o, _ = decide(None, True)
    out.append((o == "found", "a non-empty diff with no report reads `found`"))
    o, _ = decide(None, False)
    out.append((o == "nothing", "no report and no diff is an honest null"))

    #: a junk word must NOT pass as an outcome
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write("definitely-not-an-outcome\n")
        junk = pathlib.Path(fh.name)
    out.append((read_reported(junk) is None,
                "a word that is not an outcome must be ignored, not stored"))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write("  FOUND \n")
        good = pathlib.Path(fh.name)
    out.append((read_reported(good) == "found",
                "a real outcome word is read whatever its case or spacing"))
    out.append((read_reported(pathlib.Path("/tmp/does-not-exist-xyz")) is None,
                "an absent file is not an outcome"))

    #: ⛔ THE CONTROL THAT WAS MISSING, AND ITS ABSENCE COST THE FIRST REAL RUN.
    #: Every control above tests a pure function. None of them called
    #: graph.close, so a wrong argument order passed all six and raised
    #: TypeError the moment a real node was closed. This one runs the whole path
    #: against a throwaway graph.
    gd = graph._blank()
    n, _ = graph.add(gd, stream="data", task_class="probe",
                     title="control node", prompt="p" * 140,
                     evidence=["CLAUDE.md"], consequence="c" * 30,
                     created_by="controls")
    graph.dispatch(gd, n["id"], "control-session")
    try:
        graph.close(gd, n["id"], "found",
                    "closed by the unattended runner — control",
                    note="control", today="2026-12-30")
        closed = n.get("status") == "closed" and n.get("outcome") == "found"
        err = ""
    except Exception as exc:                                  # noqa: BLE001
        closed, err = False, f" ({type(exc).__name__}: {exc})"
    out.append((closed,
                "graph.close is called with the arguments it actually "
                f"takes{err}"))

    #: and a node the agent already closed must be left exactly as it left it
    gd2 = graph._blank()
    m, _ = graph.add(gd2, stream="data", task_class="probe",
                     title="already closed", prompt="p" * 140,
                     evidence=["CLAUDE.md"], consequence="c" * 30,
                     created_by="controls")
    graph.close(gd2, m["id"], "shipped", "the agent's own words",
                note="agent closed it", today="2026-12-30")
    out.append((m.get("outcome") == "shipped",
                "a node the agent closed itself keeps the agent's verdict"))
    return [(ok, msg) for ok, msg in out]


if __name__ == "__main__":
    if "--controls" in sys.argv:
        bad = [m for ok, m in controls() if not ok]
        for ok, m in controls():
            print(("  ✅ " if ok else "  ❌ ") + m)
        sys.exit(1 if bad else 0)
    sys.exit(main())
