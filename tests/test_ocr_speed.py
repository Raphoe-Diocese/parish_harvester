"""OCR speed-ups must give the same answers as the slow code (02/12/2026)."""

from __future__ import annotations

import random

import pytest
from PIL import Image, ImageDraw

from ocr import sparse_page_ocr as spo


def _reference_longest_runs(gray, y0, x0, x1):
    pixels = gray.load()
    _, height = gray.size
    out = []
    for x in range(x0, x1):
        best = run = 0
        for y in range(y0, height):
            if pixels[x, y] < 200:
                run += 1
                best = max(best, run)
            else:
                run = 0
        out.append(best)
    return out


def _reference_ink(gray, y0):
    pixels = gray.load()
    width, height = gray.size
    return [sum(1 for y in range(y0, height) if pixels[x, y] < 200) for x in range(width)]


def _page(seed: int, *, rule_x: int | None = None) -> Image.Image:
    rng = random.Random(seed)
    image = Image.new("L", (240, 320), 255)
    draw = ImageDraw.Draw(image)
    for _ in range(400):
        x = rng.randrange(0, 230)
        y = rng.randrange(0, 315)
        draw.rectangle((x, y, x + rng.randrange(1, 10), y + rng.randrange(1, 4)), fill=rng.randrange(0, 256))
    if rule_x is not None:
        draw.line((rule_x, 40, rule_x, 310), fill=0, width=2)
    return image


@pytest.mark.parametrize("seed", range(6))
def test_numpy_column_scans_match_pixel_loops(seed):
    gray = _page(seed, rule_x=120 if seed % 2 else None)
    y0 = int(gray.size[1] * 0.08)
    assert spo._dark_pixels_per_column(gray, y0) == _reference_ink(gray, y0)
    x0, x1 = int(gray.size[0] * 0.12), int(gray.size[0] * 0.88)
    assert spo._longest_dark_runs(gray, y0, x0, x1) == _reference_longest_runs(gray, y0, x0, x1)


def test_drawn_rule_still_found():
    image = Image.new("RGB", (300, 400), "white")
    draw = ImageDraw.Draw(image)
    draw.line((100, 20, 100, 395), fill="black", width=2)
    assert spo.column_rule_xs(image)


def test_collapse_ocr_spacing_cache_gives_same_text():
    from ocr.convert_bulletin import _collapse_ocr_spacing_cached, clean_ocr_line, collapse_ocr_spacing

    line = "S e p t  Twenty -fourth Sunday 7: 00 pm Mass in theChurch"
    first = collapse_ocr_spacing(line)
    assert collapse_ocr_spacing(line) == first
    assert _collapse_ocr_spacing_cached.__wrapped__(line) == first
    assert clean_ocr_line(line) == clean_ocr_line(line)
    assert collapse_ocr_spacing("") == ""
    assert clean_ocr_line(None) is None


def _tiny_pdf(path, text):
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()


def test_page_cache_off_by_default(tmp_path, monkeypatch):
    from ocr import ocr_cache

    monkeypatch.delenv("OCR_PAGE_CACHE_DIR", raising=False)
    calls = []
    pdf = tmp_path / "a.pdf"
    _tiny_pdf(pdf, "Hello")
    for _ in range(2):
        ocr_cache.cached_pdf_result("t", pdf, "", lambda: calls.append(1) or [["x"]])
    assert len(calls) == 2


