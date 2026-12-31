#!/usr/bin/env python3
# TERRITORY: relay
"""GO STATUS — the one command behind Cory's "go".

Cory, 2026-08-30, verbatim: "I need you to setup a workflow where I just have
to send go to you and everything that needs to be captured and done gets
done.. figure this out, be the project manager."

This is the mechanical half of that workflow (the judgment half is
GO-RUNBOOK.md). One run answers, from primary sources, the questions a
session would otherwise spend twenty minutes re-deriving:

  1. CAPTURE HEALTH — the last run of every scheduled workflow that captures
     or publishes something, straight from the Actions API (public repo, no
     token needed). A capture that is red or silent IS the finding.
  2. GATE HEALTH — both ledger gates run locally, verdicts printed.
  3. BOARD FRESHNESS — when the live board last actually published (the last
     lab-bot "Player board: rebuild" commit — "Draft board" before
     2026-08-31, and both are matched), because a green repo with a
     week-old board is not in-season ready.

Exit 0 = everything green. Exit 1 = at least one red thing, each printed
with enough context to act. The output is the agenda; the runbook says who
acts on each line.

Run:  python3 draft/tools/go_status.py          (network: api.github.com only)
"""
import json, math, re, subprocess, sys, urllib.request
from datetime import datetime, timezone

REPO = "cjsimms09/maga-league"

# Every scheduled job that captures data or publishes an artifact, with the
# cadence a healthy one shows. Add a line when a new capture ships — a capture
# missing from this list is invisible to "go", which is how captures die.
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

WATCHED = [
    ("draft-data.yml",            "board build+publish (schedule)"),
    # waiver-reco-cron / lineup-reco-cron are NETLIFY scheduled functions,
    # not workflows — the Actions API cannot see them (asking it returned
    # HTTPError on this tool's own first run). Their health proof is the
    # probe line below, by design (register 287).
    ("reco-cron-probe.yml",       "capture-rail weekly proof (covers the two Netlify reco crons)"),
    # weekly-props-fetch.yml is DISPATCH-ONLY since 09-01 (Cory: no paid
    # props, no Odds API, ever — CLAUDE.md standing ruling). Watching it here
    # read "✅ paid Thursday props fetch" on every sweep, a green line for a
    # capture that is deliberately dead. The live props capture is the free
    # writer (Sleeper Picks + Underdog, Wed/Thu, register 467) and its census.
    ("free-props-writer.yml",     "FREE props → the arm's input file (Sleeper Picks + Underdog; the paid fetch is off by ruling)"),
    ("free-props-census.yml",     "per-market free-source census (Thu)"),
    ("bovada-lines-capture.yml",  "Thu open + Sun close game lines"),
    ("odds-capture.yml",          "Thu/Sun odds snapshots"),
    ("free-odds-probe.yml",       "free-source census Thu (P299)"),
    ("external-adp-capture.yml",  "nightly ADP snapshot"),
    ("ffanalytics-probe.yml",     "nightly multi-source projections"),
    ("weekly-proj-snapshot.yml",  "the 2027-gradeable proj freeze"),
    ("week-brief.yml",            "THIS-WEEK roster fact sheet (the roster rule's target)"),
    ("weekly-snap-counts.yml",    "nflverse snaps (Wed) — the usage arm's input (fallback: Sleeper, tools/snap_crosscheck.py)"),
    ("own-weekly-proj.yml",       "our weekly projection emission (Wed/Thu)"),
    ("own-weekly-grade.yml",      "the Tuesday grader (reads the props file too)"),
    ("weekly-grade.yml",          "Tuesday component grades + tool-vs-random"),
    ("weekly-projection-archive.yml", "the 2027-gradeable weekly archive (Thu)"),
    ("kalshi-capture.yml",        "daily Kalshi ladders"),
    #: ⛔ WHO WATCHES THE WATCHER (A, 2026-12-31, register 599). cron-catchup.yml
    #: re-fires a daily workflow GitHub's scheduler dropped -- measured at ~7% of
    #: days, one in fourteen. Its own cron is dropped by the same scheduler, and
    #: a dropped WATCHER is invisible by construction: everything it protects
    #: keeps looking fine until the day something is actually missed. Listing it
    #: here is the only reason a silent watcher becomes a red line instead of a
    #: discovery months later.
    ("cron-catchup.yml",          "re-fires a daily workflow the scheduler dropped (18:11Z)"),
]


