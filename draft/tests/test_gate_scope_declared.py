# TERRITORY: A
"""EVERY NEW TEST DECLARES WHETHER IT CAN REFUSE THE PUBLISH — AT AUTHORING
TIME, NOT AFTER IT HAS BLOCKED FOR A MONTH.

Cory, 2026-12-05, asked for this directly after the 86-day outage: make it
"future proof".

⛔ THE FAILURE THIS CLOSES. The acceptance gate runs the WHOLE suite, and
`gate_triage` blocks by default — correctly, because an untriaged failure must
never ship quietly. The consequence is that ANY test in this directory can
refuse the publish, including one about repo hygiene, a data store, or a
grading census. Measured on 2026-12-05: of twenty blocking failures, fourteen
could not make a player row wrong. They held the artifact shut from 09-10,
through FOUR separate root causes:

    a wrong dedupe key           (date, source) vs the writer's three fields
    a hand-counted constant      8 neutral-site games when the schedule has 9
    a coverage gap read as a     only 19 of 32 defenses survive the capture's
      disagreement                 TOP_N truncation
    preseason pins graded in     an August dispersion band against December

Each was found and fixed one at a time over three months. The pattern was the
same every time, and nothing in the repo made the question "can this test
legitimately stop the wire?" get asked when the test was WRITTEN.

── WHAT THIS ASKS FOR, AND WHY IT IS ONE LINE ──────────────────────────────

A new test file declares a module-level `GATE_SCOPE`:

    GATE_SCOPE = "board"     # a failure here means the artifact is WRONG
    GATE_SCOPE = "advisory"  # + GATE_SCOPE_REASON; cannot make a row wrong

`"board"` is the default answer and needs no justification — most tests are
about the artifact and should stop it. `"advisory"` additionally requires a
stated reason AND an entry in `gate_triage.ADVISORY`, so the existing honesty
checks apply to it: a reason of at least 40 characters, and a scan proving the
file does not actually read the artifact. Declaring advisory is therefore not a
way to opt out of the gate; it is a claim somebody has to defend.

⚠️ THIS GUARD IS ITSELF ADVISORY, ON PURPOSE. Making it blocking would mean a
test added without one line of declaration stops the wire seeing new players —
reintroducing the exact harm, in the mechanism built to prevent it. It fails in
CI (`ci.yml` runs this suite on its own) where the author sees it immediately,
and the publish is never held for it.

⚠️ AND IT GRANDFATHERS, BECAUSE A RULE THAT REQUIRES 461 EDITS DOES NOT SHIP.
`gate_scope_grandfathered.json` holds the files that existed when this landed.
The list may only SHRINK — asserted below — so the honest direction is open and
the dishonest one is closed. A new file is never added to it.
"""
from __future__ import annotations

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "repo structure, not artifact contents: it reads only the filenames under "
    "draft/tests and one committed list, and nothing it can say makes a player "
    "row wrong. An undeclared test must be visible in CI without stopping the "
    "Tuesday wire, which is the very harm this guard exists to prevent."
)

import ast
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "draft" / "tools"))

GRANDFATHER_PATH = HERE / "gate_scope_grandfathered.json"
VALID = ("board", "advisory")


def _grandfathered() -> dict:
    return json.loads(GRANDFATHER_PATH.read_text())


def _declared(path: Path):
    """(scope, reason) read from the module's AST — never by importing it.

    AST, not import: importing a test module runs its collection-time code,
    which reads artifacts and can skip or raise. AST also means a declaration
    inside a function or an `if` does not count, which is the point — the scope
    is a property of the file, not of a code path.
    """
    try:
        tree = ast.parse(path.read_text())
    except (OSError, SyntaxError) as exc:          # pragma: no cover
        return None, f"unparseable: {exc}"
    scope = reason = None
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for tgt in node.targets:
            if not isinstance(tgt, ast.Name):
                continue
            if tgt.id == "GATE_SCOPE":
                scope = getattr(node.value, "value", None)
            elif tgt.id == "GATE_SCOPE_REASON":
                try:
                    reason = ast.literal_eval(node.value)
                except (ValueError, SyntaxError):
                    reason = None
    return scope, reason


def _test_files() -> list:
    return sorted(HERE.glob("test_*.py"))


