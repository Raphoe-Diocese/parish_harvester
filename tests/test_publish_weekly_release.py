import json
import subprocess
from datetime import date
from pathlib import Path

import pytest
from pypdf import PdfWriter

from scripts import publish_weekly_release as release

WEEK = date(2026, 12, 13)
TAG = "bulletins-2026-12-13"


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
    return path


class FakeGh:
    """Stateful gh: releases map tag -> {asset name: source file or None}."""

    def __init__(self):
        self.releases = {}
        self.calls = []
        self.fail_view = 0       # next N views fail even if the release exists
        self.fail_create = False
        self.race_on_create = False  # create fails but release appears
        self.fail_upload = set()  # file names whose upload fails

    def run(self, args, check=False):
        self.calls.append(list(args))
        assert args[0] == "gh" and args[1] == "release"
        verb, tag = args[2], args[3]
        assert verb in {"view", "create", "upload"}, f"forbidden gh verb {verb}"
        rc = 0
        if verb == "view":
            if self.fail_view:
                self.fail_view -= 1
                rc = 1
            elif tag not in self.releases:
                rc = 1
        elif verb == "create":
            if self.race_on_create:
                self.releases.setdefault(tag, {})
                rc = 1
            elif self.fail_create or tag in self.releases:
                rc = 1
            else:
                self.releases[tag] = {}
        else:
            assert args[4] == "--clobber"
            files = args[5:]
            assert len(files) == 1
            name = Path(files[0]).name
            if tag not in self.releases:
                rc = 1
            elif name in self.fail_upload:
                rc = 1
            else:
                self.releases[tag][name] = Path(files[0]).read_bytes()
        result = subprocess.CompletedProcess(args, rc)
        if check:
            result.check_returncode()
        return result

    def verbs(self):
        return [c[2] for c in self.calls]


@pytest.fixture
def gh(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    fake = FakeGh()
    monkeypatch.setattr(release.subprocess, "run", fake.run)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    return fake


def run(week=WEEK, diocese=None):
    return release.publish(week, diocese, sleep=lambda s: None)


def test_replay_13_12_zips_and_other_pdfs_survive(gh):
    gh.releases[TAG] = {
        "parish-pdfs-armagh.zip": b"zip-a",
        "parish-pdfs-derry.zip": b"zip-d",
        "parish-pdfs-meath.zip": b"zip-m",
        "meath_mega_bulletin.pdf": b"old-meath",
        "kerry_mega_bulletin.pdf": b"old-kerry",
        "armagh_mega_bulletin.pdf": b"old-armagh",
    }
    book("mega_pdf", "armagh")
    assert run(diocese="armagh_diocese") == 0
    # stitch run for two dioceses
    book("_approved_mega", "armagh")
    book("_approved_mega", "derry")
    assert run() == 0
    assets = gh.releases[TAG]
    for z in ("armagh", "derry", "meath"):
        assert assets[f"parish-pdfs-{z}.zip"] == f"zip-{z[0]}".encode()
    assert assets["meath_mega_bulletin.pdf"] == b"old-meath"
    assert assets["kerry_mega_bulletin.pdf"] == b"old-kerry"
    assert assets["armagh_mega_bulletin.pdf"] != b"old-armagh"
    assert "derry_mega_bulletin.pdf" in assets
    assert "delete" not in gh.verbs()


def test_missing_release_created_once_then_uploaded(gh):
    book("mega_pdf", "derry")
    assert run(diocese="derry") == 0
    assert gh.verbs().count("create") == 1
    assert gh.verbs().index("create") < gh.verbs().index("upload")
    assert "derry_mega_bulletin.pdf" in gh.releases[TAG]


def test_transient_view_failure_does_not_create(gh):
    gh.releases[TAG] = {"parish-pdfs-a.zip": b"z"}
    gh.fail_view = 1
    book("mega_pdf", "derry")
    assert run(diocese="derry") == 0
    assert "create" not in gh.verbs()


def test_create_race_carries_on(gh):
    gh.race_on_create = True
    book("mega_pdf", "derry")
    assert run(diocese="derry") == 0
    assert "derry_mega_bulletin.pdf" in gh.releases[TAG]


def test_create_fails_and_release_still_missing(gh, capsys):
    gh.fail_create = True
    book("mega_pdf", "derry")
    assert run(diocese="derry") == 1
    assert "::error::" in capsys.readouterr().out
    assert "upload" not in gh.verbs()


@pytest.mark.parametrize("problem", ["older", "advance", "no_index", "invalid", "empty"])
def test_stitch_skips_bad_book_and_uploads_good(gh, capsys, problem):
    gh.releases[TAG] = {}
    book("_approved_mega", "armagh")
    book("_approved_mega", "meath")
    path = book("_approved_mega", "derry", {"older": date(2026, 12, 6), "advance": date(2026, 12, 20)}.get(problem, WEEK))
    index = path.with_suffix(".pages.json")
    if problem == "no_index":
        index.unlink()
    if problem == "invalid":
        path.write_bytes(b"html")
    if problem == "empty":
        index.write_text(json.dumps(dict(json.loads(index.read_text()), parishes={})))
    assert run() == 0
    assert set(gh.releases[TAG]) == {"armagh_mega_bulletin.pdf", "meath_mega_bulletin.pdf"}
    out = capsys.readouterr().out
    assert "published 2" in out and "skipped 1 (derry_mega_bulletin.pdf" in out


def test_single_diocese_bad_book_skipped(gh):
    book("mega_pdf", "derry", date(2026, 12, 6))
    assert run(diocese="derry") == 0
    assert gh.calls == []


def test_no_valid_books_no_gh_calls(gh, capsys):
    assert run() == 0
    assert gh.calls == []
    assert "::warning::" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["", "all"])
