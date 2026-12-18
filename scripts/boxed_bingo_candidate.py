"""Report-only printed bingo notice recognition. Never publishes a candidate."""
from datetime import date
import re

NOTICE = re.compile(r"(?:christmas )?bingo", re.I)
PLACE = r"(?P<venue>[A-Za-z][\w’' .-]+?\s+hall)"
DOW = r"(?P<weekday>Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
DAY = r"(?P<day>[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?"
CLOCK = r"(?P<clock>(?:1[0-2]|[1-9])(?:[.:][0-5]\d)?\s*[ap]\.?m\.?)"
BOXED = re.compile(rf"{DOW}\s+{DAY}\s+in\s+{PLACE}", re.I)
START = re.compile(rf"@\s*{CLOCK}(?:\s*\.?\s*all welcome[!.]?)?", re.I)
INLINE_DECEMBER = re.compile(rf"On\s+{DOW}\s+{DAY}\s+December\s+{CLOCK}\s+in\s+{PLACE}", re.I)


def printed_bingo_candidates(page, issue):
    """Return original-page candidates with bounding boxes; no OCR or end-time guesses."""
    import pymupdf as fitz

    lines = sorted(
        [(fitz.Rect(line["bbox"]), "".join(s["text"] for s in line["spans"]).strip())
         for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])],
        key=lambda item: (item[0].y0, item[0].x0),
    )

    def occurrence(m):
        try:
            day = date(issue.year, issue.month, int(m["day"]))
        except ValueError:
            return None
        return day if day.strftime("%A").lower() == m["weekday"].lower() and 0 <= (day-issue).days <= 13 else None

    known = {}
    boxes = []
    for shape in page.get_drawings():
        box = shape["rect"]
        if shape["type"] not in {"s", "fs"} or len(shape["items"]) != 1 or shape["items"][0][0] != "re":
            continue
        if not (24 <= box.height <= 95 and 60 <= box.width <= page.rect.width / 2):
            continue
        boxes.append(box)
    for box in boxes:
        printed = [(b, t) for b, t in lines if t and box.contains(b)]
        if len(printed) != 3 or not NOTICE.fullmatch(printed[0][1]):
            continue
        dated, start = BOXED.fullmatch(printed[1][1]), START.fullmatch(printed[2][1])
        if dated and start and (on := occurrence(dated)):
            ident = on, dated["venue"], start["clock"]
            known[ident] = {"day": on.isoformat(), "venue": dated["venue"], "start": start["clock"].rstrip("."),
                            "proof": [t for _, t in printed], "box": tuple(box), "mode": "printed_box"}
    # A single complete printed date/clock/venue line needs no separate line's clock.
    if issue.month == 12:
        for i, (bounds, text) in enumerate(lines):
            match = INLINE_DECEMBER.fullmatch(text)
            if not match or not (on := occurrence(match)):
                continue
            titles = [(r, t) for r, t in lines[:i] if NOTICE.fullmatch(t)
                      and bounds.x0 <= r.x0 <= r.x1 <= bounds.x1 and abs(r.y1 - bounds.y0) <= 5]
            if len(titles) != 1:
                continue
            title, label = titles[0]
            key = on, match["venue"], match["clock"]
            known[key] = {"day": on.isoformat(), "venue": match["venue"], "start": match["clock"].rstrip("."),
                          "proof": [label, text], "box": tuple(title | bounds), "mode": "one_line"}
    return list(known.values())
