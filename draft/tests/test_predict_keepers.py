"""Lock the opponent keeper-slate predictor."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent

# Write to a scratch file, never the committed artifact — the sweep of
# 2026-08-23 caught this test rewriting draft/data/predicted_keepers.json in
# the working tree on every full pytest run.
import os
import tempfile

def _predictions():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "predicted_keepers.json"
        env = dict(os.environ, PREDICTED_KEEPERS_PATH=str(out))
        subprocess.run([sys.executable, str(HERE / "predict_keepers.py")],
                       check=True, capture_output=True, env=env)
        return json.loads(out.read_text())["predictions"]


def test_recovers_my_real_keepers():
    # The predictor must recover MY actual keepers (Chase/Henry/Walker) from my
    # 2025 roster under flat-cost surplus — the trust anchor for opponent preds.
    p = _predictions()["coryjsimms"]["predicted_keepers"]
    names = {k["name"] for k in p}
    assert any("Chase" in n for n in names)
    assert any("Henry" in n for n in names)
    assert any("Walker" in n for n in names)
    assert len(p) == 3


def test_marian_keeps_bowers_high_conf_intel():
    p = _predictions()["MarianSaar"]["predicted_keepers"]
    bowers = next((k for k in p if "Bowers" in k["name"]), None)
    assert bowers is not None, "Marian's slate should include Bowers"
    assert bowers["confidence"] == "high"
    assert "intel" in (bowers.get("override") or "")


def test_richard_slate_locked_certain_intel():
    # Batch 2: Cory 100% — Richard keeps Bijan + McBride + Nico, all certain.
    p = _predictions()["Richard2121"]["predicted_keepers"]
    names = {k["name"] for k in p}
    assert any("Bijan" in n for n in names)
    assert any("McBride" in n for n in names)
    assert any("Nico" in n or "Collins" in n for n in names)
    assert all(k["confidence"] == "certain" for k in p if "intel" in (k.get("override") or ""))


def test_keep_none_is_a_legal_prediction():
    """LEGALITY IS A PROPERTY OF THE RULE, NOT OF THIS YEAR'S ROSTERS.

    ⚠️ THIS ASSERTED `min(counts.values()) == 0` OVER THE TEN LIVE OWNERS and
    blocked the board publish for being a normal season. It failed with min=2 on
    counts [3, 2, 3, 3, 3, 3, 3, 3, 3, 3] — and nothing was wrong: every owner
    simply holds two or three keeper-worthy players in 2026. The old comment
    ("Jreis kept 0 in 2024 — league precedent") is a fact about 2024, and a
    precedent is not an invariant. The name says "legal"; the assertion demanded
    "happens", so it could only pass in a year somebody had a weak roster.

    So legality is asserted against `optimal_keeper_count` directly, with a
    roster where keeping is a loss and one where it is a gain — a real
    known-negative and known-positive pair. The live slate is still checked for
    the bound that IS an invariant (never more than MAX_KEEPERS) and its
    distribution is reported rather than constrained.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "predict_keepers_mod", HERE / "predict_keepers.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # KNOWN-NEGATIVE: nothing on the roster is worth its round cost -> keep none.
    weak = [{"name": "Meh", "vorp": 1.0}, {"name": "Worse", "vorp": 0.5}]
    assert mod.optimal_keeper_count(weak, [40.0, 50.0, 60.0]) == 0, (
        "a roster whose best player is worth 1.0 against a 40.0 round cost must "
        "keep NOBODY — if this returns > 0 the rule has a floor and keep-none is "
        "unreachable, which is what this test is named for")

    # KNOWN-POSITIVE: without this the assertion above is satisfied by a
    # function that returns 0 unconditionally (rule 3e).
    strong = [{"name": "Star", "vorp": 120.0}, {"name": "Good", "vorp": 90.0}]
    assert mod.optimal_keeper_count(strong, [40.0, 50.0, 60.0]) == 2, (
        "two players clearly worth their round cost must both be kept — if this "
        "returns 0 the keep-none check above proves nothing")

    # The bound that really is an invariant, on the live slate.
    preds = _predictions()
    counts = {o: len(v["predicted_keepers"]) for o, v in preds.items()}
    assert max(counts.values()) <= 3, counts
    assert min(counts.values()) >= 0, counts
    print("live predicted keeper counts (reported, not constrained): %s"
          % sorted(counts.values()))


def test_every_owner_predicted():
    assert len(_predictions()) == 10