def test_EVERY_NEW_TEST_FILE_DECLARES_WHETHER_IT_CAN_REFUSE_THE_PUBLISH():
    """The whole point. A file nobody grandfathered must say what it is."""
    gf = set(_grandfathered()["files"])
    undeclared = []
    for p in _test_files():
        if p.name in gf:
            continue
        scope, _ = _declared(p)
        if scope not in VALID:
            undeclared.append((p.name, scope))
    assert not undeclared, (
        "these test files were added after gate-scope declaration became "
        "required and do not declare one: %s\n"
        "Add ONE line at module level:\n"
        "    GATE_SCOPE = \"board\"     # a failure here means the artifact is wrong\n"
        "or, if a failure here genuinely cannot make a player row wrong:\n"
        "    GATE_SCOPE = \"advisory\"  # plus GATE_SCOPE_REASON, and an entry in\n"
        "                             # gate_triage.ADVISORY\n"
        "This is asked now so it is not discovered by the artifact going "
        "unpublished for a month." % (undeclared,))


def test_an_ADVISORY_declaration_carries_a_REASON_and_is_registered():
    """`advisory` is a claim, not an opt-out.

    It must carry a reason AND appear in `gate_triage.ADVISORY`, because that is
    where the existing honesty checks live: a 40-character minimum and a scan
    asserting the file does not really read the artifact. A declaration here
    with no entry there would be a bypass that looks like paperwork.
    """
    import gate_triage

    bad = []
    for p in _test_files():
        scope, reason = _declared(p)
        if scope != "advisory":
            continue
        rel = "draft/tests/%s" % p.name
        if not reason or len(str(reason).strip()) < 40:
            bad.append((p.name, "no real GATE_SCOPE_REASON"))
        if rel not in gate_triage.ADVISORY:
            bad.append((p.name, "declares advisory but is not in gate_triage.ADVISORY"))
    assert not bad, (
        "advisory declarations that are not backed by the triage list or by a "
        "stated reason: %s" % (bad,))


def test_the_GRANDFATHER_LIST_ONLY_SHRINKS():
    """The ratchet. Declaring a grandfathered file and dropping it from the list
    is the intended direction; adding one is how this guard would quietly stop
    guarding."""
    gf = _grandfathered()
    recorded, listed = gf["count"], len(gf["files"])
    assert recorded == listed, (
        "the grandfather list says count=%d but holds %d files — the count is "
        "the ratchet and it has to match" % (recorded, listed))
    assert listed <= 461, (
        "the grandfather list has GROWN to %d (was 461 when this landed). A new "
        "test file declares its scope; it is never grandfathered." % listed)
    assert len(set(gf["files"])) == listed, "duplicate entries in the list"


def test_every_GRANDFATHERED_file_still_exists():
    """A list full of deleted filenames is a list nobody is maintaining, and it
    would silently exempt a NEW file that happened to reuse a dead name."""
    missing = [n for n in _grandfathered()["files"] if not (HERE / n).exists()]
    assert not missing, (
        "grandfathered files that no longer exist (remove them, the list only "
        "shrinks): %s" % (missing[:10],))


def test_CONTROL_the_detector_finds_an_undeclared_file(tmp_path):
    """⚠️ WITHOUT THIS, A GREEN RUN PROVES NOTHING. Every real file is currently
    grandfathered, so the main assertion above passes over an EMPTY set — the
    exact shape of a check that cannot fail. The detector is therefore shown a
    file it must reject, and two it must accept."""
    undeclared = tmp_path / "test_brand_new.py"
    undeclared.write_text('"""no declaration."""\n')
    assert _declared(undeclared)[0] is None

    board = tmp_path / "test_declared_board.py"
    board.write_text('GATE_SCOPE = "board"\n')
    assert _declared(board)[0] == "board"

    adv = tmp_path / "test_declared_adv.py"
    adv.write_text('GATE_SCOPE = "advisory"\nGATE_SCOPE_REASON = "%s"\n' % ("x" * 45))
    scope, reason = _declared(adv)
    assert scope == "advisory" and len(reason) >= 40

    # A declaration buried inside a function must NOT count: the scope is a
    # property of the file, and an indented one is unreadable to a reviewer.
    buried = tmp_path / "test_buried.py"
    buried.write_text('def f():\n    GATE_SCOPE = "advisory"\n')
    assert _declared(buried)[0] is None, (
        "a GATE_SCOPE assigned inside a function was accepted as a declaration")


def test_THIS_FILE_declares_itself():
    """The guard is not exempt from the rule it enforces."""
    scope, reason = _declared(Path(__file__))
    assert scope == "advisory", scope
    assert reason and len(reason) >= 40
