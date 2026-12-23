"""Put one parish's correct paper into this week's published files, without a harvest.

python -m scripts.put_in_parish_paper raphoe drive-1jmslbrliw new.pdf "https://address/it/came/from.pdf" "https://parish.website/"

It takes the place of a wrong paper, or goes in at its A to Z place when the parish had none. Changes the diocese
book (PDF, page map, text pages, diocese page), the parish's own pages, its row in parish_status.json and in the
run report. Refuses a paper that does not prove it is this week's.
  --words FILE  the words of a scanned paper, read by a person (a line "=== page 2" starts the next page)
  --read "..."  what a person saw on the paper that makes it this week's, when the front page has no clear date;
                kept in parishes/read_by_a_person.json so a second run in the same week does not drop the paper

python -m scripts.put_in_parish_paper words raphoe drive-1jmslbrliw words.txt
                only the words of a paper that is already up (its own were missing or rubbish)

python -m scripts.put_in_parish_paper typed raphoe
                after a diocese's pages were read again (every Sunday, ocr-bulletin.yml): a paper that is still up
                gets back the words a person typed for it (parishes/words_by_a_person.json says which papers)

python -m scripts.put_in_parish_paper seen enniskillen "headed 20th December 2026"
                a paper that is already up, read by a person: a later harvest in the same week keeps it
No paid reading. First used for Raphoe, 22/12/2026 (Frank yes).
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

import pypdf
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from harvester.bulletin_freshness import pdf_sha256, pdf_text_sha256, saved_bulletin_issue_date
from harvester.diocese_intro import public_diocese_slug
from harvester.keep_this_week import later_sundays_json, person_read_json, read_papers
from harvester.parish_status import PARISH_STATUS_PATH
from harvester.pdf_compress import lighten
from harvester.report import _pdf_error_page_reason
from harvester.stitcher import _build_parish_header_pdf
from ocr import generate_bulletin_pages as pages_builder
from ocr.bulletin_layout import mark_seen, render_parish_masthead
from ocr.convert_bulletin import build_html_content
from ocr.parish_pages import ocr_html_from_embedded_pdf, write_parish_pages_for_diocese

REPORT_PATH = Path("Bulletins/report.json")
MAST = re.compile(r'<header class="ocr-parish-masthead"[^>]*data-parish-name="([^"]*)"[^>]*>.*?</header>', re.S)
READ_ABOUT = ("Papers a person read and found to be this Sunday's although the front page does not say so clearly. "
              "Written by scripts/put_in_parish_paper.py; a second run in the same week keeps them (harvester/keep_this_week.py).")
TYPED_ABOUT = ("Papers whose words a person typed (a scan the readers could not read well), by exact file. When the pages are read again "
               "the same paper gets those words back (scripts/put_in_parish_paper.py typed DIOCESE).")
PROOFS = {"front_page", "masthead", "weighed", "ocr"}  # ways the paper's own words can date it
LABEL = re.compile(r'(<p class="page-label">Page )(\d+)(</p>)')
INDEX = re.compile(r'(<script type="application/json" id="parish-page-index">)(.*?)(</script>)', re.S)


def make_room(layout: dict, key: str, name: str) -> None:
    """An empty place for a parish that is not in the book: the books run A to Z by name."""
    rows = sorted(layout["parishes"].items(), key=lambda item: item[1]["start_page"])
    at = next((i for i, (_, row) in enumerate(rows) if row["display_name"].casefold() > name.casefold()), len(rows))
    first = rows[at][1]["start_page"] if at < len(rows) else max((row["end_page"] for _, row in rows), default=0) + 1
    rows.insert(at, (key, {"display_name": name, "start_page": first, "end_page": first - 1}))
    layout["parishes"] = dict(rows)


def swap_pages(book: Path, layout: dict, key: str, paper: Path, link: str) -> tuple[int, int, int]:
    """Replace the parish's pages in the book. Returns (first page, old last page, pages added)."""
    row = layout["parishes"][key]
    first, last = row["start_page"], row["end_page"]
    old, new = pypdf.PdfReader(book), pypdf.PdfReader(paper)
    writer = pypdf.PdfWriter()
    for page in old.pages[: first - 1]:
        writer.add_page(page)
    for number, page in enumerate(new.pages):
        page = writer.add_page(page)
        if number == 0:
            size = (float(page.mediabox.width), float(page.mediabox.height))
            head = pypdf.PdfReader(_build_parish_header_pdf(row["display_name"], link, size, colors, canvas))
            page.merge_page(head.pages[0])
    for page in old.pages[last:]:
        writer.add_page(page)
    meta = {k: v for k, v in (old.metadata or {}).items() if isinstance(v, str)}
    if meta:
        writer.add_metadata(meta)
    temp = book.with_suffix(".tmp")
    with temp.open("wb") as stream:
        writer.write(stream)
    temp.replace(book)
    shift = len(new.pages) - (last - first + 1)
    for name, other in layout["parishes"].items():
        if name != key and other["start_page"] > last:
            other["start_page"] += shift
            other["end_page"] += shift
            if other.get("advert_pages"):
                other["advert_pages"] = [n + shift for n in other["advert_pages"]]
    row["end_page"] = last + shift
    return first, last, shift


