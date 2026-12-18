"""Second reader for picture-only bulletin pages (test, report only).

Renders one mega-PDF page per listed parish, asks free Gemini to read the Christmas,
Confession and weekly Mass times that are printed on it, and prints JSON. It never writes
to the site and nothing it says is published: a person-free check compares it with
another reader first.

    python scripts/gemini_page_reader.py docs .github/gemini-reader-pages.json out.json
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harvester.gemini_models import gemini_models, is_model_missing_error  # noqa: E402

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
PROMPT = (
    "You are reading one printed parish bulletin page. Record ONLY what is clearly printed: Christmas "
    "services, Confession/Reconciliation times, ordinary weekly Mass times and weekly events. Copy times "
    "and dates exactly. Never guess; put anything blurred or uncertain in 'unclear'. Reply with JSON only: "
    '{"page_identity": "which parish and which date the page says it is for", '
    '"services": [{"day": "", "time": "", "kind": "Mass|Confession|Other", "place": "", "note": "", '
    '"printed_text": "short exact line"}], "weekly_events": [{"what": "", "when": "", "place": ""}], '
    '"unclear": []}'
)


def parse_reply(text: str) -> dict:
    """The model's JSON, even when wrapped in a code fence. Raises ValueError if there is none."""
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        raise ValueError("no JSON in the reply")
    data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("reply is not an object")
    data.setdefault("services", [])
    data.setdefault("weekly_events", [])
    data.setdefault("unclear", [])
    return data


def page_png(site: Path, diocese: str, parish: str, work: Path, page: int | None = None) -> tuple[bytes, int]:
    """Render `page` (the flagged page) of the diocese's mega PDF, or the parish's first page if none is given."""
    stem = site / "mega_pdf" / f"{diocese}_mega_bulletin"
    if page is None:
        entry = json.loads(stem.with_suffix(".pages.json").read_text(encoding="utf-8"))["parishes"][parish]
        page = entry["start_page"]
    out = work / f"{diocese}__{parish}__p{page}"
    subprocess.run(["pdftoppm", "-r", "130", "-f", str(page), "-l", str(page), "-png", "-singlefile",
                    str(stem.with_suffix(".pdf")), str(out)], check=True, capture_output=True)
    return out.with_suffix(".png").read_bytes(), page


def ask(png: bytes, key: str) -> tuple[str, dict]:
    body = {"contents": [{"parts": [
        {"text": PROMPT}, {"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    last = ""
    for model in gemini_models():
        resp = requests.post(URL.format(model=model), params={"key": key}, json=body, timeout=120)
        if resp.status_code == 429:
            time.sleep(30)
            resp = requests.post(URL.format(model=model), params={"key": key}, json=body, timeout=120)
        if resp.status_code == 200:
            parts = resp.json()["candidates"][0]["content"]["parts"]
            return model, parse_reply("".join(p.get("text", "") for p in parts))
        last = f"{model}: HTTP {resp.status_code}"
        if resp.status_code != 404 and not is_model_missing_error(resp.text):
            continue
    raise RuntimeError(last or "no model answered")


def main(argv: list[str]) -> int:
    site, pages_file, out_file = Path(argv[1]), Path(argv[2]), Path(argv[3])
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        print("GEMINI_API_KEY is not set")
        return 1
    work = Path("/tmp/gemini_pages")
    work.mkdir(exist_ok=True)
    results = []
    for item in json.loads(pages_file.read_text(encoding="utf-8")):
        row = {"image": f"{item['diocese']}__{item['parish']}__p{item.get('page', 0) or 'first'}"}
        try:
            png, page = page_png(site, item["diocese"], item["parish"], work, item.get("page"))
            row["page"] = page
            row["model"], reply = ask(png, key)
            row.update(reply)
        except Exception as exc:  # one bad page must not stop the rest
            row["error"] = f"{type(exc).__name__}: {exc}"[:300]
        results.append(row)
        time.sleep(4)  # stay inside the free per-minute limit
    out_file.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print("GEMINI_READER_RESULT_BEGIN")
    print(json.dumps(results))
    print("GEMINI_READER_RESULT_END")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
