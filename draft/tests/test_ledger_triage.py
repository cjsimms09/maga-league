# TERRITORY: A
"""THE WORK-ROUTER MUST AGREE WITH THE GATE, OR IT IS A SECOND OPINION NOBODY ASKED FOR.

`draft/tools/ledger_triage.py` exists to turn `prediction_ledger_check.js`'s
96-row wall into an agenda. The one way it can do harm is by DISAGREEING with
the gate about which rows are overdue — a row the triage cannot see is a row
nobody works, and that is exactly how the first version of it shipped: it
reported 85 overdue rows against the gate's 96, and the eleven it lost were all
grade-by cells with prose after the date (`**09-15** (first grade, then
rolling)`). A `$` anchor dropped every one. That is the SAME defect
`prediction_ledger_check.js` documents in its own header — `recheck **08-19**`,
bold breaking the pattern — re-committed in a new file three months later.

So this file asserts the two tools agree on the SET, not merely the count, and
that nothing the triage cannot parse is silently dropped.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

import pytest

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "the prediction ledger's own bookkeeping, not the artifact: it compares two "
    "work-routing tools' views of which ledger rows are overdue. No player row "
    "on the wire can be wrong because a triage and a gate disagree about a "
    "grade-by date, and holding the Tuesday publish shut over it would spend "
    "the alarm a real board defect needs."
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
TRIAGE = ROOT / "draft" / "tools" / "ledger_triage.py"
GATE = ROOT / "draft" / "tools" / "prediction_ledger_check.js"
TODAY = "2026-12-24"


@pytest.fixture(scope="module")
def triage():
    if not TRIAGE.exists():
        pytest.skip("ledger_triage.py not present")
    p = subprocess.run([sys.executable, str(TRIAGE), "--today", TODAY, "--json"],
                       capture_output=True, text=True, cwd=ROOT, timeout=1800)
    assert p.returncode == 0, f"triage exited {p.returncode}: {p.stderr[-800:]}"
    return json.loads(p.stdout)


@pytest.fixture(scope="module")
def gate_ids():
    if not GATE.exists():
        pytest.skip("prediction_ledger_check.js not present")
    p = subprocess.run(["node", str(GATE), "--today", TODAY],
                       capture_output=True, text=True, cwd=ROOT, timeout=600)
    text = p.stdout + "\n" + p.stderr
    return {m.group(1) for line in text.splitlines() if "OVERDUE" in line
            for m in [re.search(r"\b(P\d+)\b", line)] if m}


def test_the_triage_ran_its_own_controls(triage):
    """A router that did not control itself is a router that may be lying."""
    assert triage.get("controls_passed") is True


def test_THE_TWO_TOOLS_AGREE_ON_THE_SET_not_just_the_count(triage, gate_ids):
    """The regression that shipped: 85 vs 96, and the gap was invisible in a count."""
    if not gate_ids:
        pytest.skip("gate printed no OVERDUE lines to compare against")
    mine = {i["pid"] for i in triage["items"]}
    gate_only = sorted(gate_ids - mine)
    mine_only = sorted(mine - gate_ids)
    assert not gate_only, (
        f"the gate reports {len(gate_only)} overdue row(s) the triage cannot "
        f"see: {gate_only[:12]} — a row the agenda drops is a row nobody works"
    )
    assert not mine_only, (
        f"the triage reports {len(mine_only)} overdue row(s) the gate does not: "
        f"{mine_only[:12]} — one of the two is reading dates wrongly"
    )


def test_nothing_is_dropped_for_being_unparseable(triage):
    """An unreadable date must land in its own bucket, never vanish."""
    cats = {i["category"] for i in triage["items"]}
    assert cats <= {"GRADEABLE NOW", "CITATION DOES NOT RESOLVE",
                    "NO EVIDENCE NAMED", "UNREADABLE DATE"}, \
        f"unexpected category: {cats}"


def test_a_gradeable_row_really_has_its_files(triage):
    """The agenda's whole promise: pick from the top and the evidence is there."""
    ready = [i for i in triage["items"] if i["category"] == "GRADEABLE NOW"]
    if not ready:
        pytest.skip("nothing classified gradeable")
    for i in ready:
        assert i["found"], f"{i['pid']} is GRADEABLE NOW but names no found file"
        assert not i["missing"], f"{i['pid']} is GRADEABLE NOW with missing: {i['missing']}"


def test_an_unresolved_row_really_has_an_unresolved_path(triage):
    for i in triage["items"]:
        if i["category"] == "CITATION DOES NOT RESOLVE":
            assert i["missing"], f"{i['pid']} is UNRESOLVED with nothing missing"


def test_A_SHORTHAND_IS_NOT_REPORTED_AS_A_MISSING_BUILD(triage):
    """The correction this tool needed on its first day.

    P145 cites `fp_expert_ranks_2023/24/25.json` — one string with slashes,
    which the path pattern matches and nothing resolves. All three real files
    exist (1.2MB each, draft/backtest/), so calling it "blocked on a build" sent
    the reader looking for work that was already done. A shorthand must be
    LABELLED as one so a person checks before treating it as a build.
    """
    for i in triage["items"]:
        for m in i.get("shorthand", []):
            assert i["category"] == "CITATION DOES NOT RESOLVE", (
                f"{i['pid']} carries shorthand {m} but is categorised "
                f"{i['category']} — the label must not imply a missing build"
            )


def test_KNOWN_NEGATIVE_the_date_with_prose_bug_would_be_caught(triage, gate_ids):
    """Rule 3f — the control for the probe I threw away.

    The first version of the triage dropped exactly the rows whose grade-by cell
    carries prose. Rather than trust that the fix holds, re-derive the set the
    BROKEN parser would have produced and assert it differs from the gate's —
    i.e. that this test would have failed before the fix.
    """
    if not gate_ids:
        pytest.skip("gate printed no OVERDUE lines to compare against")
    import datetime as dt
    ledger = (ROOT / "PREDICTION-LEDGER.md").read_text()
    broken_full = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")   # the $-anchored bug
    broken_md = re.compile(r"^(\d{2})-(\d{2})$")
    today = dt.date.fromisoformat(TODAY)
    broken_set = set()
    for line in ledger.split("\n"):
        s = line.strip()
        if not s.startswith("| P"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 6 or "OPEN" not in cells[5].upper():
            continue
        d = re.sub(r"[*_`~]", "", cells[4]).strip()
        g = None
        if broken_full.match(d):
            g = dt.date(*map(int, broken_full.match(d).groups()))
        elif broken_md.match(d):
            m = broken_md.match(d)
            g = dt.date(2026, int(m.group(1)), int(m.group(2)))
        if g and g < today:
            broken_set.add(cells[0])
    assert broken_set != gate_ids, (
        "the $-anchored parser agrees with the gate, so this control proves "
        "nothing — the fixture no longer reproduces the shipped bug"
    )
    assert len(gate_ids - broken_set) >= 1, (
        "the broken parser loses no rows against today's ledger; find another "
        "anchor for this control rather than leaving it vacuously green"
    )
