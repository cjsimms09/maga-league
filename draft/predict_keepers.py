#!/usr/bin/env python3
"""Predict all 10 owners' 2026 keeper slates from their 2025 rosters under the
league's flat-cost math (top_picks_flat) — the K0 optimizer pointed at everyone.

Keeping k players forfeits rounds 1..k, whose picks are worth ~VORP thresholds
(pick ~5/15/25 → 104/62/36 on the current board). The optimal k maximises
sum(top-k roster VORP) − sum(round-cost thresholds). Each predicted keeper carries
a confidence from its surplus margin. Cory's intel (MarianSaar keeps Bowers) is a
high-confidence OVERRIDE.

Predictions feed mock/rehearsal boards (marked PREDICTED) until real designations
land. Output: draft/data/predicted_keepers.json + a report.

Run: python draft/predict_keepers.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
HIST = HERE / "data" / "league_history.json"
BOARD = HERE.parent / "public" / "draft_data.json"
# PREDICTED_KEEPERS_PATH: test override, same convention as
# DRAFT_PICK_LOG_PATH in log_draft_picks.py — the default is unchanged for
# every real caller. Added 2026-08-23 after the full pytest sweep left this
# COMMITTED artifact rewritten in the working tree: test_predict_keepers.py
# subprocess-runs this tool, and the tool wrote in place. Third instance of
# the probe-writes-into-committed-data class (E declared two).
import os as _os
OUT = Path(_os.environ.get("PREDICTED_KEEPERS_PATH") or (HERE / "data" / "predicted_keepers.json"))
MAX_KEEPERS = 3

# Cory intel overrides. Locked reads that override / confirm the model.
INTEL_OVERRIDES = [
    {"owner": "MarianSaar", "player": "Brock Bowers", "confidence": "high", "source": "Cory intel"},
    # Batch 2 — Cory 100% confidence: Richard2121's full 3-keeper slate.
    {"owner": "Richard2121", "player": "Bijan Robinson", "confidence": "certain", "source": "Cory intel"},
    {"owner": "Richard2121", "player": "Trey McBride", "confidence": "certain", "source": "Cory intel"},
    {"owner": "Richard2121", "player": "Nico Collins", "confidence": "certain", "source": "Cory intel"},
]


def _round_thresholds(board_players):
    ranked = sorted((p for p in board_players if (p.get("proj_mean") or 0) > 0),
                    key=lambda p: (p.get("overall_rank") or p.get("consensus_rank") or 1e9))
    def vorp_at(pick):
        i = min(max(0, pick - 1), len(ranked) - 1)
        return ranked[i].get("vorp") or 0
    # cost rounds 1,2,3 ~ picks 5,15,25
    return [vorp_at(5), vorp_at(15), vorp_at(25)]


def _confidence(surplus):
    if surplus >= 25:
        return "high"
    if surplus >= 8:
        return "medium"
    return "low"


def optimal_keeper_count(players, thresholds) -> int:
    """How many of `players` (vorp-sorted, best first) are worth keeping.

    Maximise `sum(top-k vorp) - sum(thresholds[:k])`, and KEEP NOBODY when no k
    beats zero — `best_net` starts at 0.0 and only moves on a strictly positive
    net, so a roster with nothing worth its round cost returns 0.

    ⚠️ EXTRACTED FROM `main()` 2026-12-05 SO THE KEEP-NONE RULE CAN BE TESTED
    AT ALL. `test_keep_none_is_a_legal_prediction` asserted
    `min(counts.values()) == 0` over the ten LIVE owners — which is not a
    property of the predictor but a claim about this year's rosters. It failed
    with min=2 on counts [3,2,3,3,3,3,3,3,3,3], and nothing was wrong: all ten
    owners simply hold two or three keeper-worthy players in 2026. The test's
    name says "legal" and its assertion demanded "actually happens", so it was
    guaranteed to fail in any year the league is strong, and it blocked the
    board for being a normal season.

    Legality is a property of THIS function, so it is asserted here instead,
    with a weak roster and a strong one — a real known-negative and
    known-positive rather than a hope about live data.
    """
    best_k, best_net = 0, 0.0
    for k in range(1, min(MAX_KEEPERS, len(players)) + 1):
        net = sum(p["vorp"] for p in players[:k]) - sum(thresholds[:k])
        if net > best_net:
            best_net, best_k = net, k
    return best_k


def main():
    hist = json.loads(HIST.read_text())
    board = json.loads(BOARD.read_text())
    season = next((s for s in hist["seasons"] if s.get("season") == "2025"), None)
    if not season:
        print("no 2025 season in history")
        return 1

    val = {str(p["player_id"]): p for p in board.get("players", []) if p.get("player_id") is not None}
    # kept_players (mine) carry no vorp on the board; give them a proj-based proxy
    # so my own slate validates. proxy vorp ~ proj_mean - replacement(~150).
    for k in board.get("kept_players", []):
        pid = str(k["player_id"])
        if pid not in val:
            val[pid] = dict(k, vorp=max(0, (k.get("proj_mean") or 0) - 150))
    name_by_id = {pid: (p.get("name") or pid) for pid, p in val.items()}
    pos_by_id = {pid: p.get("position") for pid, p in val.items()}

    thresholds = _round_thresholds(board.get("players", []))
    owners = season.get("owners") or {}
    name_by_roster = {str(rid): (o.get("display_name") or ("roster " + str(rid)))
                      for rid, o in owners.items()} if isinstance(owners, dict) else {}

    predictions = {}
    for r in season.get("final_rosters", []) or []:
        rid = str(r.get("roster_id"))
        owner = name_by_roster.get(rid, "roster " + rid)
        # value this roster's players (those we can price), best VORP first.
        players = []
        for pid in (r.get("players") or []):
            pid = str(pid)
            v = (val.get(pid) or {}).get("vorp")
            if v is None:
                continue
            players.append({"player_id": pid, "name": name_by_id.get(pid, pid),
                            "position": pos_by_id.get(pid), "vorp": round(v, 1)})
        players.sort(key=lambda x: -x["vorp"])

        best_k = optimal_keeper_count(players, thresholds)
        kept = []
        for i in range(best_k):
            surplus = round(players[i]["vorp"] - thresholds[i], 1)
            kept.append({**players[i], "cost_round": i + 1, "surplus": surplus,
                         "confidence": _confidence(surplus)})
        predictions[owner] = {"roster_id": rid, "predicted_keepers": kept,
                              "next_best": players[best_k]["name"] if best_k < len(players) else None,
                              "source": "model"}

    # Apply intel overrides — force the player onto that owner's slate, high conf.
    for ov in INTEL_OVERRIDES:
        pred = predictions.get(ov["owner"])
        if not pred:
            continue
        existing = next((k for k in pred["predicted_keepers"]
                         if ov["player"].split()[-1] in (k["name"] or "")), None)
        if existing:
            # The model ALREADY predicts this keeper — intel CONFIRMS it. Upgrade
            # confidence to the intel level and tag the source (model + intel agree).
            existing["confidence"] = ov["confidence"]
            existing["override"] = ov["source"] + " (confirms model)"
        else:
            # ⚠️ IDENTITY LOOKUP — SEARCH THE KEPT PLAYERS TOO (A, 2026-08-25,
            # register 331). This read `board["players"]` alone. Post-keeper-lock
            # that list is DISJOINT from `kept_players`, so an override naming a
            # player who is actually kept found nothing, and `(hit or {}).get(...)`
            # wrote `player_id: None, position: None, vorp: None` WITHOUT
            # COMPLAINING.
            #
            # THE MECHANISM IS ANTI-CORRELATED WITH BEING RIGHT, which is what
            # makes it worth this comment. An intel override exists to say "this
            # opponent WILL keep this player". The more certain that is, the more
            # likely he really is kept — and therefore the more likely he is
            # absent from `players` and the lookup fails. Measured on the live
            # slate: Nico Collins and Trey McBride, both `confidence: certain`,
            # both Cory's own intel, both CORRECT (team_slot 7 kept exactly
            # them), both written out with a null id.
            #
            # Two nulls also COLLIDE: `str(None)` is `'None'`, so two different
            # players became one entry in every id-keyed set downstream, and
            # `opp_keepers` in cory_conditional drops them entirely because
            # `'None'` never appears in the pool index (part of register 329's
            # 24-resolve-to-6).
            #
            # This is an IDENTITY question — "who is Nico Collins" — not an
            # availability one, so it reads both lists. Availability is decided
            # elsewhere and is not affected.
            hit = next((p for p in list(board.get("players") or [])
                        + list(board.get("kept_players") or [])
                        if p.get("name") == ov["player"]), None)
            if hit is None:
                # LOUD. A silent null here is an intel override that exists in the
                # file and reaches nothing — the highest-confidence input we have,
                # discarded without a word.
                print("  ! INTEL OVERRIDE UNRESOLVED: %r for %s is on neither "
                      "players nor kept_players — writing it with a null id would "
                      "make it unusable downstream and collide with any other "
                      "unresolved override" % (ov["player"], ov["owner"]))
            v = round((hit or {}).get("vorp", 0), 1) if hit else None
            pred["predicted_keepers"].insert(0, {
                "player_id": (hit or {}).get("player_id"), "name": ov["player"],
                "position": (hit or {}).get("position"), "vorp": v,
                "cost_round": 1, "surplus": None,
                "confidence": ov["confidence"], "override": ov["source"]})
            # keeping the override may push the slate over MAX; trim the weakest model pick.
            model_picks = [k for k in pred["predicted_keepers"] if not k.get("override")]
            if len(pred["predicted_keepers"]) > MAX_KEEPERS and model_picks:
                weakest = min(model_picks, key=lambda k: k.get("surplus") or 0)
                pred["predicted_keepers"].remove(weakest)
            # renumber cost rounds by value order
            for i, k in enumerate(sorted(pred["predicted_keepers"], key=lambda x: -(x.get("vorp") or 0))):
                k["cost_round"] = i + 1
        pred["source"] = "model + intel override"

    OUT.write_text(json.dumps({"provenance": "predicted (flat-cost surplus) + Cory intel",
                               "note": "PREDICTED slates for MOCK/REHEARSAL ONLY — never applied to the live board (Cory, 2026-08-11: a prediction rendered indistinguishably from a fact IS a fact as far as behaviour is concerned). Real designations are read from live Sleeper by the nightly draft-data rebuild; there is no keeper-watch process. Assumes keeper-eligibility (max_years=3 not verifiable for opponents).",
                               "round_cost_vorp": thresholds,
                               "predictions": predictions}, indent=2))

    # --- Report ---
    print("PREDICTED KEEPER SLATES (flat-cost surplus; round-cost VORP "
          + "/".join(str(round(t)) for t in thresholds) + ")\n")
    for owner, pred in sorted(predictions.items(), key=lambda kv: -sum((k.get("vorp") or 0) for k in kv[1]["predicted_keepers"])):
        ks = pred["predicted_keepers"]
        tag = " [+intel]" if "intel" in pred["source"] else ""
        print(f"{owner}{tag}: " + (", ".join(
            f"{k['name']} ({k['position']}, r{k['cost_round']}, "
            + (f"surplus {k['surplus']:+.0f}, " if k.get('surplus') is not None else "")
            + f"{k['confidence']})" for k in ks) if ks else "predicted to keep NONE"))

    # Validation: my own predicted slate vs my real keepers.
    cory = predictions.get("coryjsimms") or {}
    got = sorted(k["name"] for k in cory.get("predicted_keepers", []))
    print("\nVALIDATION — my predicted slate:", got or "none")
    print("  (my real keepers: Chase / Henry / Walker — a predictor that recovers "
          "these from my 2025 roster is trustworthy for opponents.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
