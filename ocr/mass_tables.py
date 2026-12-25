"""Lists of Masses that are printed as a table: whose hour is whose.

A PDF keeps a table's columns apart, and often in the order in which somebody filled them in. On 61 pages of 20/12/2026 the reader got a pile of hours,
then a pile of churches or names ("5pm / 7pm / 9pm / Caherdaniel / The Glen"). Where such a pile is left, the table's printed lines tell which cells
make a row, and within a row the height of the lines tells which name stands beside which hour.
"""

from __future__ import annotations

import re
from collections import Counter

_TIME = re.compile(r"\d{1,2}(?:[.:]\s?\d\d)?\s*(?:am|pm|a\.\s?m\.?|p\.\s?m\.?|noon|midday|midnight|[ri]\.?\s?n\.?)(?![a-z])|(?<![€£\d.,])\d{1,2}[.:]\d\d(?![\d,])", re.I)
_DAY = re.compile(
    r"(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?(?![a-z])|\d{1,2}\s?(?:st|nd|rd|th)(?=\W|$|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|"
    r"(?:dec(?:ember)?|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?)(?![a-z])|"
    r"20\d\d|christmas (?:eve|day)|new year.?s (?:eve|day)|"
    r"(?:an|dé|dia)\s(?:h?aoine|domhna(?:ch|igh)|luai?n|mh?áirt|ch?éadaoin|sathai?rn)|(?:an\s)?d[ée]ardaoin|\d{1,2}ú|(?:na\s)?nollaig|(?:mí\s)?eanáir", re.I)
_LITTLE = re.compile(r"\b(?:and|vigil|mass(?:es)?|noon|of|the|at|\d{1,2})\b|\W", re.I)


def kind(text: str) -> str:
    """T: nothing but hours. D: nothing but a day. B: both. "-": anything else."""
    text = text.strip().lstrip("#").strip()
    if not text or len(text) > 44:
        return "-"
    without_time = _TIME.sub(" ", text)
    without_day = _DAY.sub(" ", without_time)
    if _LITTLE.sub("", without_day):
        return "-"
    time, day = without_time != text, without_day != without_time
    return "B" if time and day else "T" if time else "D" if day else "-"


def piles(lines: list[str]) -> int:
    """How many lines stand in piles of hours or days: three or more in a row with nobody beside them."""
    count, row = 0, ""
    for mark in [*(kind(line) for line in lines), "-"]:
        if mark in "TDB":
            row += mark
            continue
        if len(row) >= 3 and re.search(r"TT|DD", row):
            count += len(row)
        row = ""
    return count


def lists(lines: list[str]) -> int:
    """How many lines stand in lists of four or more like "Sat 7pm / Sun 10.30am": many are complete, others have lost their names."""
    return sum(len(run) for run in re.findall(r"B{4,}", "".join("-" if "mass" in line.lower() else kind(line) for line in lines)))


def worth_a_look(blocks: list[list[dict]], lines: list[str]) -> bool:
    """Is there a pile, a list "Sat 7pm / Sun 10.30am / Sun 12.30pm" whose names may stand elsewhere, or a table with several hours side by side?"""
    if lists(lines):
        return True
    hours = sorted((row for rows in blocks for row in rows if row["level"] and kind(row["text"]) in "TB"), key=_middle)
    side_by_side = sum(_beside(a, b) and b["x0"] != a["x0"] for a, b in zip(hours, hours[1:]))
    return side_by_side >= 3


def day_over_hour(rows: list[dict]) -> list[dict]:
    """"Sun 20th Dec" over "10am" is one entry of a list, at the height of the day (Monaleen): the names beside it begin there."""
    out: list[dict] = []
    for row in rows:
        last = out[-1] if out else None
        if last and kind(last["text"]) == "D" and kind(row["text"]) == "T" and abs(row["y0"] - last["y1"]) < 0.5 * row["size"] and row["x0"] < last["x1"]:
            out[-1] = {**last, "text": f"{last['text']} {row['text']}", "x1": max(last["x1"], row["x1"])}
        else:
            out.append(row)
    return out


def _middle(row: dict) -> float:
    return (row["y0"] + row["y1"]) / 2


def _beside(a: dict, b: dict) -> bool:
    return abs(_middle(a) - _middle(b)) < 0.6 * min(a["y1"] - a["y0"], b["y1"] - b["y0"])


_OPEN = re.compile(r"(?:[,&-]|\b(?:and|of|the|for|to|in|at|from|with|née|nee))$", re.I)
_COMPLETE = re.compile(r"(?:[.:;)]|\bR\.?I\.?P\.?)$", re.I)