def test_blank_or_all_diocese_uses_mega_pdf_wildcard(gh, value):
    gh.releases[TAG] = {}
    book("mega_pdf", "armagh")
    book("mega_pdf", "derry")
    book("mega_pdf", "meath", date(2026, 12, 6))
    book("_approved_mega", "kerry")
    assert run(diocese=value) == 0
    assert set(gh.releases[TAG]) == {"armagh_mega_bulletin.pdf", "derry_mega_bulletin.pdf"}


def test_one_upload_failure_does_not_stop_others(gh, capsys, tmp_path, monkeypatch):
    gh.releases[TAG] = {}
    for slug in ("armagh", "derry", "meath"):
        book("_approved_mega", slug)
    gh.fail_upload = {"derry_mega_bulletin.pdf"}
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert run() == 1
    assert set(gh.releases[TAG]) == {"armagh_mega_bulletin.pdf", "meath_mega_bulletin.pdf"}
    assert "::error::" in capsys.readouterr().out
    assert "failed 1" in summary.read_text()


def test_next_week_tag(gh):
    week = date(2026, 12, 20)
    book("mega_pdf", "derry", week)
    assert run(week, "derry") == 0
    assert list(gh.releases) == ["bulletins-2026-12-20"]


def test_non_sunday_exits_without_gh(gh, capsys):
    book("mega_pdf", "derry", date(2026, 12, 14))
    assert run(date(2026, 12, 14), "derry") == 1
    assert gh.calls == []
    assert "::error::" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["down_and_connor", "dublin_diocese"])
def test_one_diocese_uploads_only_its_book(gh, name):
    gh.releases[TAG] = {}
    chosen = book("mega_pdf", name.removesuffix("_diocese"))
    book("mega_pdf", "meath", date(2026, 12, 6))
    assert run(diocese=name) == 0
    assert gh.verbs() == ["view", "upload"]
    assert gh.calls[-1][3:] == [TAG, "--clobber", str(chosen)]
