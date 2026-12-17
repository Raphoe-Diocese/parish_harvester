"""Review weekly losses, new successes and scanner leads without publishing anything.

Run with a previous parish_status.json and the deployed parish-find.json.
Compare snapshots taken the same number of days after Sunday.
"""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def changes(previous, current, index, scanner):
    target = date.fromisoformat(current["target_date"])
    if (target - date.fromisoformat(previous["target_date"])).days != 7:
        raise ValueError("Compare consecutive weeks")
    if scanner["target_date"] != str(target):
        raise ValueError("Scanner evidence is from another week")

    def ok(snapshot):
        return {k for k, r in snapshot["parishes"].items() if r["outcome"] == "ok"}

    old, new = ok(previous), ok(current)
    rows = current["parishes"]
    lost, gained = old - new, new - old
    leads = {}
    for item in scanner["rows"]:
        if not item["verdict"].startswith("candidate_") or item.get("parish") in new:
            continue
        key = item.get("parish")
        name = key or item.get("name") or item.get("seed")
        reason = rows.get(key, {}).get("outcome", "unmapped")
        leads.setdefault(reason, set()).add(name)
    withheld = sorted({Path(r[2]).stem for r in index if r[4] == "missing"} & new)
    return {
        "week": str(target), "previous_ok": len(old), "current_ok": len(new),
        "lost": sorted(lost), "gained": sorted(gained),
        "loss_categories": dict(Counter(rows.get(k, {}).get("category") or "unknown" for k in lost)),
        "downloaded_but_missing_in_finder": withheld,
        "review_only": {k: sorted(v) for k, v in sorted(leads.items())},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("finder", type=Path)
    parser.add_argument("--current", type=Path, default=ROOT / "parishes/parish_status.json")
    parser.add_argument("--scanner", type=Path, default=ROOT / "docs/discovery/batch-bulletin-probes.json")
    args = parser.parse_args()
    paths = (args.previous, args.current, args.finder, args.scanner)
    data = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    print(json.dumps(changes(*data), indent=2, ensure_ascii=False))