def _joined(rows: list[dict], wide: float) -> list[dict]:
    """The lines of one cell, *wide* points across; a line that was broken because the cell ended goes on in one piece. Two names stay two lines."""
    out: list[dict] = []
    for row in rows:
        last = out[-1] if out else None
        if last and kind(row["text"]) == "-" == kind(last["text"]) and (
            _OPEN.search(last["text"]) or row["text"][:1].islower() or row["text"][:1] == "&"
            or not _COMPLETE.search(last["text"]) and row["y0"] - last["y1"] < 0.35 * last["size"] and last["x1"] - last["x0"] + 0.25 * last["size"] + row["word"] > wide - 8
        ):
            out[-1] = {**last, "text": f"{last['text']} {row['text']}", "x0": row["x0"], "x1": row["x1"], "y1": row["y1"]}
        else:
            out.append(row)
    return out


def _text(rows: list[dict]) -> str:
    return " ".join(row["text"] for row in rows)


def _line(rows: list[dict]) -> dict:
    return {**rows[0], "text": _text(rows), "heading": False, "level": False, "cells": max(2, len(rows))}


_WEEKDAY = re.compile(r"(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?\b", re.I)


_MONTH = re.compile(r"\b(?:dec|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|nollaig)", re.I)
_FEAST = re.compile(r"christmas|new year|nollag", re.I)


def _one_day(rows: list[dict]) -> list[dict]:
    """"Christmas" over "Eve", or "Wednesday" over "23rd" over "December", in a narrow column of days is one day."""
    out: list[dict] = []
    for row in rows:
        if out and re.fullmatch(r"(?:eve|day)\.?:?", row["text"], re.I) and re.search(r"\bchristmas$", out[-1]["text"], re.I):
            christmas = out.pop()
            row = {**christmas, "text": f"{christmas['text']} {row['text']}"}
        last, text = out[-1]["text"] if out else "", row["text"]
        if kind(last) == "D" == kind(text) and not _WEEKDAY.search(text) and not _FEAST.search(last) and (
            _FEAST.search(text) or not re.search(r"\d", last) and re.search(r"\d", text) or not _MONTH.search(last) and _MONTH.search(text)
        ):
            out[-1] = {**out[-1], "text": f"{last} {text}"}  # it stays at the height of its first line, where the hour is
        else:
            out.append(row)
    return out


def _dated(rows: list[dict]) -> bool:
    """Does a cell name a weekday of its own? "19th Dec" beside "Saturday" is one day in two cells, and "Christmas Eve" beside an hour what the Mass is."""
    return any(kind(row["text"]) in "DB" and "mass" not in row["text"].lower() and _WEEKDAY.search(row["text"]) for row in rows)


def _an_hour(row: dict) -> bool:
    """"9.30am", "Sunday 9.30am" or "9.30am Shraheens"."""
    return kind(row["text"]) in "TB" or len(row["text"]) < 30 and bool(_TIME.match(row["text"]))


def _hours(rows: list[dict]) -> int:
    return sum(map(_an_hour, rows))


def _with_remarks(cells: list[tuple[list[dict], float]], anchor: int) -> list[tuple[list[dict], float]]:
    """"*Tom Brosnan, Truskey West | Anniversary": what stands right of the names, line by line, belongs to the names (Bearna)."""
    after = range(anchor + 1, len(cells))
    main = max(after, key=lambda n: sum(len(row["text"]) for row in cells[n][0]), default=anchor)
    if main == anchor or main == len(cells) - 1 or len(cells[main][0]) < 2:
        return cells
    names = [dict(row) for row in cells[main][0]]
    for rows, _ in cells[main + 1 :]:
        for row in rows:
            own = next((name for name in names if _beside(name, row)), None)
            if own is None:
                return cells
            own["text"] = f"{own['text']} {row['text']}"
            own["word"] = 0.0
    return [*cells[:main], (names, float("inf"))]


