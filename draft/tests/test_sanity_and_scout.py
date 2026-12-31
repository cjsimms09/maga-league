"""The two agents Cory asked for on 2026-12-31, and the traps they must not fall into.

⛔ WHAT THESE GUARD.
· `sanity.py` (register 616) — *"we also need agents constantly checking our
  data and calculations, we cant afford mistakes. always need to ask if we are
  applying or calculating data correctly, does it make sense from a macro,
  common sense point of view."*
· `scout.py` (register 617) — *"we need to be constantly looking for new models
  on github.. see what things these other models are doing that we should copy
  or use."*

⚠️⚠️ THE FAILURE MODE FOR BOTH IS NOISE, NOT SILENCE. `sanity.py` raised **4,687
questions on its first run** because `_pct` in this repo means percentage of
baseline, not a unit share; nobody reads a list of 4,687, so a noisy sweep is
indistinguishable from a broken one (register 319). The wolf-crying ceiling is
therefore a first-class test, not a nicety.
"""

from __future__ import annotations

#: a red here means an AGENT is mis-aimed — it never means a player row is
#: wrong. Neither tool writes anything the board reads.
GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "sanity.py asks whether our own artifacts make macro sense and scout.py "
    "reads other people's public repos; neither writes anything the board "
    "consumes. A red here means an agent is mis-aimed or crying wolf, never "
    "that a player row or a projection is wrong."
)

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agents import sanity as SA  # noqa: E402
from agents import scout as SC   # noqa: E402


# ── sanity ────────────────────────────────────────────────────────────────────

def test_sanity_controls_pass():
    ok, _ = SA.controls(out=open("/dev/null", "w"))
    assert ok


def test_a_percentage_is_not_read_as_a_share():
    """The 4,687-question bug, frozen.

    `upside_pct = 238` is correct in this repo -- a percentage of baseline. So
    is `pct = 100` in board_pins.json. If either starts raising a question, the
    check has been widened back to where it was useless.
    """
    assert not SA.check_doc("x.json", {"upside_pct": 238, "downside_pct": -8})
    assert not SA.check_doc("x.json", {"pct": 100})


def test_a_difference_is_not_bounded_like_its_base():
    """conversion_gap, d_brier, ceiling_vs_mean_pct -- all legitimately < 0."""
    for name in ("conversion_gap", "d_brier", "delta_brier_need_minus_base",
                 "ceiling_vs_mean_pct", "cov_increment_class_rho"):
        assert not SA.check_doc("x.json", {name: -3.4}), name
        assert not SA.check_doc("x.json", {name: 94.2}), name


def test_a_real_impossibility_is_still_caught():
    """And the narrowing must not have switched the check off entirely."""
    hits = SA.check_doc("x.json", {"mean_percentile": 1.84})
    assert any(h["kind"] == "impossible_range" for h in hits)


def test_zero_denominators_survive_the_falsy_trap():
    """`v.get("n") or v.get("priced")` made 0 fall through to None.

    A zero denominator is the whole point of the check, and 0 is falsy, so the
    `or` chain skipped exactly the case it was written for -- caught by its own
    control on the first run.
    """
    hits = SA.check_doc("x.json", {"by_season": {"n": 0, "beat": 7,
                                                 "share": 0.5}})
    assert any(h["kind"] == "zero_denominator" for h in hits)


def test_the_sweep_does_not_cry_wolf_on_the_real_repo():
    """The ceiling. If this reds, fix the CHECK, do not raise the number."""
    s = SA.sweep()
    assert s["scanned"] >= 20, "the sweep is not reaching real artifacts"
    assert s["n_escalating"] <= 25, (
        f"{s['n_escalating']} escalating questions -- a sweep this loud becomes "
        f"wallpaper and the real hit is never read: {s['by_kind']}")


def test_staleness_is_informational_not_escalating():
    """Frozen pre-draft snapshots SHOULD be old; re-dating them destroys them."""
    assert "stale_artifact" in SA.INFORMATIONAL_KINDS


def test_verified_exceptions_are_recorded_not_patterns_widened():
    """An exception must be auditable, with the artifact named."""
    assert SA.VERIFIED_NOT_A_DEFECT, "no exceptions recorded"
    for f, where in SA.VERIFIED_NOT_A_DEFECT:
        assert f.endswith(".json") and where


# ── scout ─────────────────────────────────────────────────────────────────────

def test_scout_controls_pass():
    ok, _ = SC.controls(out=open("/dev/null", "w"))
    assert ok


def test_offline_is_a_bug_report_not_a_finding():
    """RULE 3e. 'Nothing found' and 'asked wrong' must not look the same."""
    off = SC.search(offline=True)
    assert off["reachable"] is False
    assert off["reason"], "an unreachable probe must say WHY"


def test_we_never_propose_our_own_repo():
    fake = [{"full_name": "cjsimms09/maga-league", "stars": 999,
             "pushed_at": "2026-12-01", "language": "JavaScript",
             "description": "", "license": "", "url": ""}]
    assert SC.rank(fake, {}) == []


def test_an_abandoned_repo_is_not_a_technique_to_copy():
    fake = [{"full_name": "a/old", "stars": 900, "pushed_at": "2019-01-01",
             "language": "Python", "description": "", "license": "MIT",
             "url": ""}]
    assert SC.rank(fake, {}) == []


def test_the_generator_does_not_burn_its_own_proposals():
    """register 617 — scout.py marks a repo seen when it PROPOSES one.

    The generator first called it without --no-write, so a single manual run
    burned both proposals into the seen-registry and the stream then offered
    ZERO forever: a generator silently producing nothing, which is register
    611's exact failure.
    """
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "agents" / "generators.py").read_text()
    i = src.index("def scout_candidates")
    body = src[i:i + 2500]
    assert "--no-write" in body, (
        "scout_candidates must call scout.py with --no-write or it burns the "
        "proposal it is about to offer")


def test_scout_evidence_is_files_the_validator_can_find():
    """The graph validator refused the first node: a URL is not a file."""
    from agents import generators, graph
    root = pathlib.Path(__file__).resolve().parents[2]
    for c in generators.scout_candidates(graph.load()):
        for e in c["evidence"]:
            assert not e.startswith("http"), f"URL in evidence: {e}"
            assert (root / e).exists(), f"missing evidence file: {e}"


def test_both_streams_are_actually_wired_into_the_loop():
    """An unwired agent is a script somebody runs by hand (register 611)."""
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "agents" / "loop.py").read_text()
    for fn in ("sanity_candidates", "scout_candidates"):
        assert fn in src, f"loop.py never calls {fn}"
