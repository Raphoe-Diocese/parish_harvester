"""An earlier December newsletter that a late, wrong or missing one pushed off the site: its Christmas times come back (23/12/2026).

Mullingar, Ashbourne, Shrule, Partry and others printed their Christmas Masses on 06/12 or 13/12; no newsletter of 20/12 reached us, and
their pages said "no times found". Frank, 14/12/2026: times that were printed stay until a newer newsletter updates them."""
import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

from scripts import check_christmas_curated as check, enrich_site, season_services as season

fitz = pytest.importorskip("fitz")
ROOT = Path(__file__).resolve().parents[1]
FOLDER, KEY = "meath", "mullingar"  # any parish of parish_status.json
WORDS = ["Mullingar Parish newsletter 13th December 2026", "office@example.ie", "Christmas Eve Vigil Masses:", "Cathedral: 6:00 pm & 10:00 pm",
         "St Paul's: 9:00 pm", "Christmas Day", "Cathedral: 8:30 am"]
READING = ("== mullingar\nE|18:00|Cathedral|vigil mass|eye:1||Christmas Eve Vigil Masses: Cathedral: 6:00 pm & 10:00 pm\n"
           "E|21:00|St Paul's|vigil mass|eye:1||Christmas Eve Vigil Masses: … St Paul's: 9:00 pm\n"
           "C|08:30|Cathedral|mass|eye:1||Christmas Day Cathedral: 8:30 am\n"
           "C|11:00|Cathedral|mass|eye:1||Christmas Day Cathedral: 11:00 am\n")  # not printed: a reader's slip


@pytest.fixture()
def paper(tmp_path):
    """A little repository whose history holds the newsletter, now replaced by another file."""
    repo, docs, data, read = tmp_path / "repo", tmp_path / "docs", tmp_path / "data", tmp_path / "read"
    pdf = repo / f"docs/parishes/{FOLDER}/{KEY}.pdf"
    for folder in (pdf.parent, docs / "parishes" / FOLDER, data, read):
        folder.mkdir(parents=True)
    doc = fitz.open()
    page = doc.new_page()
    for n, line in enumerate(WORDS):
        page.insert_text((60, 80 + 22 * n), line)
    doc.save(pdf)

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.ie", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "week of 13/12")
    commit = git("rev-parse", "HEAD")
    pdf.write_bytes(b"%PDF-1.4 something else")
    git("commit", "-qam", "week of 20/12")
    (data / f"{FOLDER}.json").write_text(json.dumps({"diocese": FOLDER, "edition": "2026-12-20", "parishes": {}}), encoding="utf-8")
    (read / "read.txt").write_text(READING, encoding="utf-8")
    return commit, docs, data, read, repo


def _keep(paper, issue="2026-12-13"):
    commit, docs, data, read, repo = paper
    left = season.keep(commit, KEY, issue, read, docs, data, repo=repo)
    return left, json.loads((data / f"{FOLDER}.json").read_text(encoding="utf-8"))["parishes"].get(KEY)


def test_its_masses_come_back_with_the_dated_newsletter_as_proof(paper):
    left, row = _keep(paper)
    assert [(s["church"], s["time_24"]) for s in row["services"]] == [("Cathedral", "18:00"), ("St Paul's", "21:00"), ("Cathedral", "08:30")]
    assert len(left) == 1 and "not on page 1" in left[0]  # what the reader wrote but the newsletter does not print
    assert row["keep_until_newer"] is True and row["newsletter_date"] == "2026-12-13"
    copy = paper[1] / "parishes" / FOLDER / f"{KEY}-issue-2026-12-13.pdf"
    assert hashlib.sha256(copy.read_bytes()).hexdigest() == row["evidence"]["source_pdf_sha256"]
    assert "office@example.ie" not in copy.with_name(f"{KEY}-issue-2026-12-13-ocr.txt").read_text(encoding="utf-8")


def test_the_strict_check_takes_it_and_the_page_shows_it(paper):
    _keep(paper)
    _, docs, data, *_ = paper
    status = {KEY: {"diocese": "Meath Diocese", "display_name": "Mullingar", "outcome": "failed"}}
    (docs / "parishes" / FOLDER / f"{KEY}.html").write_text("<p>No newsletter this week</p>", encoding="utf-8")
    today = date(2026, 12, 23)
    assert check.check_file(data / f"{FOLDER}.json", docs, today, public_status=status)[0] == []
    shown = enrich_site.christmas_entries(docs, {"parishes": status}, today, link=False, curated_dir=data)["by_diocese"]["Meath"]
    said = " (from the 13/12/2026 newsletter)"
    assert shown[0]["times"] == {"eve": ["Cathedral: Vigil Mass, 6:00 pm" + said, "St Paul's: Vigil Mass, 9:00 pm" + said], "day": ["Cathedral: Mass, 8:30 am" + said]}
    assert shown[0]["time_urls"]["day"] == [f"/parishes/{FOLDER}/{KEY}-issue-2026-12-13.pdf#page=1"] and shown[0]["date_uk"] == "13/12/2026"


def test_a_newer_newsletter_keeps_its_own_day_and_only_the_other_is_filled(paper):
    data = paper[2]
    newer = {"day": "Christmas Eve", "date": "2026-12-24", "time": "5pm", "time_24": "17:00", "church": "Cathedral", "kind": "Mass", "source": "Christmas Eve 5pm Cathedral"}
    (data / f"{FOLDER}.json").write_text(json.dumps({"diocese": FOLDER, "edition": "2026-12-20", "parishes": {KEY: {
        "newsletter_date": "2026-12-20", "status": "complete", "services": [newer], "confessions": []}}}), encoding="utf-8")
    _, row = _keep(paper)
    assert row["newsletter_date"] == "2026-12-20" and "keep_until_newer" not in row
    assert [(s["day"], s["time_24"], s.get("from_issue")) for s in row["services"]] == [("Christmas Eve", "17:00", None), ("Christmas Day", "08:30", "2026-12-13")]


def test_the_parishes_that_lost_their_times_have_them_again():
    want = {"dublin": ("kimmagemanor",), "meath": ("ashbourne", "mullingar"), "galway": ("shrule",), "clonfert": ("aughrimkilconnell",),
            "achonry": ("charlestown",), "tuam": ("partryballyovey", "islandeadyglenisland", "congcrosstheneale")}
    for folder, keys in want.items():
        rows = json.loads((ROOT / f"parishes/christmas_2026/{folder}.json").read_text(encoding="utf-8"))["parishes"]
        for key in keys:
            assert {s["day"] for s in rows[key]["services"]} >= {"Christmas Eve", "Christmas Day"}, key
            if rows[key]["newsletter_date"] >= "2026-12-20":  # its own newer newsletter was found (Cong, 23/12/2026) and speaks now
                continue
            assert rows[key]["keep_until_newer"] is True, key
            assert check.retained_evidence_errors(rows[key], ROOT / "docs", folder, key, key) == []


def test_a_mass_taken_from_an_older_newsletter_keeps_that_newsletters_date():
    """Dromtariffe: the newsletter of 20/12 gives Christmas Eve, the one of 13/12 Christmas Day; each stays labelled with its own."""
    row = {"newsletter_date": "2026-12-20", "status": "complete", "services": [{"date": "2026-12-24"}, {"date": "2026-12-25", "from_issue": "2026-12-13"}], "confessions": []}
    kept = enrich_site.kept_times_entry(row, date(2026, 12, 28), 2026, automatic=True)
    assert [s["from_issue"] for s in kept["services"]] == ["2026-12-20", "2026-12-13"]
