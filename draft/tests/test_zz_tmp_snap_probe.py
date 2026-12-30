"""TEMPORARY (node D9): prove the Sleeper weekly door from Actions. Removed next commit."""
import json
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft" / "tools"))
import snap_crosscheck as sc


def test_probe():
    weeks = json.loads((ROOT / "draft" / "backtest" / "snap_counts_2026.json").read_text())["weeks"]
    for w in sorted(weeks, key=int):
        try:
            warnings.warn(f"D9PROBE week {w} {json.dumps(sc.compare(weeks[w], sc.fetch_week(2026, int(w))))}")
        except Exception as e:
            warnings.warn(f"D9PROBE week {w} ERR {type(e).__name__} {e}")