def swap_text(text: str, name: str, body: str, last: int, shift: int, first: int | None = None, issue: str = "",
              seen: bool = False) -> str:
    """Replace the parish's section, or add it before the next parish's, and renumber the pages after it.

    *seen*: a person read the paper, so its heading carries this Sunday (*issue*) whatever is printed.
    """
    marks = list(MAST.finditer(text))
    close = text.find("</div>", marks[-1].end())
    ends = [m.start() for m in marks[1:]] + [close if close >= 0 else len(text)]
    on = [[int(n[2]) for n in LABEL.finditer(text, m.end(), end)] for m, end in zip(marks, ends)]
    at = [i for i, m in enumerate(marks) if html.unescape(m[1]) == name]
    if first is not None and len(at) != 1:  # the book's name can be longer: "Edgeworthstown (Mostrim)"
        at = [i for i, pages in enumerate(on) if any(first <= n <= last for n in pages)]
    if len(at) > 1 or (not at and first is None):
        raise ValueError(f"{name}: {len(at)} sections in the text")
    if at:
        start, end = marks[at[0]].start(), ends[at[0]]
        head = marks[at[0]][0]
    else:
        nxt = next((i for i, pages in enumerate(on) if pages and pages[0] > last), None)
        start = end = marks[nxt].start() if nxt is not None else ends[-1]
        head = ("" if nxt is not None else "\n<hr>\n") + render_parish_masthead(name, issue)
    if seen:
        head = mark_seen(head, issue)
    renumber = lambda part: LABEL.sub(lambda m: f"{m[1]}{int(m[2]) + (shift if int(m[2]) > last else 0)}{m[3]}", part)
    return renumber(text[:start]) + head + "\n" + body.strip() + "\n<hr>\n" + renumber(text[end:])


def words_html(path: Path) -> str:
    """The words a person read off a scanned paper, laid out like any other paper's."""
    pages = re.split(r"(?m)^=== page \d+ *$\n?", path.read_text(encoding="utf-8"))
    return build_html_content([page.strip().splitlines() for page in pages if page.strip()])


