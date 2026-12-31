"""A live row that says something does not exist, when it does.

⛔ WHAT THIS GUARDS (register 621, from 615's follow-up ①). On 2026-12-31 I read
register 289's bolded headline — *"THE KEEPER CHOICE IS GRADED NOWHERE"* — and
overwrote the 412-line grader it was about. **289's status cell says
`✅ CLOSED — BUILT 08-24` and its action cell names the exact file.** The register
was never stale; I read one sentence and skipped three cells.

⚠️⚠️ THE TOOL'S FIRST `status_of()` HAD THE SAME BUG AND AGREED WITH MY FALSE
PREMISE. It scanned every cell for a vocabulary word, so a CLOSED row whose body
contains the word "open" read as live, and it reported 289 as OPEN. That is
register 469 exactly (the stale-row sweep read prose instead of the status cell).
Reading the STATUS CELL cut live absence rows from 153 to 87 — 66 of them were
closed rows. **The column test below is the one that matters.**
"""

from __future__ import annotations

#: a red here means a REGISTER ROW is mis-read — never that a player row is
#: wrong. This tool reads markdown and writes nothing.
GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "audits DEFECT-REGISTER.md for live rows asserting an absence that is no "
    "longer true; it reads markdown and writes nothing the board consumes. A "
    "red here means a register row is mis-read, never that a player row or a "
    "projection is wrong."
)

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agents import absence_audit as A  # noqa: E402

#: the real register's columns: id | body | owner | status | action
ROW = "| {id} | {body} | **A** | {status} | next |"


def test_controls_pass():
    ok, _ = A.controls(out=open("/dev/null", "w"))
    assert ok


def test_a_closed_row_is_never_audited_however_its_body_reads():
    """THE BUG. A CLOSED row whose body contains "open" must not read as live.

    This is why the tool reported 289 as OPEN and agreed with the premise that
    cost a 412-line instrument.
    """
    body = ("**THE THING IS GRADED NOWHERE** — it is still an open question and "
            "`draft/agents/absence_audit.py` has never been built")
    closed = ROW.format(id=901, body=body, status="✅ **CLOSED — BUILT 08-24**")
    assert A.audit(text=closed)["n_suspicious"] == 0
    #: and the same row, actually live, MUST be raised -- otherwise the test
    #: above passes by the tool being switched off.
    live = ROW.format(id=902, body=body, status="OPEN — x")
    assert A.audit(text=live)["n_suspicious"] == 1


def test_every_terminal_vocabulary_word_closes_a_row():
    body = ("**IT DOES NOT EXIST** — `draft/agents/absence_audit.py` is missing")
    for word in ("CLOSED", "RESOLVED", "RULED", "WITHDRAWN", "SUPERSEDED",
                 "RETRACTED"):
        row = ROW.format(id=903, body=body, status=f"✅ {word} — done")
        assert A.audit(text=row)["n_suspicious"] == 0, word


def test_a_true_absence_is_not_raised():
    """Or the audit is just a list of every row that mentions a file."""
    body = "**IT DOES NOT EXIST** — `draft/agents/no_such_thing_xyz.py` is missing"
    row = ROW.format(id=904, body=body, status="OPEN — x")
    assert A.audit(text=row)["n_suspicious"] == 0


def test_a_row_making_no_absence_claim_is_ignored():
    body = "**We measured it at 0.42** in `draft/agents/absence_audit.py`"
    row = ROW.format(id=905, body=body, status="OPEN — x")
    assert A.audit(text=row)["live_rows_asserting_absence"] == 0


def test_installed_packages_are_never_resolved_against():
    """It once "found" a bare `status` in pip's vendored rich.status."""
    for d in (".venv", "node_modules", "site-packages", "__pycache__"):
        assert d in A.SKIP_DIRS


def test_proximity_is_what_keeps_this_usable():
    """Whole-row matching raised 134 of 153 -- a row cites the files it is about."""
    assert A.PROXIMITY <= 200, (
        "widen this and the audit goes back to flagging every row that mentions "
        "any file that exists, which is 134 of 153 and unreadable")


def test_unresolvable_rows_are_reported_not_counted_as_clean():
    """An absence naming nothing greppable is a LIMIT, and must be visible.

    48 of the 87 live absence rows name nothing a grep can check. Reporting
    those as clean would be the tool lying about its own coverage.
    """
    real = A.audit()
    assert real["unresolvable"], "the unresolvable set must be reported"
    assert real["live_rows_asserting_absence"] >= len(real["unresolvable"])


def test_it_reads_the_real_register_and_stays_reviewable():
    real = A.audit()
    assert real["live_rows_asserting_absence"] >= 3
    assert real["n_suspicious"] <= 40, (
        f"{real['n_suspicious']} suspicious rows -- nobody reviews a list that "
        f"long, and a sweep nobody reads is indistinguishable from a broken one")