def test_page_cache_reuses_and_follows_content(tmp_path, monkeypatch):
    from ocr import ocr_cache
    from ocr.text_extract import extract_all_page_lines

    monkeypatch.setenv("OCR_PAGE_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(ocr_cache, "_MEMO", {})
    pdf = tmp_path / "mega.pdf"
    _tiny_pdf(pdf, "Weekend Masses Saturday 6pm")
    first = extract_all_page_lines(pdf)
    assert any("Weekend Masses" in line for line in first[0])
    first[0].append("edited by caller")
    assert extract_all_page_lines(pdf) != first  # callers get copies

    calls = []
    value = ocr_cache.cached_pdf_result("t", pdf, "1", lambda: calls.append(1) or ["a"])
    monkeypatch.setattr(ocr_cache, "_MEMO", {})  # a second process: disk only
    assert ocr_cache.cached_pdf_result("t", pdf, "1", lambda: calls.append(1) or ["b"]) == value
    assert len(calls) == 1

    _tiny_pdf(pdf, "Christmas Masses 24 December")  # new content, new key
    again = extract_all_page_lines(pdf)
    assert any("Christmas" in line for line in again[0])


def _mega(path, texts, parishes):
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    for text in texts:
        doc.new_page().insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    import json

    path.with_suffix(".pages.json").write_text(json.dumps({"date": "2026-11-29", "parishes": parishes}))


def test_only_exact_receipt_bound_mega_skips_ocr(tmp_path, monkeypatch):
    import hashlib
    import json

    from ocr import ocr_done

    viewer_dir = tmp_path / "bulletins"
    monkeypatch.setattr(ocr_done, "RECORD_PATH", tmp_path / "ocr_done.json")
    monkeypatch.setattr(ocr_done, "VIEWER_DIR", viewer_dir)
    pdf = tmp_path / "raphoe_mega_bulletin.pdf"
    index = pdf.with_suffix(".pages.json")
    spans = {"ardara": {"start_page": 1, "end_page": 1}}
    _mega(pdf, ["Ardara Masses 10am"], spans)
    week = "2026-11-29"

    assert not ocr_done.unchanged("raphoe", week, pdf)  # never read
    ocr_done.record("raphoe", week, pdf)
    viewer_dir.mkdir()
    viewer = viewer_dir / f"raphoe-{week}.html"
    text = viewer_dir / f"raphoe-{week}-ocr.html"
    receipt = viewer_dir / f"raphoe-{week}.receipt.json"
    viewer.write_text("<html>Ardara Masses 10am</html>")
    text.write_text("<html>Ardara Masses 10am (text)</html>")
    assert not ocr_done.unchanged("raphoe", week, pdf)  # legacy output lacks proof

    def ref(path):
        return {"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    receipt.write_text(json.dumps({
        "schema_version": 1, "diocese": "raphoe", "edition": week,
        "pdf": ref(pdf), "page_map": ref(index),
        "ocr": {"viewer": ref(viewer), "text": ref(text)},
    }))
    receipt_bytes = receipt.read_bytes()
    assert ocr_done.unchanged("raphoe", week, pdf)
    assert not ocr_done.unchanged("raphoe", "2026-12-06", pdf)
    assert not ocr_done.unchanged("derry", week, pdf)

    original_text = text.read_bytes()
    text.write_text("unrelated OCR")
    assert not ocr_done.unchanged("raphoe", week, pdf)
    text.write_bytes(original_text)

    original_map = index.read_bytes()
    index.write_bytes(original_map + b"\n")  # same mapping, different receipt bytes
    assert not ocr_done.unchanged("raphoe", week, pdf)
    index.write_bytes(original_map)

    original_pdf = pdf.read_bytes()
    fingerprint = ocr_done.mega_fingerprint(pdf)
    pdf.write_bytes(original_pdf + b"\n")  # same rendered pages, different receipt bytes
    assert ocr_done.mega_fingerprint(pdf) == fingerprint
    assert not ocr_done.unchanged("raphoe", week, pdf)
    _mega(pdf, ["Ardara Masses 11am"], spans)  # same issue date, corrected text
    assert not ocr_done.unchanged("raphoe", week, pdf)
    assert receipt.read_bytes() == receipt_bytes  # never bless the new source in a skip check


def test_ocr_workflow_skips_unchanged_and_can_force():
    from pathlib import Path

    workflow = (Path(__file__).resolve().parent.parent / ".github/workflows/ocr-bulletin.yml").read_text()
    assert "python -m ocr.ocr_done check" in workflow
    assert "python -m ocr.ocr_done record" in workflow
    assert "force_all" in workflow
    assert "OCR_PAGE_CACHE_DIR" in workflow


