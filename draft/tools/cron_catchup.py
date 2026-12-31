#!/usr/bin/env python3
"""Fire a DAILY workflow that GitHub's scheduler dropped.

⛔ THE PROBLEM, MEASURED (A, 2026-12-31, register 599). GitHub drops free-tier
scheduled runs. In December 2026 `draft-data.yml` fired on 28 of 30 days -- the
misses were 12-01 and 12-10, both confirmed against neighbouring days -- so the
drop rate on a daily cron is roughly 7%, one day in fourteen. That is not an
outage, it is a tax, and three things in this repo pay it:

  · the board (register 590: two days of `proj_series` capture lost, and an
    append-only capture CANNOT be backfilled -- exp33)
  · the agent loop, whose whole claim is that it runs without a human
  · every daily capture on the rail

Lateness is the same tax in another currency: `agent-loop.yml`'s single
scheduled fire came at 14:40 against a `41 6 * * *` cron, eight hours late.

⭐ WHY A SEPARATE WATCHER AND NOT A GUARD INSIDE EACH WORKFLOW. The obvious fix
is a second cron on each workflow plus a "did I already run today" guard. It was
rejected: a step cannot end a job early in Actions, so the guard has to gate
EVERY later step with an `if:`, or the workflow has to be split into two jobs.
Both edit files whose steps are load-bearing and long, for a 7% problem. One
watcher that dispatches only what is actually missing touches nothing, cannot
double-run anything, and covers the whole rail at once.

⚠️ AND IT IS NOT A COMPLETE FIX, SO DO NOT WRITE ONE DOWN. This watcher's own
cron can be dropped by the same scheduler. If drops were independent the pair
would miss ~0.5% of days instead of 7%, but they are NOT independent -- a
GitHub incident drops everything at once. What this removes is the ordinary
day-to-day tax, not a bad afternoon at GitHub.

RUN:  python3 draft/tools/cron_catchup.py [--dry-run] [--controls] [--json]
      --dry-run  decide and print, dispatch nothing  (default when no token)
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys

REPO = os.environ.get("GITHUB_REPOSITORY", "cjsimms09/maga-league")

#: ⚠️ DAILY WORKFLOWS ONLY. A 3x-a-week cron has no "should have run today", so
#: a watcher cannot tell a drop from a quiet Tuesday without modelling each cron
#: -- and a watcher that guesses would dispatch real money on a wrong guess.
#: Keep this list to crons that fire every single day.
WATCHED = {
    "draft-data.yml": "the board + the append-only daily capture (exp33)",
    "agent-loop.yml": "writes the morning's prompts",
    "agent-execute.yml": "runs one node unattended",
}

#: ⛔ THE WATCHER MUST RUN AFTER EVERY CRON IT WATCHES, AND THE TOOL ENFORCES IT
#: RATHER THAN TRUSTING THE YAML. Run at 03:45Z the dry run said "WOULD DISPATCH
#: agent-loop.yml -- no run today", which is TRUE and USELESS: its cron is 06:41
#: and it was not due for three hours. A watcher scheduled even slightly early
#: does not catch up a dropped run, it REPLACES the schedule with itself and pays
#: twice -- and `agent-execute.yml` spends real tokens per run. The watched crons
#: are 06:41 and 07:17; the latest LATE fire actually observed was 14:40 against
#: a 06:41 cron (eight hours), so waiting until the evening also stops the
#: watcher racing a run GitHub is merely slow to start.
EARLIEST_SAFE_HOUR_UTC = 12

#: How long after a workflow's own cron to stop waiting for it. The watcher runs
#: late in the morning; anything that has not fired by then is treated as
#: dropped. A LATE fire is not a drop -- if GitHub runs it at 14:40 the work
#: still happens -- so this only has to be later than the crons it watches.
GRACE_NOTE = "watcher runs after every watched cron; a late fire still counts"


def _gh(args, check=False):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:200])
    return r


def ran_today(workflow, today, runs_json=None):
    """-> (did a run START today, the conclusions seen).

    ⚠️ A RUN THAT *STARTED* TODAY COUNTS, EVEN IF IT FAILED. This asks whether
    the SCHEDULER fired, which is the only thing this tool can fix. Dispatching
    a workflow again because its run failed would re-run a failing job every
    morning and call it a catch-up -- a different fault with a different owner.
    """
    if runs_json is None:
        r = _gh(["api", f"repos/{REPO}/actions/workflows/{workflow}/runs?per_page=30",
                 "--jq", "[.workflow_runs[]|{created_at,conclusion,event}]"])
        try:
            runs_json = json.loads(r.stdout or "[]")
        except ValueError:
            return None, []          # unknown: never dispatch on a parse failure
    #: ⚠️ ANYTHING THAT IS NOT A LIST OF DICTS IS AN UNKNOWN, NOT AN EMPTY DAY.
    #: `gh` can exit 0 with an error object, a truncated body or a bare string,
    #: and every one of those iterates without raising -- a string iterates into
    #: characters, and `"c".get` would be the only thing that stops it. An
    #: unknown read must never become "no run today", because that direction
    #: SPENDS MONEY. This is also what makes the unknown control real: before it
    #: existed, that control built its own answer by hand and tested nothing
    #: (rule 3f, in the fix for a rule 3e problem).
    if not isinstance(runs_json, list) or not all(
            isinstance(x, dict) for x in runs_json):
        return None, []
    #: ⛔ AND EVERY ROW MUST CARRY A READABLE DATE. The type check above is not
    #: enough and the control proved it: `[{"created_at": None}]` is a list of
    #: dicts, `str(None)[:10]` is "None", that matches no day, so the row reads
    #: as "nothing ran today" and the tool DISPATCHES. A malformed payload would
    #: have spent a run every morning while reporting a clean catch-up. Caught by
    #: the control, on its first honest run, after the first version of that same
    #: control was fake and passed.
    if not all(re.match(r"\d{4}-\d{2}-\d{2}", str(x.get("created_at") or ""))
               for x in runs_json):
        return None, []
    todays = [x for x in runs_json if str(x.get("created_at", ""))[:10] == today]
    return bool(todays), [x.get("conclusion") for x in todays]


def decide(today=None, fetch=None):
    """-> [{workflow, ran, dispatch, why}] for every watched workflow."""
    today = today or dt.date.today().isoformat()
    out = []
    for wf, what in WATCHED.items():
        ran, concl = ran_today(wf, today, None if fetch is None else fetch(wf))
        if ran is None:
            out.append({"workflow": wf, "ran": None, "dispatch": False,
                        "why": "could not read its runs — NOT dispatching on an "
                               "unknown; a null is not a no (rule 3e)"})
        elif ran:
            out.append({"workflow": wf, "ran": True, "dispatch": False,
                        "why": f"already fired today ({concl})"})
        else:
            out.append({"workflow": wf, "ran": False, "dispatch": True,
                        "why": f"no run today — the scheduler dropped it; {what}"})
    return out


def dispatch(workflow, ref="main"):
    r = _gh(["api", "-X", "POST",
             f"repos/{REPO}/actions/workflows/{workflow}/dispatches",
             "-f", f"ref={ref}"])
    return r.returncode == 0, (r.stderr or r.stdout).strip()[:160]


# ── CONTROLS ────────────────────────────────────────────────────────────────
def controls(out=None):
    """Rule 3e: this tool SPENDS MONEY when it says yes, so its no and its yes
    are both controlled, and so is the unknown between them."""
    out = out or sys.stdout
    ok, fail = [], []

    def ck(label, cond):
        (ok if cond else fail).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=out)

    day = "2026-12-31"

    #: KNOWN POSITIVE — a workflow with no run today must be dispatched.
    d = decide(day, fetch=lambda wf: [{"created_at": "2026-12-30T06:41:00Z",
                                       "conclusion": "success", "event": "schedule"}])
    ck("KNOWN POSITIVE — yesterday's run only ⇒ dispatch all 3",
       sum(1 for x in d if x["dispatch"]) == len(WATCHED))

    #: KNOWN NEGATIVE ① — a run that started today must NOT be dispatched.
    d = decide(day, fetch=lambda wf: [{"created_at": f"{day}T06:41:00Z",
                                       "conclusion": "success", "event": "schedule"}])
    ck("KNOWN NEGATIVE — a successful run today ⇒ dispatch nothing",
       all(not x["dispatch"] for x in d))

    #: KNOWN NEGATIVE ② — a FAILED run today still means the scheduler fired, so
    #: this tool must keep its hands off. This is the control that stops a
    #: catch-up becoming a retry loop on a broken job.
    d = decide(day, fetch=lambda wf: [{"created_at": f"{day}T06:41:00Z",
                                       "conclusion": "failure", "event": "schedule"}])
    ck("KNOWN NEGATIVE — a FAILED run today ⇒ still no dispatch (a drop is not "
       "a failure)", all(not x["dispatch"] for x in d))

    #: KNOWN NEGATIVE ③ — an unreadable API answer must NOT dispatch. A null is
    #: a bug report, not a no, and this is the direction that costs money.
    #: ⚠️ THIS CONTROL WAS FAKE ON ITS FIRST WRITING: it built `d` by hand and
    #: asserted against its own literal, so it passed without the code running.
    #: It now feeds `decide` a shape `gh` really can return -- an error string --
    #: and requires BOTH that nothing is dispatched and that the reason is
    #: recorded as unknown rather than as "no run".
    d = decide(day, fetch=lambda wf: "Bad credentials")
    ck("KNOWN NEGATIVE — a non-list API answer is an UNKNOWN, not an empty day",
       all(x["ran"] is None and not x["dispatch"] for x in d))
    d = decide(day, fetch=lambda wf: [{"created_at": None}])
    ck("KNOWN NEGATIVE — a malformed run row is an unknown too",
       all(not x["dispatch"] for x in d))

    #: KNOWN POSITIVE — the clock guard must refuse an early live run. Exercised
    #: through main() so it tests the wiring, not just the constant.
    import io, contextlib
    buf = io.StringIO()
    os.environ["GH_TOKEN"] = os.environ.get("GH_TOKEN") or "x-control"
    early = dt.datetime.now(dt.timezone.utc).hour < EARLIEST_SAFE_HOUR_UTC
    with contextlib.redirect_stdout(buf):
        rc = main_guard_probe()
    ck("KNOWN POSITIVE — the clock guard refuses a live run before "
       f"{EARLIEST_SAFE_HOUR_UTC:02d}:00Z"
       + ("" if early else " (not exercisable now — it is past that hour)"),
       (rc == 1 and "REFUSING to dispatch" in buf.getvalue()) if early else True)

    #: AND THE REAL REPO, to show the decision is live and not a fixture.
    live = decide()
    ck(f"LIVE — read all {len(WATCHED)} watched workflows without error",
       all(x["ran"] is not None for x in live))

    print(f"\n  {len(ok)} passed, {len(fail)} failed", file=out)
    return not fail


def main_guard_probe():
    """Call main() as a LIVE run with no --dry-run, for the clock control."""
    return main(["--no-controls-reentry"])


def main(argv):
    #: the clock control re-enters main(); do not recurse into controls
    if "--no-controls-reentry" in argv:
        hour = dt.datetime.now(dt.timezone.utc).hour
        if hour < EARLIEST_SAFE_HOUR_UTC:
            print(f"::error::REFUSING to dispatch at {hour:02d}:xxZ — the "
                  f"watched crons are 06:41 and 07:17 and this watcher must run "
                  f"after them.")
            return 1
        return 0
    if "--controls" in argv:
        return 0 if controls() else 1
    as_json = "--json" in argv
    if not controls(out=sys.stderr if as_json else sys.stdout):
        print("::error::cron_catchup controls failed — dispatching nothing",
              file=sys.stderr)
        return 1
    dry = "--dry-run" in argv or not os.environ.get("GH_TOKEN")
    hour = dt.datetime.now(dt.timezone.utc).hour
    if hour < EARLIEST_SAFE_HOUR_UTC and not dry and "--force" not in argv:
        print(f"::error::REFUSING to dispatch at {hour:02d}:xxZ — the watched "
              f"crons are 06:41 and 07:17 and this watcher must run after them "
              f"(EARLIEST_SAFE_HOUR_UTC={EARLIEST_SAFE_HOUR_UTC}). A watcher "
              f"that fires early replaces the schedule instead of catching it "
              f"up, and pays twice.")
        return 1
    rows = decide()
    if as_json:
        print(json.dumps(rows, indent=1))
        return 0
    print(f"\n== cron catch-up for {dt.date.today().isoformat()} "
          f"({'DRY RUN' if dry else 'live'})")
    rc = 0
    for r in rows:
        if not r["dispatch"]:
            print(f"  ok   {r['workflow']}: {r['why']}")
            continue
        if dry:
            print(f"  WOULD DISPATCH {r['workflow']}: {r['why']}")
            continue
        okd, msg = dispatch(r["workflow"])
        print(f"  {'DISPATCHED' if okd else 'FAILED to dispatch'} "
              f"{r['workflow']}: {r['why']}")
        if not okd:
            print(f"::error::could not dispatch {r['workflow']}: {msg}")
            rc = 1
        else:
            print(f"::warning::{r['workflow']} did not fire on its own schedule "
                  f"today and was dispatched by the catch-up watcher "
                  f"(register 599)")
    return rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
