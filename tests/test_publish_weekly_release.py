import json
import subprocess
from datetime import date
from pathlib import Path

import pytest
from pypdf import PdfWriter

from scripts import publish_weekly_release as release

WEEK = date(2026, 12, 13)


def book(folder, slug, week=WEEK):
    path = Path(folder) / f"{slug}_mega_bulletin.pdf"
    path.parent.mkdir(exist_ok=True)
    pdf = PdfWriter()
    pdf.add_blank_page(width=100, height=100)
    pdf.write(path)
    path.with_suffix(".pages.json").write_text(json.dumps({
        "date": week.isoformat(), "pdf": path.name,
        "parishes": {"one": {"start_page": 1, "end_page": 1}},
    }))
    return str(path)


@pytest.fixture
def commands(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []

    def run(args, check=False):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(release.subprocess, "run", run)
    return calls


@pytest.mark.parametrize("name", ["down_and_connor", "dublin_diocese"])
def test_one_diocese_preserves_other_books_and_parish_archives(commands, name):
    chosen = book("mega_pdf", name.removesuffix("_diocese"))
    book("mega_pdf", "meath", date(2026, 12, 6))
    release.publish(WEEK, name)
    assert [c[2] for c in commands] == ["view", "upload"]
    assert commands[-1][3:] == ["bulletins-2026-12-13", "--clobber", chosen]


@pytest.mark.parametrize("problem", ["older", "advance", "missing", "no_index", "invalid", "empty"])
def test_bad_input_stops_before_touching_github(commands, problem):
    book("_approved_mega", "armagh")
    if problem != "missing":
        week = {"older": date(2026, 12, 6), "advance": date(2026, 12, 20)}.get(problem, WEEK)
        path = Path(book("_approved_mega", "derry", week))
        index = path.with_suffix(".pages.json")
        if problem == "no_index":
            index.unlink()
        if problem == "invalid":
            path.write_bytes(b"html")
        if problem == "empty":
            index.write_text(json.dumps(dict(json.loads(index.read_text()), parishes={})))
    with pytest.raises(ValueError):
        release.publish(WEEK, "derry" if problem == "missing" else None)
    assert commands == []


@pytest.mark.parametrize("codes", [[1, 0, 0], [1, 1, 0, 0], [1, 1, 1], [0, 1]])
def test_first_release_race_and_failed_upload(commands, monkeypatch, codes):
    a = book("_approved_mega", "armagh")
    b = book("_approved_mega", "derry")
    book("mega_pdf", "meath")
    replies = iter(codes)

    def run(args, check=False):
        commands.append(args)
        result = subprocess.CompletedProcess(args, next(replies))
        if check:
            result.check_returncode()
        return result

    monkeypatch.setattr(release.subprocess, "run", run)
    if codes[-1]:
        with pytest.raises(subprocess.CalledProcessError):
            release.publish(WEEK, None)
    else:
        release.publish(WEEK, None)
        assert commands[-1][2:] == ["upload", "bulletins-2026-12-13", "--clobber", a, b]
    assert all(c[2] in {"view", "create", "upload"} for c in commands)
    assert len(commands) == len(codes)