def _reset_groq(monkeypatch, ai_router):
    monkeypatch.setattr(ai_router, "_GROQ_WORKING", None)
    monkeypatch.setattr(ai_router, "_GROQ_DEAD", False)
    monkeypatch.setattr(ai_router, "_GROQ_MISSING", set())
    monkeypatch.setattr(ai_router, "_GROQ_NEXT", 0)
    monkeypatch.setattr(ai_router, "_GROQ_RESTING_UNTIL", 0.0)


def test_groq_text_skips_retired_model_then_remembers(monkeypatch):
    import io
    import json
    from urllib import error

    from harvester import ai_router

    _reset_groq(monkeypatch, ai_router)
    monkeypatch.setenv("GROQ_TEXT_MODELS", "old-model,new-model")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    asked = []

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        model = json.loads(req.data)["model"]
        asked.append(model)
        if model == "old-model":
            raise error.HTTPError(req.full_url, 404, "Not Found", {}, None)
        return _Resp(json.dumps({"choices": [{"message": {"content": "<think>x</think>[]"}}]}).encode())

    monkeypatch.setattr(ai_router.request, "urlopen", fake_urlopen)
    assert ai_router.call_ai("p") == ("[]", "groq")
    assert ai_router.call_ai("p") == ("[]", "groq")
    assert asked == ["old-model", "new-model", "new-model"]


