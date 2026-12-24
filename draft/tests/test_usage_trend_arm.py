# TERRITORY: A
"""THE USAGE-TREND ARM'S CONTROLS ARE THE ARM, AND THEY STAY WIRED.

`draft/backtest/usage_trend_arm.py` graded PREDICTION-LEDGER P378 FALSE, and
the only reason that FALSE is worth anything is the three controls that ran
beside it. The arm is worse than its null by −0.217 MAE; without the controls
that reading is indistinguishable from a scaling bug.

WHAT EACH CONTROL BUYS, and why losing one silently would re-open the question:
  * `flat`     — the share pinned to its own trailing mean, so the scale factor
    is exactly 1 and the arm must equal the null TO THE DECIMAL. This is the
    one that proves the −0.217 is the trend and not the plumbing.
  * `oracle`   — the arm given the week's ACTUAL share. It is worth +0.637 MAE,
    which is what makes the FALSE informative rather than terminal: the
    share→volume link is strongly real and it is the FORECAST of the share that
    is worthless. P378's own consequence route said FALSE means "the usage axis
    is dead for weekly projection"; this control refutes that reading, so it is
    load-bearing for the conclusion and not decoration.
  * `shuffled` — the trailing share series permuted, destroying the trend while
    keeping the level. It lands at −0.187 against the live −0.217, i.e. almost
    unchanged, which is what shows the damage comes from extrapolating a share
    at all rather than from getting a particular trend wrong.

This file asserts the committed artifact still carries all three, that `flat`
is still exactly zero, and that 2023 — P347's blind fold — is still excluded.
It does NOT re-run the arm: four folds take minutes and the gate does not need
them. It reads what the arm wrote.
"""
from __future__ import annotations

import json
import pathlib

import pytest

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "a research arm's grading artifact, not the board: it reads only "
    "draft/data/usage_trend_arm.json, an arm that is explicitly NOT in "
    "DEFAULT_ARMS and prices nothing Cory sees. No player row on the wire can "
    "be wrong because a walk-forward backtest's control drifted, and holding "
    "the Tuesday publish shut over a 2021-2025 study would spend the alarm a "
    "real board defect needs."
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
ART = ROOT / "draft" / "data" / "usage_trend_arm.json"


@pytest.fixture(scope="module")
def art():
    if not ART.exists():
        pytest.skip(f"{ART.relative_to(ROOT)} not built yet")
    return json.loads(ART.read_text())


def test_the_blind_fold_is_still_excluded(art):
    """2023 belongs to P347. An arm that reads it has spent someone else's fold."""
    assert 2023 in art["_blind_folds_excluded"]
    assert all(int(s) != 2023 for s in art["per_fold"]), (
        "2023 appears as a graded fold — that is P347's blind fold (register 472)"
    )


def test_all_three_controls_are_present(art):
    """A missing control is a missing argument, not a missing number."""
    missing = {"flat", "oracle", "shuffled"} - set(art["controls"])
    assert not missing, f"control(s) dropped from the artifact: {sorted(missing)}"


def test_FLAT_IS_EXACTLY_ZERO_or_the_scaling_is_broken(art):
    """The one control that licenses the headline.

    With the share pinned to its own mean the scale factor is 1 and every
    projected component is the null's. Any non-zero advantage here means the
    arm moves cells for a reason that is not the trend, and the −0.217 cannot
    be attributed.
    """
    flat = art["controls"]["flat"]["arm_advantage"]
    assert abs(flat) < 1e-9, (
        f"flat control reads {flat:+.6f}, not 0 — the scaling path alters cells "
        "even when the share is held constant, so the arm's deficit is not "
        "attributable to the trend"
    )


def test_THE_ORACLE_STILL_SHOWS_THE_AXIS_IS_ALIVE(art):
    """Guards the conclusion, not the arm.

    If this ever stops being clearly positive, P378's FALSE would mean what its
    consequence route originally said — the usage axis is dead — and the
    redirect written on the back of this control would be wrong.
    """
    o = art["controls"]["oracle"]
    assert o["ci95"][0] > 0, (
        "the oracle no longer beats the null with a CI clear of zero; the claim "
        "'the share is worth a lot, the forecast of it is not' rests on this"
    )
    assert o["arm_advantage"] > art["pooled"]["ALL"]["arm_advantage"], (
        "the oracle is no better than the live extrapolation — then share "
        "knowledge carries nothing and the whole reading changes"
    )


def test_the_shuffle_does_not_rescue_the_arm(art):
    """Destroying the trend must not IMPROVE things by much.

    If a shuffled trend beat the live one substantially, the live arm would be
    anti-predictive in a specific direction, which is a different (and more
    interesting) finding than 'extrapolation is worthless' — and would need its
    own row rather than riding on this one.
    """
    live = art["pooled"]["ALL"]["arm_advantage"]
    shuf = art["controls"]["shuffled"]["arm_advantage"]
    assert shuf - live < 0.10, (
        f"shuffled ({shuf:+.4f}) beats live ({live:+.4f}) by more than 0.10 MAE "
        "— the trend is actively anti-predictive, which is a separate finding"
    )


def test_the_verdict_matches_the_numbers_it_was_read_off(art):
    """A stored verdict that no longer follows from the stored numbers is how a
    graded row goes stale without anybody editing it (register 5h)."""
    a = art["pooled"]["ALL"]
    lo = a["ci95"][0]
    expected = ("TRUE, material" if lo > 0 and a["arm_advantage"] >= 0.15 else
                "TRUE, immaterial" if lo > 0 else "FALSE")
    assert art["verdict"] == expected, (
        f"artifact says {art['verdict']!r} but advantage {a['arm_advantage']:+.4f} "
        f"CI {a['ci95']} reads {expected!r}"
    )


def test_controls_all_passed_is_not_asserted_while_a_control_fails(art):
    """The summary flag must be derived, never optimistic."""
    if art.get("controls_all_passed"):
        assert abs(art["controls"]["flat"]["arm_advantage"]) < 1e-9
        assert art["controls"]["oracle"]["ci95"][0] > 0


def test_KNOWN_NEGATIVE_a_broken_artifact_is_caught(tmp_path):
    """Rule 3f: run the checks above against a case whose answer I already know.

    Three mutations that a real regression would produce, each of which must be
    rejected by the assertion that covers it. Without this, the suite above is
    a set of statements that have only ever been shown to pass.
    """
    good = json.loads(ART.read_text()) if ART.exists() else pytest.skip("no artifact")

    # (1) the scaling bug the flat control exists to catch
    broken = json.loads(json.dumps(good))
    broken["controls"]["flat"]["arm_advantage"] = 0.0031
    assert not abs(broken["controls"]["flat"]["arm_advantage"]) < 1e-9

    # (2) the blind fold spent
    broken = json.loads(json.dumps(good))
    broken["per_fold"]["2023"] = {"ALL": {"n": 1}}
    assert not all(int(s) != 2023 for s in broken["per_fold"])

    # (3) a verdict that stopped following from its own numbers
    broken = json.loads(json.dumps(good))
    broken["verdict"] = "TRUE, material"
    a = broken["pooled"]["ALL"]
    lo = a["ci95"][0]
    expected = ("TRUE, material" if lo > 0 and a["arm_advantage"] >= 0.15 else
                "TRUE, immaterial" if lo > 0 else "FALSE")
    assert broken["verdict"] != expected