def _read_row(cells: list[tuple[list[dict], float]], many: bool = False) -> list[dict] | None:
    """One row of a table, its cells from left to right (each with its width): the lines as they are to be read. None: it cannot be told.
    *many*: the cells are the columns of a whole list that has no lines between its rows."""
    cells = [cell for cell in cells if cell[0]]
    # A column of hours may have the church below each hour ("7.30pm / Vigil St Mary's").
    timed = [n for n, (rows, _) in enumerate(cells)
             if _hours(rows) and (_hours(rows) >= 0.6 * len(rows) or n < len(cells) - 1 and max(len(row["text"]) for row in rows) < 25)]
    if len(cells) < 2 or not (timed or any(kind(row["text"]) == "D" for row in cells[0][0])):
        return [row for rows, _ in cells for row in rows]
    if len(timed) > 1:  # "Fri. | 9am | Tom Manton | 11am, 6pm | Anna Horan, Julia Martin": two lists for one day
        if many:
            return None
        parts, day = [], cells[: timed[0]]
        for n, end in zip(timed, [*timed[1:], len(cells)]):
            part = _read_row([*day, *cells[n:end]])
            if part is None:
                return None
            parts, day = parts + part, []
        return parts
    if any(_hours(rows) for n, (rows, _) in enumerate(cells) if n not in timed):
        return None  # hours among the names: that column is a list of its own
    cells = _with_remarks(cells, timed[0] if timed else 0)
    if all(len(rows) == 1 for rows, _ in cells):
        return [_line([rows[0] for rows, _ in cells])]
    if not timed or _hours(cells[timed[0]][0]) <= 1:  # one Mass, whatever stands beside it belongs to it
        rows, first = [_joined(rows, wide) for rows, wide in cells], []
        hour = next((row for row in cells[timed[0]][0] if _an_hour(row)), None) if timed and 0 < timed[0] < len(cells) - 1 else None
        names = cells[-1][0]
        if hour and not _beside(hour, names[0]) and _beside(cells[0][0][0], names[0]) and any(_beside(hour, name) for name in names):
            # "Tuesday | No Mass." over "7.00 - 8.00pm | Adoration": the first line has no hour.
            k = next(k for k, name in enumerate(names) if _beside(hour, name))
            first = [_line([*rows[0], *_joined(names[:k], cells[-1][1])])]
            rows = [*rows[1:-1], _joined(names[k:], cells[-1][1])]
        return [*first, _line([row for part in rows[:-1] for row in part] + rows[-1][:1]), *({**row, "level": False} for row in rows[-1][1:])]
    anchor = timed[0]
    before: list[dict] = []
    title: list[dict] = []
    heads: list[list[dict]] = []  # what stands on one line left of the names: "Sun 20th" and "10am", or only one of them
    left = [(row, n) for n, (rows, _) in enumerate(cells) if n <= anchor for row in (_one_day(rows) if n < anchor else rows)]
    hours = [row for row, n in left if n == anchor and _an_hour(row)]
    for n, (rows, right) in enumerate(cells[:anchor]):
        own = _one_day(rows)
        if not many and len(own) <= 3 and sum(any(_beside(row, hour) for hour in hours) for row in own) < len(hours):
            before.append(_line(_joined(rows, right)))  # "Thursday 24th December / Christmas Eve" beside three hours
            left = [(row, k) for row, k in left if k != n]
    for row, n in sorted(left, key=lambda pair: (_middle(pair[0]), pair[1])):
        if heads and (any(_beside(row, part) for part in heads[-1]) or n == anchor and kind(row["text"]) == "-" and not _TIME.match(row["text"]) or kind(row["text"]) == "T"
                      and any(kind(part["text"]) == "D" and part["x1"] > row["x0"] and row["y0"] - part["y1"] < 0.5 * row["size"] for part in heads[-1])
                      and not _hours(heads[-1])):  # the hour below its day in one column (Monaleen), the church below its hour
            heads[-1].append(row)
        else:
            heads.append([row])
    names: list[list[list[dict]]] = [[[] for _ in cells] for _ in heads]
    for n, (rows, right) in enumerate(cells):
        if n <= anchor:
            continue
        level = [next((k for k, head in enumerate(heads) if any(_beside(row, part) for part in head)), None) for row in rows]
        if all(k is None for k in level) and not many:
            before.append(_line(_joined(rows, right)))  # "Christmas Day Masses" in the middle beside two hours
            continue
        over = next((k for k, place in enumerate(level) if place is not None), len(level))
        if over:
            if many or len({k for k in level if k is not None}) < len(hours):
                return None  # names above the first hour: the hours stand in the middle of their names
            title += _joined(rows[:over], right)  # "Christmas Eve Vigil Mass" over the churches and their hours
        at = 0
        for row, k in zip(rows[over:], level[over:]):
            at = k if k is not None else at
            names[at][n].append(row)
    out = ([_line(before)] if before else []) + [{**row, "level": False} for row in title]
    for head, parts in zip(heads, names):
        rest = [_joined(rows, cells[n][1]) for n, rows in enumerate(parts) if rows]
        out.append(_line([*sorted(head, key=lambda row: (_middle(row) > _middle(head[0]) + 0.6 * row["size"], row["x0"])), *(rows[0] for rows in rest)]))
        out += [{**row, "level": False} for rows in rest for row in rows[1:]]
    return out