def test_groq_switched_off_when_every_model_missing(monkeypatch):
    import json
    from urllib import error

    from harvester import ai_router

    _reset_groq(monkeypatch, ai_router)
    monkeypatch.setenv("GROQ_TEXT_MODELS", "a,b")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    asked = []

    def fake_urlopen(req, timeout=None):
        asked.append(json.loads(req.data)["model"])
        raise error.HTTPError(req.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr(ai_router.request, "urlopen", fake_urlopen)
    assert ai_router.call_ai("p") == (None, None)
    assert ai_router.call_ai("p") == (None, None)
    assert asked == ["a", "b"]


def _run_reader_outputs(tmp_path, monkeypatch, events_reply):
    from harvester import events_extractor
    from ocr import generate_bulletin_pages as gbp

    monkeypatch.setattr(gbp, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(gbp, "SUMMARIES_DIR", tmp_path / "Bulletins" / "summaries")
    monkeypatch.setattr(gbp, "DIFFS_DIR", tmp_path / "Bulletins" / "diffs")
    monkeypatch.setattr(gbp, "_find_previous_viewer_path", lambda *a: None)
    monkeypatch.setattr(gbp, "_load_parish_entries", lambda d, links: [("ardara", "Ardara")])
    monkeypatch.setattr(gbp, "split_ocr_by_parish", lambda text, entries: {"ardara": text})
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    calls = []

    def fake_extract(text, name, key, diocese):
        calls.append(key)
        return events_reply

    monkeypatch.setattr(gbp, "extract_events_with_status", fake_extract)
    return gbp, calls, events_extractor


def test_events_reused_for_same_text_and_kept_on_outage(tmp_path, monkeypatch):
    import json

    good = ([{"title": "Bingo", "date_iso": "2026-12-04"}], "groq", None)
    gbp, calls, ev = _run_reader_outputs(tmp_path, monkeypatch, good)
    gbp._write_parish_reader_outputs("raphoe", "2026-11-29", "Bingo Friday 4 December", [("Ardara", "u")])
    out = tmp_path / "Bulletins" / "events" / "raphoe" / "ardara.json"
    assert json.loads(out.read_text())["events"][0]["title"] == "Bingo"
    assert calls == ["ardara"]

    # Same week, same text: no AI call at all.
    gbp._write_parish_reader_outputs("raphoe", "2026-11-29", "Bingo Friday 4 December", [("Ardara", "u")])
    assert calls == ["ardara"]

    # Text changed but no AI answers: this week's good list is kept.
    gbp, calls, ev = _run_reader_outputs(tmp_path, monkeypatch, ([], None, "provider_unavailable"))
    gbp._write_parish_reader_outputs("raphoe", "2026-11-29", "Bingo Friday 4 December 8pm", [("Ardara", "u")])
    assert calls == ["ardara"]
    assert json.loads(out.read_text())["events"][0]["title"] == "Bingo"

    # A new week never keeps last week's events.
    gbp._write_parish_reader_outputs("raphoe", "2026-12-06", "Carols", [("Ardara", "u")])
    saved = json.loads(out.read_text())
    assert saved["events"] == [] and saved["source_bulletin_date"] == "2026-12-06"


def test_prefetch_runs_pages_in_parallel_only_when_asked(monkeypatch):
    monkeypatch.setattr(spo, "ocr_pdf_page_lines", lambda pdf, idx: [f"page {idx}"])
    monkeypatch.delenv("OCR_TESSERACT_WORKERS", raising=False)
    assert spo.prefetch_page_lines("x.pdf", [1, 2, 3]) == {}
    monkeypatch.setenv("OCR_TESSERACT_WORKERS", "3")
    assert spo.prefetch_page_lines("x.pdf", [3, 1, 3]) == {3: ["page 3"], 1: ["page 1"]}
    assert spo.prefetch_page_lines("x.pdf", [5]) == {}
    monkeypatch.setenv("OCR_TESSERACT_WORKERS", "lots")
    assert spo.tesseract_workers() == 1


def test_groq_busy_model_hands_call_to_next_then_rests(monkeypatch):
    import io
    import json
    from urllib import error

    from harvester import ai_router

    _reset_groq(monkeypatch, ai_router)
    monkeypatch.setenv("GROQ_TEXT_MODELS", "a,b,c")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    busy = {"a"}
    asked = []

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        model = json.loads(req.data)["model"]
        asked.append(model)
        if model in busy:
            raise error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
        return _Resp(json.dumps({"choices": [{"message": {"content": "[]"}}]}).encode())

    monkeypatch.setattr(ai_router.request, "urlopen", fake_urlopen)
    assert ai_router.call_ai("p") == ("[]", "groq")
    assert asked == ["a", "b"]
    busy.update({"b", "c"})
    assert ai_router.call_ai("p") == (None, None)  # all busy
    assert asked == ["a", "b", "b", "c", "a"]
    assert ai_router.call_ai("p") == (None, None)  # resting: no calls
    assert asked == ["a", "b", "b", "c", "a"]


@pytest.mark.parametrize(
    "reply, titles",
    [
        ('[{"title": "Bingo"}]', ["Bingo"]),
        ('{"events": [{"title": "Bingo"}]}', ["Bingo"]),
        ('<think>hmm [x]</think>\n```json\n[{"title": "Bingo"}]\n```', ["Bingo"]),
        ('[{"title": "Bingo"}, {"title": "Quiz"}, {"title": "Cut', ["Bingo", "Quiz"]),
        ('{"events": []}', []),
        ("No events here.", None),
    ],
)
def test_events_reply_shapes(reply, titles):
    from harvester.events_extractor import _parse_events_json

    parsed = _parse_events_json(reply)
    assert (None if parsed is None else [item["title"] for item in parsed]) == titles


def test_groq_empty_answer_tries_next_model(monkeypatch):
    import io
    import json

    from harvester import ai_router

    _reset_groq(monkeypatch, ai_router)
    monkeypatch.setenv("GROQ_TEXT_MODELS", "openai/gpt-oss-120b,llama-3.1-8b-instant")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    sent = []

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        payload = json.loads(req.data)
        sent.append(payload)
        content = "" if payload["model"].startswith("openai/") else "[]"
        return _Resp(json.dumps({"choices": [{"message": {"content": content}}]}).encode())

    monkeypatch.setattr(ai_router.request, "urlopen", fake_urlopen)
    assert ai_router.call_ai("p") == ("[]", "groq")
    assert sent[0]["reasoning_effort"] == "low"
    assert "reasoning_effort" not in sent[1]