def write_report_row(report_path: Path, key: str, row: dict) -> None:
    """The parish's one row in the run report, as downloaded, with the paper that is now up."""
    raw = report_path.read_text(encoding="utf-8")
    report = json.loads(raw)
    downloaded = report["downloaded"]
    item = next((i for i in downloaded if i.get("parish") == key), None)
    if item is None:  # turned away or not found by the run: it moves to the downloaded papers
        lists = [k for k in ("failed", "stale_rejected", "skipped") if any(i.get("parish") == key for i in report.get(k) or [])]
        if not lists:
            raise ValueError(f"{key}: not among the downloaded papers in {report_path}, nor turned away there")
        for name in lists:
            report[name] = [i for i in report[name] if i.get("parish") != key]
            if name in report.get("summary", {}):
                report["summary"][name] = len(report[name])
        item = {"parish": key, "display_name": row.get("display_name") or key}
        downloaded.append(item)
        if "downloaded" in report.get("summary", {}):
            report["summary"]["downloaded"] = len(downloaded)
    fields = ("url", "bulletin_date", "bulletin_date_uk", "file_bytes", "last_pdf_sha256", "last_pdf_text_sha256",
              "last_pdf_week", "last_pdf_first_seen")
    item.update({f: row[f] for f in fields if row.get(f)}, file=f"{key}.pdf", file_type="pdf")
    if row.get("read_by_a_person"):
        item["second_look"] = f"read by a person: {row['read_by_a_person']}"
    report_path.write_text(json.dumps(report, ensure_ascii=raw.isascii(), indent=2) + ("\n" if raw.endswith("\n") else ""),
                           encoding="utf-8")