def _by_church(rows: list[list[tuple[list[dict], float]]]) -> list[dict] | None:
    """A table with a church over each column and the days down its side: "Sunday 27th December: Saul 9.30am, Kilclief 11am". None: it is no such table."""
    if len(rows) < 3:
        return None
    names = [_text(_joined(cell, wide)) for cell, wide in rows[0]]
    body = rows[1:]
    while len(body) > 2 and not (names[0] and _text(body[0][0][0])) and not any(_TIME.search(_text(cell)) for cell, _ in body[0]):
        names = [f"{name} {_text(cell)}".strip() for name, (cell, _) in zip(names, body.pop(0))]  # its heading is two rows high
    down = [bool(_DAY.search(_text(row[0][0]))) for row in body]
    timed = [n for n in range(1, len(names)) if sum(bool(_TIME.search(_text(row[n][0]))) for row in body) >= 0.1 * len(body)]
    churches = [n for n, name in enumerate(names) if n and name and kind(name) == "-" and len(name) < 60 and not _TIME.search(name)]
    if len(names) < 3 or len(timed) < 2 or not all(row[0][0] for row in body) or max(len(_text(cell)) for row in body for cell, _ in row) > 160:
        return None
    # Or the churches down the side, and a day over each column: "Ayrfield: Christmas Vigil Thursday 24th December 6.30 pm, ..."
    days_on_top = not any(down) and not _DAY.search(names[0]) and all(_WEEKDAY.search(name) or _FEAST.search(name) for name in names[1:]) and len(timed) == len(names) - 1
    if not days_on_top and (len(rows) < 4 or len(churches) < len(names) - 1 or sum(down) < 0.7 * len(body)):
        return None
    out = [_line([row for cell, _ in rows[0] for row in cell])]
    for row in body:
        parts = [(names[n], _joined(cell, right)) for n, (cell, right) in enumerate(row) if n and re.search(r"\w", _text(cell))]
        day, first = _text(row[0][0]), row[0][0][:1]
        if all(kind(_text(cell)) == "T" for _, cell in parts):
            said = ", ".join(f"{name} {_text(cell)}" for name, cell in parts)
            out.append({**_line(first), "text": f"{day}: {said}" if said else day})
            continue
        out.append({**_line(first), "text": day})
        out += [{**_line(cell), "text": f"{name}: {_text(cell)}"} for name, cell in parts]
    return out


def _grid(table, blocks: list[list[dict]], gone: dict[int, int]) -> tuple[list[list[tuple[list[dict], float]]], list[dict]] | None:
    """The lines of a table by row and column, and the printed lines that they are. The row with the most words in it says where the columns are."""
    x0, y0, x1, y1 = table.bbox
    inside = [row for rows in blocks for row in rows
              if id(row) not in gone and row["level"] and x0 - 1 <= (row["x0"] + row["x1"]) / 2 <= x1 + 1 and y0 - 1 <= _middle(row) <= y1 + 1]
    bands = []
    for table_row in table.rows:
        boxes = [box for box in table_row.cells if box]
        if boxes:
            bands.append((min(box[1] for box in boxes), min(box[3] for box in boxes), boxes))
    if not inside or not bands:
        return None

    def full(boxes):
        return [box for box in boxes if any(box[0] - 1 <= (row["x0"] + row["x1"]) / 2 <= box[2] + 1 and box[1] - 1 <= _middle(row) <= box[3] + 1 for row in inside)]

    # The row with the most cells says where the columns are; where some of those are only slivers between double lines, the one with the most words.
    wide = max(([box for box in boxes if box[2] - box[0] >= 12] for _, _, boxes in bands), key=len)
    for columns in (wide, max((full(boxes) for _, _, boxes in bands), key=len)):
        found = _by_columns(columns, bands, inside, x0, x1, y0, y1)
        if found:
            return found
    return None


