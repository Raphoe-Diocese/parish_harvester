"""When each parish's newsletter usually arrives (07/12/2026, Frank).

Frank: "Might have to explain to people that some of the parishes post on a
Monday or a Tuesday ... put a little notice on the parish and say, this parish
will be available usually on whatever date".

`parishes/arrival_log.json` keeps, for each parish and harvest Sunday, the first
time a status update saw that week's newsletter (``{"key": {"2026-12-06":
"2026-12-07T09:41:00+00:00"}}``). `record_arrivals` adds to it every time
parish_status.json is written; `usual_day` reads it. Only parishes that were
late (Monday or after) in at least two recent weeks get a usual day — a parish
found on Saturday/Sunday needs no notice.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

ARRIVAL_LOG_PATH = Path(__file__).resolve().parent.parent / "parishes" / "arrival_log.json"
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
KEEP_WEEKS = 10


def _sunday_of(iso: str) -> str:
    d = date.fromisoformat(str(iso)[:10])
    return (d + timedelta(days=(6 - d.weekday()) % 7)).isoformat()


def load_log(path: Path = ARRIVAL_LOG_PATH) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def record_arrivals(status: dict, path: Path = ARRIVAL_LOG_PATH, now: datetime | None = None) -> int:
    """Note the first sighting of each ok parish's newsletter for its Sunday. Returns new entries."""
    rows = (status or {}).get("parishes") or {}
    target = str((status or {}).get("target_date") or "")[:10]
    if not rows or not target:
        return 0
    stamp = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
    log = load_log(path)
    added = 0
    for key, row in rows.items():
        if not isinstance(row, dict) or row.get("category") != "ok":
            continue
        try:
            week = _sunday_of(row.get("bulletin_date") or target)
        except ValueError:
            continue
        if week != target:  # an older or next-week file says nothing about this week's arrival
            continue
        weeks = log.setdefault(key, {})
        if week not in weeks:
            weeks[week] = stamp
            added += 1
    if added:
        for key, weeks in log.items():
            for old in sorted(weeks)[:-KEEP_WEEKS]:
                weeks.pop(old, None)
        path.write_text(json.dumps(log, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return added


def usual_day(key: str, log: dict | None = None) -> str:
    """'Tuesday' etc. when this parish was late in 2+ of its recent weeks; '' otherwise."""
    weeks = (log if log is not None else load_log()).get(key) or {}
    lags = []
    for week, seen in sorted(weeks.items())[-6:]:
        try:
            lag = (datetime.fromisoformat(seen).date() - date.fromisoformat(week)).days
        except ValueError:
            continue
        if -2 <= lag <= 6:
            lags.append(max(lag, 0))
    if len(lags) < 2 or sum(1 for lag in lags if lag >= 1) < 2:
        return ""
    lags.sort()
    return DAY_NAMES[max(1, lags[len(lags) // 2])]