def note_read(target: date, key: str, paper: Path | str, why: str, path: Path) -> None:
    """Write down which paper a person read (the file, or its fingerprint), and what they saw. Only the week in hand is kept."""
    held = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    week = held.get(target.isoformat(), {})
    week[key] = {"sha256": paper if isinstance(paper, str) else pdf_sha256(paper), "why": why}
    path.write_text(json.dumps({"about": READ_ABOUT, target.isoformat(): dict(sorted(week.items()))},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def seen(key: str, why: str, status_path: Path = PARISH_STATUS_PATH) -> None:
    """A paper that is already up and that a person read: a later harvest in the same week keeps it, whatever its lines look like."""
    status = json.loads(status_path.read_text(encoding="utf-8"))
    row, week = status["parishes"][key], status["target_date"]
    if row.get("outcome") != "ok" or row.get("last_pdf_week") != week or not row.get("last_pdf_sha256"):
        raise ValueError(f"{key}: no paper of {week} is up")
    note_read(date.fromisoformat(week), key, row["last_pdf_sha256"], why, person_read_json(status_path))
    print(f"{key}: read by a person")


def typed_json(status_path: Path) -> Path:
    return status_path.with_name("words_by_a_person.json")


def note_typed(diocese: str, key: str, sha256: str, path: Path) -> None:
    """Write down whose paper has its words from a person (by exact file), so that a later run does not lose them."""
    held = json.loads(path.read_text(encoding="utf-8")).get("papers", {}) if path.is_file() else {}
    held = {sha: whose for sha, whose in held.items() if whose != f"{diocese}/{key}"} | {sha256: f"{diocese}/{key}"}
    path.write_text(json.dumps({"about": TYPED_ABOUT, "papers": dict(sorted(held.items(), key=lambda i: i[1]))},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def words_on_page(page: str, name: str) -> str:
    """One parish's words as they stand in a diocese's text page, its own pages numbered from 1; '' when it is not there once."""
    marks = list(MAST.finditer(page))
    at = [i for i, m in enumerate(marks) if html.unescape(m[1]) == name]
    if len(at) != 1:
        return ""
    end = marks[at[0] + 1].start() if at[0] + 1 < len(marks) else page.find("</div>", marks[at[0]].end())
    part = re.sub(r"\s*<hr>\s*$", "", page[marks[at[0]].end():end].strip())
    first = LABEL.search(part)
    return LABEL.sub(lambda m: f"{m[1]}{int(m[2]) - int(first[2]) + 1}{m[3]}", part) if first else ""


def _page_that_was_up(diocese: str, docs: Path) -> str:
    """The diocese's text page as last published. The run that reads the pages again has cleared last week's away by now."""
    git = lambda *what: subprocess.run(["git", *what], capture_output=True, text=True, encoding="utf-8").stdout  # noqa: E731
    dated = re.compile(rf"{re.escape(f'{docs.as_posix()}/bulletins/{diocese}')}-\d{{4}}-\d\d-\d\d-ocr\.html")
    pages = sorted(n for n in git("ls-tree", "--name-only", "HEAD", f"{docs.as_posix()}/bulletins/").splitlines() if dated.fullmatch(n))
    return git("show", f"HEAD:{pages[-1]}") if pages else ""


def typed_again(diocese: str, docs: Path = Path("docs"), status_path: Path = PARISH_STATUS_PATH, was_up: str | None = None) -> list[str]:
    """After a diocese's pages were read again: a paper that is still up gets back the words that a person typed for it."""
    path = typed_json(status_path)
    typed = json.loads(path.read_text(encoding="utf-8"))["papers"] if path.is_file() else {}
    status = json.loads(status_path.read_text(encoding="utf-8"))
    layout = json.loads((docs / "mega_pdf" / f"{diocese}_mega_bulletin.pages.json").read_text(encoding="utf-8"))["parishes"]
    done = []
    for sha, whose in typed.items():
        folder, _, key = whose.partition("/")
        if folder != diocese or key not in layout or (status["parishes"].get(key) or {}).get("last_pdf_sha256") != sha:
            continue  # another diocese's, or the parish has a newer paper
        was_up = _page_that_was_up(diocese, docs) if was_up is None else was_up
        body = words_on_page(was_up, layout[key]["display_name"])
        if body:
            put_words(diocese, key, body, docs, status_path)
            done.append(key)
        else:
            print(f"::warning::{whose}: the words a person typed were not found on the page that was up")
    return done


def put_words(diocese: str, key: str, words: Path | str, docs: Path = Path("docs"), status_path: Path = PARISH_STATUS_PATH) -> None:
    """The words of a paper that is already up, read by a person (a file, or laid out already): the paper itself is not touched."""
    status = json.loads(status_path.read_text(encoding="utf-8"))
    target = date.fromisoformat(status["target_date"])
    book = docs / "mega_pdf" / f"{diocese}_mega_bulletin.pdf"
    layout = json.loads(book.with_suffix(".pages.json").read_text(encoding="utf-8"))
    row = layout["parishes"][key]
    first, last, body = row["start_page"], row["end_page"], words if isinstance(words, str) else words_html(words)
    if len(LABEL.findall(body)) != last - first + 1:
        raise ValueError(f"{key}: the words have {len(LABEL.findall(body))} pages, the paper has {last - first + 1}")
    read = read_papers(target.isoformat(), status_path)
    with tempfile.TemporaryDirectory() as work:
        out = Path(work) / "out"
        write_parish_pages_for_diocese(diocese, target.isoformat(), book, "", f"../../mega_pdf/{book.name}", out_dir=out,
                                       parish_status_path=_copy(status_path, work), given_words={key: body},
                                       read_by_a_person=set(read))
        pages = diocese_pages(diocese, key, row["display_name"], body, first, last, 0, target, docs, book, seen=key in read)
        put_up(pages, {out / f"{key}{end}": docs / "parishes" / diocese / f"{key}{end}" for end in (".html", "-ocr.html", "-pdf.html")},
               diocese, target, docs, book)
    if status["parishes"][key].get("last_pdf_sha256"):
        note_typed(diocese, key, status["parishes"][key]["last_pdf_sha256"], typed_json(status_path))
    print(f"{diocese}/{key}: words of pages {first} to {last}")


def _copy(path: Path, folder: str) -> Path:
    later = later_sundays_json(path)
    if later.is_file():  # a paper that is for this Sunday too says so on its page
        shutil.copyfile(later, Path(folder) / later.name)
    return Path(shutil.copyfile(path, Path(folder) / "status.json"))


def diocese_pages(diocese: str, key: str, name: str, body: str, first: int, last: int, shift: int, target: date,
                  docs: Path, book: Path, new: bool = False, seen: bool = False) -> dict[Path, str]:
    """The diocese's text page, viewer and front page with the parish's words in them. Nothing is written yet."""
    body = LABEL.sub(lambda m: f"{m[1]}{int(m[2]) + first - 1}{m[3]}", body)
    if "page-label" not in body:
        body = f'<p class="page-label">Page {first}</p>\n' + body
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M")
    stem = docs / "bulletins" / f"{diocese}-{target}"
    home = docs / "dioceses" / public_diocese_slug(diocese) / "index.html"

    def page_index(found: re.Match) -> str:
        pages = {k: v + (shift if v > last else 0) for k, v in json.loads(found[2]).items()}
        if new and pages:
            pages.update({html.escape(name): first, key: first})
        return found[1] + json.dumps(pages, separators=(",", ":"), ensure_ascii=True) + found[3]

    made = {}
    for path in (Path(f"{stem}-ocr.html"), Path(f"{stem}.html"), Path(f"{stem}-pdf.html"), home):
        page = path.read_text(encoding="utf-8")
        if MAST.search(page):
            page = swap_text(page, name, body, last, shift, first, target.isoformat(), seen)
        page = INDEX.sub(page_index, page)
        made[path] = re.sub(rf"({re.escape(book.name)}\?d={target}&amp;h=)\w+", rf"\g<1>{stamp}", page)
    return made


def put_up(pages: dict[Path, str], files: dict[Path, Path], diocese: str, target: date, docs: Path, book: Path) -> None:
    """Everything of one paper goes up together, once all of it could be made."""
    for made, place in files.items():
        shutil.copyfile(made, place)
    for path, page in pages.items():
        path.write_text(page, encoding="utf-8")
    stem = docs / "bulletins" / f"{diocese}-{target}"
    text_page, viewer = Path(f"{stem}-ocr.html"), Path(f"{stem}.html")
    pages_builder.BULLETINS_DIR = docs / "bulletins"
    pages_builder._write_source_receipt(diocese, target.isoformat(), book, text_page, viewer, text_page)


def put_in(diocese: str, key: str, paper: Path, url: str, website: str, docs: Path = Path("docs"),
           status_path: Path = PARISH_STATUS_PATH, report_path: Path = REPORT_PATH,
           words: Path | None = None, read: str = "") -> None:
    status = json.loads(status_path.read_text(encoding="utf-8"))
    row = status["parishes"][key]
    target = date.fromisoformat(status["target_date"])
    printed, way = saved_bulletin_issue_date(paper, target=target)  # no address given: the paper itself must say so
    if _pdf_error_page_reason(paper) or not (read or (printed == target and way in PROOFS)):
        raise ValueError(f"{key}: not put in, the front page is dated {printed or 'nowhere'}, not {target}")
    # Checked before anything is written, so nothing is ever left half changed.
    if report_path.is_file():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if not any(i.get("parish") == key for part in ("downloaded", "failed", "stale_rejected", "skipped")
                   for i in report.get(part) or []):
            raise ValueError(f"{key}: not among the downloaded papers in {report_path}, nor turned away there")
    book = docs / "mega_pdf" / f"{diocese}_mega_bulletin.pdf"
    index = book.with_suffix(".pages.json")
    layout = json.loads(index.read_text(encoding="utf-8"))
    if layout["date"] != target.isoformat():
        raise ValueError(f"The {diocese} book is for {layout['date']}, not {target}")
    body = words_html(words) if words else ocr_html_from_embedded_pdf(paper)
    if not body:
        raise ValueError(f"{key}: the PDF has no text to read, give its words with --words")

    new = key not in layout["parishes"]
    if new:
        make_room(layout, key, row.get("display_name") or key)
    name = layout["parishes"][key]["display_name"]
    row.update(outcome="ok", category="ok", error=None, url=url, bulletin_date=target.isoformat(),
               bulletin_date_uk=f"{target:%d/%m/%Y}", file_bytes=paper.stat().st_size,
               last_pdf_sha256=pdf_sha256(paper), last_pdf_text_sha256=pdf_text_sha256(paper),
               last_pdf_week=target.isoformat(), last_pdf_first_seen=target.isoformat())
    if row.get("diagnosis"):
        row["diagnosis"] = None
    if row.get("consecutive_failures"):
        row["consecutive_failures"] = 0
    if "ok" in status.get("summary", {}):
        status["summary"]["ok"] = sum(r.get("outcome") == "ok" for r in status["parishes"].values())

    # Everything is made beside the real files first, so a paper that cannot be shown changes nothing.
    with tempfile.TemporaryDirectory() as work:
        draft, out, copy = Path(work) / book.name, Path(work) / "out", Path(work) / "status.json"
        shutil.copyfile(book, draft)
        light = Path(work) / "light.pdf"
        shown = light if paper.stat().st_size > 1_000_000 and lighten(paper, light) else paper
        first, last, shift = swap_pages(draft, layout, key, shown, website)
        layout["parishes"][key].pop("advert_pages", None)
        draft.with_suffix(".pages.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        copy.write_text(json.dumps(status), encoding="utf-8")
        # The parish's own pages, by the normal builder; nobody else's page is touched.
        write_parish_pages_for_diocese(
            diocese, target.isoformat(), draft, "", f"../../mega_pdf/{book.name}", out_dir=out, parish_status_path=copy,
            given_words={key: body} if words else None, read_by_a_person={key} if read else set())
        made = [p for p in (out / f"{key}{end}" for end in (".pdf", ".html", "-ocr.html", "-pdf.html")) if p.is_file()]
        if len(made) != 4:
            raise ValueError(f"{key}: parish pages were not built")
        pages = diocese_pages(diocese, key, name, body, first, last, shift, target, docs, book, new, bool(read))
        put_up(pages, {draft: book, draft.with_suffix(".pages.json"): index,
                       **{path: docs / "parishes" / diocese / path.name for path in made}}, diocese, target, docs, book)

    raw = status_path.read_text(encoding="utf-8")
    status_path.write_text(
        json.dumps(status, ensure_ascii=raw.isascii(), **({"separators": (",", ":")} if "\n " not in raw[:200] else {"indent": 2}))
        + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
    counts_path = status_path.with_name("consecutive_failures.json")
    counts = json.loads(counts_path.read_text(encoding="utf-8")) if counts_path.is_file() else {}
    if counts.get(key):
        counts_path.write_text(json.dumps(dict(counts, **{key: 0}), indent=2), encoding="utf-8")
    # The run report is the second record: "Reconcile saved parish status quality" rebuilds the status from it,
    # and put Raphoe's old broken address back within six hours of the first use (22/12/2026).
    if report_path.is_file():
        write_report_row(report_path, key, dict(row, read_by_a_person=read))
    if read:
        note_read(target, key, paper, read, person_read_json(status_path))
    if words:
        note_typed(diocese, key, row["last_pdf_sha256"], typed_json(status_path))
    print(f"{diocese}/{key}: {'read by a person' if read and printed != target else f'dated {printed}'}; "
          f"pages {first} to {last + shift}{' (new)' if new else ''}")


if __name__ == "__main__":
    import argparse

    if sys.argv[1:2] == ["words"]:
        put_words(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
        raise SystemExit
    if sys.argv[1:2] == ["typed"]:
        typed_again(sys.argv[2])
        raise SystemExit
    if sys.argv[1:2] == ["seen"]:
        seen(sys.argv[2], sys.argv[3])
        raise SystemExit
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for name in ("diocese", "key", "paper", "url", "website"):
        ask.add_argument(name)
    ask.add_argument("--words", type=Path)
    ask.add_argument("--read", default="")
    given = ask.parse_args()
    put_in(given.diocese, given.key, Path(given.paper), given.url, given.website, words=given.words, read=given.read)
