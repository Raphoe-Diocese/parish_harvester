"""Public search synonyms and observed harvest days, never a parish publishing promise."""
from collections import Counter
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import json

LOCAL_NAMES = {
    "raphoe/naomhfionan": "An Fál Carrach Fál Carrach Naomh Fionán",
    "raphoe/annagryparish": "Anagaire",
    "raphoe/ardara": "Ard an Rátha",
    "raphoe/gort-a-choirce": "Gort an Choirce Gort a' Choirce",
    "raphoe/st-carthas-church-kilcar-f94-h2y5": "Cill Chartha Cill Charthaigh",
    "raphoe/drive-1hh7w-ew0v": "Dungloe An Clochán Liath Lettermacaward",
    "raphoe/dunfanaghy-creeslough-clondahorkey": "Dunfanaghy Creeslough Clondahorkey",
    "raphoe/stranorlarparish": "Stranorlar",
    "kerry/dingle": "An Daingean Daingean Uí Chúis",
    "kerry/baileanfheirtearaigh": "Ballyferriter",
    "galway/anspideal": "Spiddal",
    "tuam/ancheathruarua": "Carraroe",
}


def arrival_hint(history, target):
    days = Counter()
    for sunday, stamp in history.items():
        try:
            issue = date.fromisoformat(sunday)
            when = datetime.fromisoformat(stamp)
            if not when.tzinfo or issue.weekday() != 6 or not 0 <= (target - issue).days < 56:
                continue
            offset = (when.astimezone(ZoneInfo("Europe/Dublin")).date() - issue).days
            if 0 <= offset <= 6:
                days[offset] += 1
        except (ValueError, TypeError):
            continue
    if not days:
        return ""
    offset, count = days.most_common(1)[0]
    total = sum(days.values())
    if count < 3 or count * 4 < total * 3:
        return ""
    day = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")[offset]
    return f"Usually found on {day} ({count} of {total} recent issues)"


def add_history(rows, repo):
    from harvester.parish_aliases import COMBINED_DISPLAY_NAMES
    try:
        log = json.loads((repo / "parishes/arrival_log.json").read_text())
        target = date.fromisoformat(json.loads((repo / "parishes/parish_status.json").read_text())["target_date"])
    except (OSError, ValueError, KeyError, TypeError):
        log, target = {}, None
    for row in rows:
        path = row[2].removeprefix("/parishes/").removesuffix(".html")
        key = Path(path).name
        synonyms = [LOCAL_NAMES.get(path, ""), COMBINED_DISPLAY_NAMES.get(key, "")]
        row.append(" ".join(s for s in synonyms if s and s != row[0]))
        row.append(arrival_hint(log.get(key, {}), target) if target else "")