def _by_columns(columns: list, bands: list, inside: list[dict], x0: float, x1: float, y0: float, y1: float):
    """The grid of ``_grid`` when these are its columns. None when the lines of the page say that they are not."""
    if len(columns) < 2:
        return None
    edges = [x0, *((a[2] + b[0]) / 2 for a, b in zip(columns, columns[1:])), x1]
    if any(b <= a for a, b in zip(edges, edges[1:])):
        return None
    cut = sum(not any(top - 0.35 * (row["y1"] - row["y0"]) <= row["y0"] and row["y1"] <= bottom + 0.35 * (row["y1"] - row["y0"]) for top, bottom, _ in bands) for row in inside)
    if cut > 0.1 * len(inside):  # these lines belong to something else on the page: the whole is one row, told by the height of its words
        bands = [(y0, y1, [])]
    grid, taken = [], []

    def column(x: float) -> int:
        return next((n for n in range(len(columns)) if x <= edges[n + 1]), len(columns) - 1)

    def pieces(row: dict) -> list[tuple[int, dict]]:
        """The row with its column, or its parts when it is one printed line across several cells. Nothing when a word lies on the edge of a cell."""
        n = column((row["x0"] + row["x1"]) / 2)
        if edges[n] - 4 <= row["x0"] and row["x1"] <= edges[n + 1] + 4:
            return [(n, row)]
        words: list[tuple[int, str, float, float]] = []
        for word in re.finditer(r"\S+", "".join(char for char, _, _ in row["chars"])):
            own = row["chars"][word.start() : word.end()]
            x0, x1 = own[0][1], own[-1][2]
            n = column((x0 + x1) / 2)
            if x0 < edges[n] - 2 or x1 > edges[n + 1] + 2:
                return []
            words.append((n, word.group(), x0, x1))
        out = []
        for n in sorted({n for n, *_ in words}):
            own = [word for word in words if word[0] == n]
            out.append((n, {**row, "text": " ".join(word[1] for word in own), "x0": own[0][2], "x1": own[-1][3], "word": own[0][3] - own[0][2]}))
        return out

    across = 0
    for top, bottom, _ in bands:
        cells: list[tuple[list[dict], float]] = [([], edges[n + 1] - edges[n]) for n in range(len(columns))]
        outside = 0
        for row in sorted((row for row in inside if top - 1 <= _middle(row) < bottom), key=lambda row: (round(_middle(row)), row["x0"])):
            found = pieces(row)
            outside += not found
            for n, piece in found:
                cells[n][0].append(piece)
                if not taken or taken[-1] is not row:
                    taken.append(row)
        if not any(rows for rows, _ in cells):
            continue
        across += outside
        day = cells[0][0]
        if grid and day and grid[-1][0][0] and _dated(grid[-1][0][0]) and all(re.fullmatch(r"\W*(?:christmas|eve|day|new year.?s?|\W)+", row["text"], re.I) for row in day):
            grid[-1] = [(above + rows, wide) for (above, wide), (rows, _) in zip(grid[-1], cells)]  # "Thurs 24th" over "Christmas Eve"
        else:
            grid.append(cells)
    # Lines that run across the columns belong to a box below the table. Among its rows they say that these are not its columns.
    return (grid, taken) if grid and across <= max(1, 0.05 * len(taken)) else None


def _two_ways(grid: list[list[tuple[list[dict], float]]]) -> bool:
    """Do the names begin beside their hour in one row, and above it in the next? Then the lines found are not the borders of these rows."""
    beside = above = 0
    for cells in grid:
        hours = [row for rows, _ in cells for row in rows if kind(row["text"]) in "TB"]
        names = max((rows for rows, _ in cells), key=lambda rows: sum(len(row["text"]) for row in rows))
        if len(hours) == 1 and len(names) > 1 and hours[0] not in names:
            beside += _beside(names[0], hours[0])
            day = cells[0][0]  # beside the first name while the hour is lower: that first line has no hour (Clontibret)
            above += _middle(names[0]) < _middle(hours[0]) - 0.6 * (hours[0]["y1"] - hours[0]["y0"]) and not (day and _beside(day[0], names[0]))
    return beside > 0 and above > 0


def printed_tables(page) -> list:
    """The tables whose lines are printed on the page (0.3 to 1.8 seconds).

    Never the ones that PyMuPDF guesses from the layout when its extra package is there: those borders are not on the page, and for Whitehall
    they lay one line too high, so that every hour got the names of the Mass before it."""
    import contextlib
    import io

    with contextlib.redirect_stdout(io.StringIO()):
        try:
            return page.find_tables(use_layout=False).tables
        except TypeError:  # a version without that guess
            return page.find_tables().tables