# ── BOARD FRESHNESS, AS A PURE FUNCTION (A, 2026-09-01, register 460) ────────
#
# ⚠️ THIS CHECK HAD NO TEST AT ALL, AND ITS STALE ARM HAS NEVER FIRED. It was
# written into `main()`, which shells out to `git log origin/main` — so there
# was no seam to hand it a stale log through, and the only verdict anyone had
# ever seen it produce was the green one. That is the same hole registers 458
# and 459 closed on the three captures, in the tool whose entire job is to say
# whether the board is stale.
#
# It also carries a defect worth pinning FOREVER rather than remembering:
# `git log --grep` matched the whole commit MESSAGE, body included, so a PROSE
# commit whose body merely quotes "Player board: rebuild" was returned as the
# publish. Caught 2026-08-31 (register 447) only because I happened to have
# written such a commit that same day, which means it gave the right answer BY
# LUCK. Matching the SUBJECT in code is the fix; the known-negative below is
# what keeps it fixed.
#
# Returns (line, days, problem). `problem` is None when the board is fresh, and
# a human-readable reason otherwise — so the caller never re-derives the rule.
SUBJECTS = ("Draft board: rebuild", "Player board: rebuild")
STALE_AFTER_DAYS = 2


def gate_hot_lines(lines):
    """Which lines of a gate tool's output are ACTIONABLE, and the one to
    show inline when space allows only one.

    Register 488, 2026-09-05: the caller used to print `(hot or lines)[-1]`
    — the LAST matching line, alone — as if it were "the" reason a gate
    failed. `register_recheck_check.js` failed on 21 simultaneously-overdue
    rows the same day this was found, and the sweep's own report showed
    exactly ONE of them, picked by nothing more meaningful than sort order.
    The other 20 were invisible to "go"'s own agenda until someone ran the
    tool directly and read the whole thing by hand — which is the exact
    failure this file exists to prevent one layer up (a capture that ran and
    was not looked at). Returns (hot_lines, one_line_to_show) so the caller
    can both print an accurate count and keep a single-line summary.
    """
    hot = [l for l in lines
           if "✗" in l or "OVERDUE" in l or "due 20" in l
           or re.match(r"\s*\d+\s+2\d{3}-\d\d-\d\d\s+and\s+", l)]
    return hot, (hot or lines)[-1].strip()


def board_freshness(log_text, now):
    """The publish commit is the FIRST line of `git log --format=%ci\t%s` whose
    SUBJECT starts with a publish subject — first because git log is
    reverse-chronological, subject because a body is not a publish.

    ⚠️ BOTH SUBJECTS ARE REQUIRED. Cory ruled the rebuild is "the waiver/wire
    pipeline now" on 2026-08-31 and the subject became "Player board: rebuild";
    every publish before that says "Draft board: rebuild" and those are the
    answer until the next run. Matching only the new string would report "no
    publish commit found" on a repo that has simply not rebuilt today.
    """
    hit = next((ln for ln in (log_text or "").splitlines()
                if ln.split("\t", 1)[-1].startswith(SUBJECTS)
                and "\t" in ln), "")
    line = hit.replace("\t", " ").strip() or "no publish commit found"
    if not hit:
        return line, None, "no publish commit found in origin/main's history"
    try:
        parts = line.split(" ")
        pub = datetime.fromisoformat(parts[0] + "T" + parts[1] + parts[2])
    except Exception:
        return line, None, f"board freshness unparseable: {line[:60]}"
    #: TOTAL SECONDS, NOT `.days` — `timedelta.days` TRUNCATES, so a board 47
    #: hours old reported "1 day" and sat one hour short of the alarm for a
    #: whole extra day. Measured in days as a float, compared at the same bar.
    age = (now - pub.astimezone(timezone.utc)).total_seconds() / 86400.0
    #: FLOORED, NOT ROUNDED. `round(1.958, 1)` is 2.0, so a 47-hour-old board
    #: printed "✅ 2.0 day(s) old" against a documented 2-day bar — a reader
    #: would reasonably conclude the alarm was broken. Flooring keeps the
    #: DISPLAYED age at or below the age the DECISION used, so the number and
    #: the verdict can never contradict each other.
    days = math.floor(age * 10) / 10.0
    if age >= STALE_AFTER_DAYS:
        return line, days, f"board is {days} days stale (last publish: {line[:40]})"
    return line, days, None


