"""The catch-up watcher must stay later than every cron it watches.

⛔ THE INVARIANT THIS PROTECTS (register 599). `cron_catchup.py` dispatches a
daily workflow that GitHub's scheduler dropped. It is only a catch-up if it runs
AFTER the crons it watches; run earlier, it dispatches work that was never due
and so REPLACES the schedule with itself, paying twice — and `agent-execute.yml`
spends real tokens per run. The tool refuses to dispatch before
`EARLIEST_SAFE_HOUR_UTC`, but a later edit could move the workflow's cron into
the refusal window, and then the watcher would simply fail every evening while
looking scheduled. These tests tie the two numbers together so that edit reds.
"""

from __future__ import annotations

#: ⚠️ I SHIPPED THIS FILE WITHOUT A GATE SCOPE and the full suite caught it,
#: not me. The declaration is required so that a red here is TRIAGED instead of
#: quietly withholding the board — register 55, a suite failure is not a board
#: failure — which is exactly the failure the missing line invites.
GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "workflow scheduling, not artifact contents: it reads cron expressions and "
    "permissions out of .github/workflows and runs the watcher's own controls. "
    "It touches no board artifact and nothing it can say makes a player row "
    "wrong — a red here means the catch-up watcher is mistimed, never that the "
    "board is."
)

import pathlib
import re
import sys

import pytest

yaml = pytest.importorskip("yaml")

ROOT = pathlib.Path(__file__).resolve().parents[2]
WF = ROOT / ".github" / "workflows" / "cron-catchup.yml"
sys.path.insert(0, str(ROOT / "draft" / "tools"))
import cron_catchup as CC  # noqa: E402


def _doc():
    return yaml.safe_load(WF.read_text())


def _crons(doc):
    #: PyYAML parses a bare `on:` key as the boolean True, which is why this is
    #: `doc[True]` and not `doc["on"]`. Both are checked so the test survives a
    #: quoting change in the workflow.
    on = doc.get("on", doc.get(True)) or {}
    return [c["cron"] for c in (on.get("schedule") or [])]


def test_the_watcher_runs_after_every_cron_it_watches():
    hours = [int(c.split()[1]) for c in _crons(_doc())]
    assert hours, "the watcher has no schedule — it would only ever run by hand"
    assert min(hours) >= CC.EARLIEST_SAFE_HOUR_UTC, (
        f"cron-catchup.yml fires at {min(hours):02d}:00Z but cron_catchup.py "
        f"refuses to dispatch before {CC.EARLIEST_SAFE_HOUR_UTC:02d}:00Z, so "
        "every run would fail. Either move the cron later or lower the "
        "threshold — and lowering it is only correct if the WATCHED crons moved "
        "earlier too.")


def test_the_threshold_is_later_than_the_watched_workflows_own_crons():
    """The threshold is not a magic number: derive the real crons and compare."""
    latest = 0
    for wf in CC.WATCHED:
        p = ROOT / ".github" / "workflows" / wf
        if not p.exists():                      # a watched workflow was renamed
            pytest.fail(f"cron_catchup watches {wf}, which does not exist")
        for c in _crons(yaml.safe_load(p.read_text())):
            fields = c.split()
            #: only DAILY crons constrain the watcher; a weekly one does not
            if fields[2:] == ["*", "*", "*"]:
                latest = max(latest, int(fields[1]))
    assert CC.EARLIEST_SAFE_HOUR_UTC > latest, (
        f"the watched daily crons run as late as {latest:02d}:00Z but the "
        f"watcher may dispatch from {CC.EARLIEST_SAFE_HOUR_UTC:02d}:00Z — it "
        "could fire before a watched workflow was even due.")


def test_the_watcher_cannot_write_to_the_repo():
    """A watcher that commits can conflict with the jobs it is nudging."""
    perms = _doc().get("permissions") or {}
    assert perms.get("contents") == "read", (
        "cron-catchup.yml should not hold contents: write — it nudges other "
        f"workflows and writes nothing itself (got {perms.get('contents')!r})")
    assert perms.get("actions") == "write", (
        "it needs actions: write to dispatch a workflow at all")


def test_every_watched_workflow_accepts_a_dispatch():
    """⚠️ RULE 3e, POINTED AT THE FIX ITSELF: dispatching a workflow that has no
    `workflow_dispatch` trigger fails with a 422, and the catch-up would report
    a clean decision followed by an error nobody reads."""
    for wf in CC.WATCHED:
        on = yaml.safe_load((ROOT / ".github" / "workflows" / wf).read_text())
        on = on.get("on", on.get(True)) or {}
        assert "workflow_dispatch" in on, (
            f"cron_catchup watches {wf} but it has no workflow_dispatch "
            "trigger, so it cannot be caught up at all")


def test_the_tools_own_controls_pass():
    """The tool spends money when it says yes, so its controls gate the build."""
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = CC.controls()
    assert ok, f"cron_catchup controls failed:\n{buf.getvalue()}"


def test_an_unknown_api_answer_never_dispatches():
    """The direction that costs money, asserted directly.

    This is the case that was WRONG on first writing: a list of dicts with a
    null `created_at` matched no day, read as "nothing ran today", and
    dispatched. Kept as a test, not just a control, so it cannot regress
    silently.
    """
    for bad in ("Bad credentials", [{"created_at": None}], [{"created_at": ""}],
                {"message": "Not Found"}, [["not", "a", "dict"]]):
        rows = CC.decide("2026-12-31", fetch=lambda wf, b=bad: b)
        assert all(not r["dispatch"] for r in rows), (
            f"a malformed API answer {bad!r} was read as 'no run today' and "
            "would have dispatched")
        assert all(r["ran"] is None for r in rows)


def test_a_failed_run_today_is_not_a_dropped_run():
    """A catch-up must not become a retry loop on a broken job."""
    rows = CC.decide("2026-12-31", fetch=lambda wf: [
        {"created_at": "2026-12-31T06:41:00Z", "conclusion": "failure",
         "event": "schedule"}])
    assert all(not r["dispatch"] for r in rows)


def test_the_workflow_actually_invokes_the_tool():
    """⚠️ The 'installed inert' failure, twice in one night elsewhere: a guard
    that is written but never called."""
    body = WF.read_text()
    assert re.search(r"python3?\s+draft/tools/cron_catchup\.py", body), (
        "cron-catchup.yml does not invoke cron_catchup.py")