def at_their_place(blocks: list[list[dict]], tables: list, high: float) -> list[list[dict]]:
    """A PDF often keeps its tables after all the text. A table of days or hours comes after what is printed right above it, its heading (Ovens)."""
    for table in tables:
        x0, y0, x1, y1 = table.bbox
        inside = [sum(x0 - 2 <= (row["x0"] + row["x1"]) / 2 <= x1 + 2 and y0 - 2 <= _middle(row) <= y1 + 2 for row in rows) for rows in blocks]
        own = [n for n, rows in enumerate(blocks) if rows and inside[n] == len(rows)]
        if y1 - y0 > 0.4 * high or any(0 < count < len(rows) for count, rows in zip(inside, blocks)):
            continue
        if sum(bool(_TIME.search(row["text"]) or _DAY.search(row["text"])) for n in own for row in blocks[n]) >= 2:
            blocks = below_its_heading(blocks, own, (x0, y0, x1, y1))
    return blocks


def _side(rows: list[dict]) -> tuple[float, float]:
    return (rows[0]["area"][0], rows[0]["area"][2]) if "area" in rows[0] else (min(row["x0"] for row in rows), max(row["x1"] for row in rows))


def _in_one_column(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return min(a[1], b[1]) - max(a[0], b[0]) > 0.4 * min(a[1] - a[0], b[1] - b[0])


def _top(rows: list[dict]) -> float:
    return rows[0]["area"][1] if "area" in rows[0] else min(row["y0"] for row in rows)


def _bottom(rows: list[dict]) -> float:
    return rows[0]["area"][3] if "area" in rows[0] else max(row["y1"] for row in rows)


def _whole(rows: list[dict]) -> bool:
    return bool(rows) and all(row["level"] or "area" in rows[0] for row in rows)


def below_its_heading(blocks: list[list[dict]], own: list[int], box: tuple[float, float, float, float]) -> list[list[dict]]:
    """*blocks* with those numbered *own*, which stand in *box*, moved to where they are printed when the order goes elsewhere in between."""
    x0, y0, x1, y1 = box
    size = blocks[own[0]][0]["size"]
    follows = blocks[own[-1] + 1] if own[-1] + 1 < len(blocks) else []
    if _whole(follows) and _in_one_column((x0, x1), _side(follows)) and -3 < _top(follows) - y1 < 3 * size:
        return blocks  # the order goes on right below it: this table is in its place
    above = [n for n, rows in enumerate(blocks) if n not in own and _whole(rows) and _bottom(rows) <= y0 + 3 and _in_one_column((x0, x1), _side(rows))]
    nearest = max(above, key=lambda n: _bottom(blocks[n]), default=None)
    if nearest is None or y0 - _bottom(blocks[nearest]) > 3 * blocks[nearest][-1]["size"]:
        return blocks
    between = blocks[nearest + 1 : own[0]]
    if own[0] > nearest and not any(rows and (_top(rows) > y1 - 2 or _bottom(rows) < _top(blocks[nearest])) for rows in between):
        return blocks
    moved = [blocks[n] for n in own]
    return [part for n, rows in enumerate(blocks) if n not in own for part in ([rows, *moved] if n == nearest else [rows])]


def headings_to_their_text(blocks: list[list[dict]]) -> list[list[dict]]:
    """A heading in a box of its own goes to the list of hours printed below it when the PDF goes on elsewhere, and the headings above it go
    with it: "Ballinora Parish", "Fr. John Collins", "Mass Times", "Mon: 10am ..."."""
    lists = [rows for rows in blocks if _whole(rows) and ("area" in rows[0] or sum(kind(row["text"]) in "TBD" for row in rows) >= max(2, 0.6 * len(rows)))]
    lone = [rows for rows in blocks if _whole(rows) and len(rows) <= 3 and "area" not in rows[0]
            and all(row["heading"] or row["text"].isupper() and not re.search(r"\d", row["text"]) for row in rows)]
    for head in sorted(lone, key=_bottom, reverse=True):
        at = next(n for n, rows in enumerate(blocks) if rows is head)
        side, bottom, size = _side(head), _bottom(head), head[-1]["size"]

        def below(rows: list[dict]) -> bool:
            return _whole(rows) and _top(rows) > bottom - 0.4 * size and _in_one_column(side, _side(rows))

        after = blocks[at + 1] if at + 1 < len(blocks) else []
        if below(after) or _whole(after) and -0.4 * size < _top(after) - bottom < 3 * size:
            continue  # it goes on below it, or in the next column at that height
        text = min((rows for rows in blocks if rows is not head and below(rows)), key=_top, default=None)
        if text is None or _top(text) - bottom > 2 * size or not any(text is rows for rows in lists):
            continue
        lists.append(head)
        blocks = [rows for rows in blocks if rows is not head]
        to = next(n for n, rows in enumerate(blocks) if rows is text)
        blocks.insert(to, head)
    return blocks


def in_rows(tables: list, blocks: list[list[dict]]) -> tuple[list[list[dict]], bool]:
    """*blocks* (the page's printed lines) with every table of hours read row by row, and whether one had a church over each column.
    A table that is the page's own layout stays as it is."""
    gone: dict[int, int] = {}
    put: dict[int, list[dict]] = {}
    churches = False
    for number, table in enumerate(tables):
        found = _grid(table, blocks, gone)
        if found is None:
            continue
        grid, taken = found
        many = len(grid) == 1  # a whole list without lines between its rows
        if any(len(rows) > (60 if many else 14) for cells in grid for rows, _ in cells) or sum(kind(row["text"]) in "TBD" for cells in grid for rows, _ in cells for row in rows) < 3:
            continue
        heading = [_text(rows) for rows, _ in grid[0]]
        if _two_ways(grid) or len(heading) > 2 and all(kind(text) == "D" for text in heading):
            continue  # with a day over every column it is a week's table: text_extract._week_tables reads those
        lines = _by_church(grid)
        churches = churches or lines is not None
        if lines is None:
            # Two weeks or two churches side by side, each with its own days: one list is read to its end, then the next (Falcarragh, Beaumont).
            starts = [0]
            for n in range(1, len(grid[0])):
                if any(_dated(cells[n][0]) and any(_dated(cells[k][0]) for k in range(starts[-1], n)) for cells in grid):
                    starts.append(n)
            lines = []
            for start, end in zip(starts, [*starts[1:], len(grid[0])]):
                for cells in grid:
                    own = [row for rows, _ in cells[start:end] for row in rows]
                    read = _read_row(cells[start:end], many)
                    if many and read is None:
                        lines = []
                        break
                    lines += read if read is not None and Counter(_text(read).split()) == Counter(_text(own).split()) else own
                else:
                    continue
                break
            if not lines:
                continue
        for row in taken:
            gone[id(row)] = number
        put[number] = lines
    return _put(blocks, gone, put), churches


def _put(blocks: list[list[dict]], gone: dict[int, int], put: dict[int, list[dict]]) -> list[list[dict]]:
    """The new lines of each table where its first printed line stood."""
    printed: dict[int, list[dict]] = {}
    for row in (row for rows in blocks for row in rows if id(row) in gone):
        printed.setdefault(gone[id(row)], []).append(row)
    out: list[list[dict]] = []
    done: set[int] = set()
    for rows in blocks:
        rest: list[dict] = []
        for row in rows:
            number = gone.get(id(row))
            if number is None:
                rest.append(row)
            elif number not in done:
                done.add(number)
                own = printed[number]
                area = (*_side(own), _top(own), max(one["y1"] for one in own))
                out += [rest, [{**line, "area": (area[0], area[2], area[1], area[3])} if n == 0 else line for n, line in enumerate(put[number])]]
                rest = []
        out.append(rest)
    return [rows for rows in out if rows]


def in_columns(blocks: list[list[dict]]) -> list[list[dict]]:
    """The same for a list without printed lines: a column of hours, the days left of it, churches and names right of it, told by where they stand."""
    rows = [row for block in blocks for row in block if row["level"]]
    hours = [row for row in rows if kind(row["text"]) in "TBD"]
    gone: dict[int, int] = {}
    put: dict[int, list[dict]] = {}
    for first in sorted((row for row in hours if kind(row["text"]) in "TB"), key=lambda row: (row["x0"], row["y0"])):
        if id(first) in gone:
            continue
        band = [row for row in hours if id(row) not in gone and row["x0"] < first["x1"] and row["x1"] > first["x0"]]
        band = _one_list(sorted(band, key=_middle), first)
        if sum(kind(row["text"]) in "TB" for row in band) < 4:
            continue
        for part in _at_headings(band, rows):
            if sum(kind(row["text"]) in "TB" for row in part) < 2:
                continue
            found = _beside_the_hours(part, [row for row in rows if id(row) not in gone], first["size"])
            if found:
                own, read = found
                for row in own:
                    gone[id(row)] = id(part[0])
                put[id(part[0])] = read
    return _put(blocks, gone, put)


def _at_headings(band: list[dict], rows: list[dict]) -> list[list[dict]]:
    """A column of hours, cut where a heading or a line of text runs across it: the hours below it are another church's (Whitehall's chapel)."""
    x0, x1, size = min(row["x0"] for row in band), max(row["x1"] for row in band), band[0]["size"]
    across = [row for row in rows if row not in band and row["x0"] < x1 and (row["heading"] and row["x1"] > x0 or row["x0"] < x0 + 2 * size and row["x1"] > x1 + 2 * size)
              and not any(_beside(row, hour) for hour in band)]
    out = [[band[0]]]
    for last, row in zip(band, band[1:]):
        if any(_middle(last) < _middle(one) < _middle(row) for one in across):
            out.append([])
        out[-1].append(row)
    return out


def _beside_the_hours(band: list[dict], rows: list[dict], size: float) -> tuple[list[dict], list[dict]] | None:
    """The printed lines of the list whose hours are *band*, and the same read row by row. None: it cannot be told, or it is no list."""
    if any(_OPEN.search(other["text"]) and -1 < row["y0"] - other["y1"] < 0.4 * row["size"] and other["x0"] < row["x1"] and other["x1"] > row["x0"]
           for row in band if kind(row["text"]) == "T" for other in rows):
        return None  # "Children's Mass at" over "6.00pm": the hour is the end of a line, not an entry of a list (Portstewart)
    x0, x1, top = min(row["x0"] for row in band), max(row["x1"] for row in band), band[0]["y0"]
    bottom = band[-1]["y1"] + 0.2 * size
    left = [row for row in rows if row["x1"] < x0 + 1 and x0 - row["x0"] < 18 * size and top - 3 * size < _middle(row) < bottom]
    dated = [row for row in left if kind(row["text"]) == "D"]
    if dated and x0 - max(row["x1"] for row in dated) > 5 * size:
        dated = []
    side = (min(row["x0"] for row in dated) - 0.6 * size, max(row["x1"] for row in dated) + 0.6 * size) if dated else (0.0, 0.0)
    days = sorted((row for row in left if side[0] <= row["x0"] and row["x1"] <= side[1]
                   and (kind(row["text"]) == "D" or any(_beside(row, one) for one in band))), key=_middle)
    top = min(top, *(row["y0"] for row in days)) if days else top
    # "10.30 - 12 noon: Exposition of the Blessed Sacrament" begins in the column of hours and says all in one line.
    band = sorted([*band, *(row for row in rows if row not in band and x0 - 1 <= row["x0"] < x1 and top < _middle(row) < bottom and _TIME.match(row["text"]))], key=_middle)
    cells = [(days, float("inf"))] if days else []
    cells.append((band, float("inf")))
    right = x1
    while len(cells) - bool(days) < 3:  # a church, then the names
        start = min((row["x0"] for row in rows if row["x0"] > right - 1 and top - size < _middle(row) < bottom
                     and any(_beside(row, one) for one in band)), default=None)
        if start is None or start - right > 5 * size:
            break
        aligned = sorted((row for row in rows if abs(row["x0"] - start) < 0.6 * size and _middle(row) > top - 0.6 * size), key=_middle)
        column = [row for row in aligned if _middle(row) < bottom]
        for row in aligned[len(column) :]:  # the last Mass has more names than one
            if row["y0"] - column[-1]["y1"] > 0.5 * size:
                break
            column.append(row)
        timed = [one for one in band if kind(one["text"]) in "TB"]
        level = [row for row in column if any(_beside(row, one) for one in band)]
        if sum(kind(row["text"]) == "T" for row in level) > 0.4 * len(level):
            return None  # "Ayrfield 6.30 pm 10.30 am": hours for two days side by side
        there = sum(any(_beside(row, one) for row in column) for one in timed)
        if (
            there < 0.6 * len(timed) or sum(kind(row["text"]) in "TBD" for row in level) > 0.2 * len(level)  # the next church's days
            or sum(row["text"][:1].islower() for row in level) > 0.1 * len(level)  # running text beside the list
        ):
            break
        right = max(row["x1"] for row in column)
        cells.append((column, float("inf")))  # no border tells whether a line was broken for want of room
        if len(level) < 0.8 * len(column) or right - start > 14 * size:
            break
    if len(cells) < 2 or len(cells) == 2 and days and len(days) < 0.9 * len(band):
        return None
    read = _read_row(cells, many=True)
    own = [row for column, _ in cells for row in column]
    if read is None or Counter(_text(read).split()) != Counter(_text(own).split()) or len({id(row) for row in own}) != len(own):
        return None
    return own, read


def _one_list(rows: list[dict], first: dict, most: float = 14.0) -> list[dict]:
    """The part of a column around *first* without a wide gap in it."""
    at = rows.index(first) if first in rows else 0
    start = end = at
    while start and rows[start]["y0"] - rows[start - 1]["y1"] < most * first["size"]:
        start -= 1
    while end + 1 < len(rows) and rows[end + 1]["y0"] - rows[end]["y1"] < most * first["size"]:
        end += 1
    return rows[start : end + 1]