def last_run(workflow, attempts=2):
    """⚠️ ONE RETRY, ADDED 2026-08-31 (A, register 447), because a transient
    blip was printing a RED agenda item for a healthy job.

    Observed live: this returned `api-error: HTTPError` for `draft-data.yml`
    minutes after that workflow's run finished SUCCESSFULLY; the same URL
    fetched cleanly on the next call. The report was honest — it says
    `api-error`, not `failure`, so it never claimed the capture was broken —
    but it still put a working job on the agenda, and a sweep that cries wolf
    is a sweep people stop reading (registers 388, 417, 422).

    An api-error that SURVIVES the retry is still reported and still red: "I
    could not ask" must never look like "I asked and it is fine" (rule 3e).
    """
    url = f"https://api.github.com/repos/{REPO}/actions/workflows/{workflow}/runs?per_page=1"
    last_err = None
    for _ in range(max(1, attempts)):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                runs = json.load(r).get("workflow_runs", [])
            if not runs:
                return ("never-run", None, None)
            run = runs[0]
            return (run["conclusion"] or run["status"], run["created_at"], run["event"])
        except Exception as e:  # noqa: BLE001 — a health check reports, it does not crash
            last_err = e
    return (f"api-error: {type(last_err).__name__}", None, None)


def _ensure_full_history():
    """The board-freshness walk below is `git log origin/main` with NO commit
    limit, on purpose (see the comment at that call) — but a shallow clone
    (this container's default on a fresh session: ~50 commits) truncates that
    walk SILENTLY, with no error, no shorter list either — `git log` just
    stops where the shallow boundary is. Measured 2026-09-06: a fresh
    container's default depth put the last publish commit outside the
    window and this tool reported "no publish commit found" on a board that
    had in fact published the day before; the same shallow depth also made
    `stranded_work_sweep.py` report 27 false stranded commits. Unshallow once
    per run so the "no commit limit on purpose" comment is actually true
    regardless of what depth the container happened to check out at.
    """
    shallow = subprocess.run(["git", "rev-parse", "--is-shallow-repository"],
                              capture_output=True, text=True).stdout.strip()
    if shallow != "true":
        return
    r = subprocess.run(["git", "fetch", "--unshallow", "origin", "main"],
                        capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        subprocess.run(["git", "fetch", "--depth=5000", "origin", "main"],
                        capture_output=True, text=True, timeout=120)


def main():
    now = datetime.now(timezone.utc)
    print(f"GO STATUS — {now.isoformat(timespec='seconds')}\n")
    red = []
    _ensure_full_history()

    print("── CAPTURE HEALTH ──────────────────────────────────────────")
    for wf, what in WATCHED:
        concl, at, event = last_run(wf)
        age = ""
        if at:
            dt = datetime.fromisoformat(at.replace("Z", "+00:00"))
            age = f"{(now - dt).total_seconds() / 3600:.0f}h ago"
        mark = "✅" if concl == "success" else "🔴"
        if concl != "success":
            red.append(f"{wf}: last run {concl} ({age or 'never'}) — {what}")
        print(f" {mark} {wf:28} {str(concl):18} {age:>9}  {what}")

    print("\n── GATE HEALTH ─────────────────────────────────────────────")
    for tool in ("draft/tools/prediction_ledger_check.js",
                 "draft/tools/register_recheck_check.js"):
        p = subprocess.run(["node", tool], capture_output=True, text=True)
        ok = p.returncode == 0
        # prediction_ledger_check prints failures to STDERR — reading stdout
        # alone printed "(no output)" beside a red gate, an alarm with no
        # information (caught by the first GO sweep, commit a2e5f3d2).
        combined = (p.stdout + "\n" + p.stderr).strip()
        lines = combined.splitlines() or ["(no output)"]
        hot, tail = gate_hot_lines(lines)
        count_note = f" [{len(hot)} actionable line(s)]" if len(hot) > 1 else ""
        print(f" {'✅' if ok else '🔴'} {tool.split('/')[-1]:30} {tail[:90]}{count_note}")
        if not ok:
            if len(hot) > 1:
                red.append(f"{tool}: exit {p.returncode} — {len(hot)} rows need action, "
                            f"e.g. {tail[:100]} (run the tool directly for the full list)")
            else:
                red.append(f"{tool}: exit {p.returncode} — {tail[:120]}")

    # ── WHICH OVERDUE PREDICTIONS ARE ACTUALLY WORKABLE ─────────────────────
    # ⚠️ THE GATE ABOVE PRINTS A COUNT; A COUNT IS NOT AN AGENDA. On 2026-12-24
    # `prediction_ledger_check` was red with 96 overdue rows and had been for
    # weeks, and the sweep's own line said "96 rows need action ... run the tool
    # directly for the full list" — which is a wall, not a task. The loop then
    # went 44 days without a new prediction with that red showing every day.
    # P375 measured what an alarm that cannot be cleared becomes: wallpaper, in
    # five days. So the sweep now says WHICH of them somebody can finish today.
    print("\n── OVERDUE PREDICTIONS: WHAT IS WORKABLE TODAY ──────────────")
    tri = subprocess.run([sys.executable, "draft/tools/ledger_triage.py", "--json"],
                         capture_output=True, text=True)
    try:
        td = json.loads(tri.stdout)
    except (ValueError, json.JSONDecodeError):
        td = None
    if not td or not td.get("controls_passed"):
        print("   ⚠️  ledger_triage did not report (controls failed or no output) — "
              "run draft/tools/ledger_triage.py")
    else:
        items = td["items"]
        ready = [i for i in items if i["category"] == "GRADEABLE NOW"]
        blocked = [i for i in items if i["category"] == "CITATION DOES NOT RESOLVE"]
        noev = [i for i in items if i["category"] == "NO EVIDENCE NAMED"]
        bad = [i for i in items if i["category"] == "UNREADABLE DATE"]
        print(f"   {len(ready)} gradeable now · {len(blocked)} citation does not "
              f"resolve · {len(noev)} name no artifact · {len(bad)} unreadable date")
        for i in ready[:5]:
            print(f"   → {i['pid']:<6}{i['days_overdue']:>4}d  "
                  f"{i['owner'][:20]:<20} {', '.join(i['found'][:2])[:52]}")
        if ready:
            red.append(
                f"prediction ledger: {len(ready)} overdue row(s) are GRADEABLE "
                f"TODAY (evidence on disk), oldest {ready[0]['days_overdue']}d — "
                f"start with {', '.join(i['pid'] for i in ready[:3])} "
                "(draft/tools/ledger_triage.py)")
        for pid, folds in (td.get("blind_fold_holders") or {}).items():
            hit = [i for i in items if i["pid"] == pid]
            if hit:
                red.append(
                    f"{pid} is {hit[0]['days_overdue']}d overdue and HOLDS A BLIND "
                    f"FOLD ({'; '.join(folds)}) — that evidence is refused at "
                    "every harness door until it grades (register 472)")

    # ── WEEKLY CAPTURE COVERAGE ─────────────────────────────────────────────
    # ⚠️ THIS WATCHES ARTIFACTS, AND THE CAPTURE-HEALTH BLOCK ABOVE WATCHES JOBS.
    # They are not the same question and the difference cost four weeks of the
    # Sleeper comparator: both 2027-gradeable captures went red on EVERY run for
    # seven weeks, the sweep faithfully printed "last run failure" every day,
    # and nobody could tell from that line whether a WEEK had been lost — which
    # is the only thing that cannot be undone. A job can go green and bank
    # nothing; a job can go red having already banked. Only the file settles it.
    print("\n── WEEKLY CAPTURE COVERAGE (artifacts, not jobs) ────────────")
    cap = subprocess.run([sys.executable, "draft/tools/weekly_capture_audit.py"],
                         capture_output=True, text=True)
    cap_lines = (cap.stdout + "\n" + cap.stderr).strip().splitlines()
    for ln in cap_lines:
        t = ln.strip()
        if t.startswith(("🔴", "✅", "⚠️")) or t.startswith("MISSING") or "weeks with football" in t:
            print("   " + t[:110])
    if cap.returncode != 0:
        miss = [l.strip() for l in cap_lines if l.strip().startswith("MISSING")]
        red.append("weekly capture coverage: "
                   + (f"{len(miss)} capture(s) missing a PLAYED week — "
                      "unbackfillable evidence, run "
                      "draft/tools/weekly_capture_audit.py"
                      if miss else "audit exited nonzero"))

    # ── FROZEN SERIES ───────────────────────────────────────────────────────
    # ⚠️ A THIRD QUESTION, AND THE ONE NOTHING COULD ANSWER. The capture-health
    # block watches JOBS, the coverage block watches ARTIFACTS, and both read a
    # frozen feed as perfectly healthy: the file is present, it gains a row a
    # day, the newest row parses, the counts are stable. Measured 2026-10-07,
    # FantasyPros' ADP payload was BYTE-IDENTICAL for 28 consecutive days —
    # since 2026-09-08, two days before week 1 — and every instrument in the
    # repo said green. Stability was the symptom.
    print("\n── FROZEN SERIES (is each daily capture still MOVING) ───────")
    fz = subprocess.run([sys.executable, "draft/tools/frozen_series_check.py"],
                        capture_output=True, text=True)
    fz_lines = (fz.stdout + "\n" + fz.stderr).strip().splitlines()
    for ln in fz_lines:
        t = ln.strip()
        if t.startswith(("🔴", "✅", "⏹", "⚠️")) or t.startswith(("IDENTICAL", "STOPPED")):
            print("   " + t[:112])
    if fz.returncode != 0:
        frozen = [l.strip() for l in fz_lines if l.strip().startswith("IDENTICAL")]
        red.append("frozen series: "
                   + (f"{len(frozen)} source(s) re-recording identical content "
                      "— present and parsing and carrying no new information, "
                      "run draft/tools/frozen_series_check.py"
                      if frozen else "frozen-series check exited nonzero"))

    # ── SCHEDULE ────────────────────────────────────────────────────────────
    # The committed schedule is captured once; flexed and TBD games go stale.
    print("\n── SCHEDULE (committed kickoffs vs nflverse) ─────────────────")
    sc = subprocess.run([sys.executable, "draft/tools/schedule_crosscheck.py"],
                        capture_output=True, text=True)
    for ln in (sc.stdout + sc.stderr).strip().splitlines():
        print("   " + ln[:112])
    if sc.returncode == 1:
        red.append("schedule: committed kickoffs are wrong for upcoming games "
                   "(python3 draft/tools/schedule_crosscheck.py)")
    elif sc.returncode != 0:
        red.append("schedule: could not cross-check kickoffs — not a clean result")

    print("\n── BOARD FRESHNESS ─────────────────────────────────────────")
    # ⚠️ TWO SUBJECTS, BOTH REQUIRED (A, 2026-08-31, register 447 — touching the
    # relay's file because it is the same edit as the rename, and leaving it
    # would blind this check the moment the rename landed).
    #
    # Cory ruled the rebuild is "the waiver/wire pipeline now, stop calling it
    # the draft board", so draft-data.yml's commit subject became "Player
    # board: rebuild". Every publish BEFORE 2026-08-31 says "Draft board:
    # rebuild" and those are the answer until the next run, so matching only
    # the new string would report "no publish commit found" on a fresh repo.
    #
    # ⚠️⚠️ AND `git log --grep` WAS THE WRONG INSTRUMENT ALL ALONG — it matches the whole
    # commit MESSAGE, body included. Caught 2026-08-31 by the control for the
    # change above: the query returned *"Register 433 closed: the board
    # published — first green rebuild since 08-26"*, a PROSE commit of mine
    # whose body quotes the publish subject. It gave the right freshness by
    # luck, because I happened to write it the same day.
    #
    # So this check could report a stale board as fresh any time somebody
    # merely WROTE ABOUT a rebuild — which is the exact shape of a probe that
    # greens for the wrong reason. Match the SUBJECT, in code, where the
    # comparison is exact.
    #: No commit limit on purpose: this repo commits fast enough that a window
    #: of "the last N" could miss a publish from this morning and report a
    #: fresh board as missing — a guard that fires on ordinary work is a guard
    #: somebody deletes (registers 388, 417, 422).
    log = subprocess.run(["git", "log", "--format=%ci\t%s", "origin/main"],
                         capture_output=True, text=True).stdout
    line, days, problem = board_freshness(log, now)
    print(f"   last published board: {line[:100]}")
    if problem:
        red.append(problem)
        print(f"   🔴 {problem}")
    else:
        print(f"   ✅ {days} day(s) old")

    print("\n── SOURCE REGISTRY ─────────────────────────────────────────")
    # FUTURE-PROOF-2027 §6: every data class names a primary and a fallback.
    # Advisory, not red: a class whose primary is failing is already red above
    # by workflow; this line is the "and there is no fallback" fact, which is
    # what turns a bad night into a dark arm.
    try:
        reg = json.load(open(ROOT / "draft" / "data" / "source_registry.json"))
        gaps = []
        for c in reg["classes"]:
            fb = (c["fallback"].get("source") or "").upper()
            nofb = fb.startswith("NONE")
            uncaptured = "none" in (c["primary"].get("workflow") or "").lower()
            mark = "⚠" if (nofb or uncaptured) else "✅"
            note = "NOT CAPTURED" if uncaptured else ("no fallback" if nofb else "fallback: " + (c["fallback"].get("source") or "")[:40])
            print(f" {mark} {c['class']:26} {note}")
            if uncaptured or nofb:
                gaps.append(c["class"])
        if gaps:
            print(f"   ⚠ {len(gaps)} class(es) with a single door or none — C's registry rows, not tonight's red list")
    except Exception as e:  # noqa: BLE001
        print(f" 🔴 registry unreadable: {type(e).__name__}: {e}")
        red.append(f"source_registry.json unreadable — {e}")

    # ── STRANDED WORK ───────────────────────────────────────────
    # Finished, CI-green work that is on no branch and not on main. ROUTES
    # cannot show this: it lists what a lane WROTE DOWN, and an unrouted
    # commit looks exactly like an idle lane. Five real pieces were found
    # stranded on 2026-09-05, one of them three days old and owner-facing.
    # A sweep that CANNOT RUN (no network) says so — it never reports clean.
    print("\n── STRANDED WORK ───────────────────────────────────────────")
    try:
        sw = subprocess.run([sys.executable, str(ROOT / "draft" / "tools" / "stranded_work_sweep.py"), "--json"],
                            capture_output=True, text=True, timeout=600)
        if sw.returncode == 2 or not sw.stdout.strip():
            print("   ⚠ could not sweep (API unreachable) — NOT a clean result, no claim made")
        else:
            d = json.loads(sw.stdout)
            n = len(d["stranded_work"])
            print(f"   {d['commits_tested']} CI-tested commits · {d['on_main']} on main · "
                  f"{d['on_a_live_branch']} on a live branch · {len(d['resolved'])} recovered/superseded")
            if n:
                print(f" 🔴 {n} commit(s) of finished work are on NO branch and not on main:")
                for r in d["stranded_work"][:6]:
                    print(f"     {r['sha'][:10]}  {r['when']}  {r['title'][:70]}")
                red.append(f"{n} stranded commit(s) — finished work nobody can use "
                           f"(python3 draft/tools/stranded_work_sweep.py)")
            else:
                print("   ✅ nothing stranded — every tested commit is on main or on a branch someone holds")
    except Exception as e:  # noqa: BLE001
        print(f"   ⚠ sweep did not complete ({type(e).__name__}) — NOT a clean result")

    # ── DOES THE GATE GRADE THE ARTIFACT THAT ACTUALLY SHIPS? ────────────
    # Registers 593-596. A workflow can validate one artifact and publish a
    # different one: gate, then a step that rewrites what the gate just graded,
    # then the commit. draft-data.yml carried it for months behind a step
    # literally named "nothing untested is published", and
    # fp-expert-ranks-capture.yml carried it on a file the war room fetches.
    # Both are fixed; this is here so the THIRD one is found by the sweep
    # instead of by somebody measuring a published board months later.
    #
    # Report-only on purpose (see the tool's own header): the shape is detected
    # heuristically, the first attempt at detecting it got the known case wrong
    # twice, and a flaky red is how CI came to sit unread for three months.
    #: ⭐ IS THE LOOP ACTUALLY EXPERIMENTING? (register 611, Cory 2026-12-31:
    #: "is loop also working on testing projections and looking for edge? that
    #: is almost more important"). The answer that day was no — `study` had 4
    #: nodes ready and 0 ever closed — and the failure had been NAMED on the
    #: loop's first day in register 571 ("cheap work starved the experiments to
    #: zero"). A fix was applied to the cap and nothing verified it worked, so
    #: the same starvation returned through the sort key and the row naming it
    #: sat unread. This section exists so the next recurrence is on the agenda
    #: instead of waiting for Cory to ask.
    print("\n── IS THE LOOP EXPERIMENTING, OR ONLY BUSY? ─────────────────")
    starve = subprocess.run([sys.executable, "draft/agents/starvation.py", "--json"],
                            capture_output=True, text=True)
    try:
        sm = json.loads(starve.stdout)
    except (ValueError, json.JSONDecodeError):
        sm = None
    if sm is None:
        print("   \u26a0\ufe0f  starvation did not report — run it directly")
        red.append("the loop's own experiment check did not report "
                   "(draft/agents/starvation.py) — a silent watcher is "
                   "indistinguishable from a healthy loop")
    else:
        for s, r in sorted(sm.get("streams", {}).items()):
            print(f"   {s:<11} ready {r['ready']:>2}  closed {r['closed']:>2}  "
                  f"produced {r['useful']:>2}  last {r['last_closed'] or 'never'}")
        for x in sm.get("starved", []):
            print(f"   \U0001f534 {x['stream']}: {x['why']}")
            red.append(f"the `{x['stream']}` stream is starved — {x['why']}; the "
                       "loop is not doing the first thing Cory asked it for")
        for x in sm.get("noted", []):
            print(f"   (noted) {x['stream']}: {x['why']}")

    print("\n── PUBLISH GATES: IS THE GRADED ARTIFACT THE SHIPPED ONE? ───")
    sweep = subprocess.run([sys.executable, "draft/tools/publish_gate_sweep.py", "--json"],
                           capture_output=True, text=True)
    try:
        hits = json.loads(sweep.stdout)
    except (ValueError, json.JSONDecodeError):
        hits = None
    if hits is None:
        print("   \u26a0\ufe0f  publish_gate_sweep did not report — run it directly")
    else:
        bad = [h for h in hits if not h.get("known_ok")]
        print(f"   {len(hits)} workflow(s) match the gate/rewrite/commit shape, "
              f"{len(bad)} without a recorded reason")
        for h in bad:
            print(f"   \U0001f534 {h.get('workflow')} [{h.get('job')}]: gate "
                  f"{h.get('gate')!r} then {h.get('mutation')!r} then "
                  f"{h.get('commit')!r}")
            red.append(f"{h.get('workflow')} validates one artifact and publishes "
                       f"another (publish_gate_sweep) — add a gate after the last "
                       f"rewrite, or record why it is safe")
        if not bad:
            print("   \u2705 every match has a recorded reason")

    print("\n── VERDICT ─────────────────────────────────────────────────")
    if red:
        print(f" 🔴 {len(red)} item(s) need action — this list IS the agenda:")
        for r in red:
            print(f"   • {r}")
        return 1
    print(" ✅ everything green — captures running, gates passing, board fresh.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
