#!/usr/bin/env python3
# Requires: pip install openai pdf2image Pillow mistralai
import os
import base64
import functools
import io
import re
import time
import html as html_utils
import sys
import tempfile
import threading
from pathlib import Path

from ocr.bulletin_layout import split_heading_prefix
from ocr.keep_words import keep_words, mend_middle_dots, mend_small_capitals, plain_math
from ocr.sparse_page_ocr import choose_vision_page_indexes, merge_vision_into_pages
from ocr.readable_pass import known_misreadings, readable_pass
from ocr.text_extract import (
    drop_photo_junk_tokens,
    extract_all_page_lines,
    extract_text_pages,
    pictures_below_a_heading,
    prefer_embedded_page_text,
)

# Keep in sync with ocr.generate_bulletin_pages.ocr_reading_css (presentation only).
CSS = """
<style>
  html, body {
    margin: 0;
    padding: 0;
    overflow-x: hidden;
    background: #f3f5f4;
    color: #141918;
  }
  .scrollable-viewer {
    max-width: min(68ch, 100%);
    margin: 0 auto;
    background: #f3f5f4;
    font-family: Georgia, "Iowan Old Style", "Palatino Linotype", Palatino, "Times New Roman", Times, serif;
    font-size: 1.125rem;
    line-height: 1.7;
    padding: 22px 26px 36px;
    overflow-wrap: anywhere;
    word-wrap: break-word;
    -webkit-text-size-adjust: 100%;
  }
  .page-label {
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin: 1.6em 0 0.55em;
    color: #5a6a68;
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  }
  .page-label:first-child {
    margin-top: 0;
  }
  .ocr-failed-banner {
    margin: 12px 0;
    padding: 12px 14px;
    background: #fff4df;
    border: 1px solid #f5d08d;
    border-radius: 8px;
    color: #713f12;
    font-weight: 600;
    font-size: 0.9rem;
    line-height: 1.45;
  }
  p {
    margin: 0 0 0.9em;
  }
  hr {
    margin: 1.35em 0;
    border: none;
    border-top: 1px solid #d4ddd9;
  }
  .b-title {
    font-size: 1.28em;
    font-weight: 700;
    color: #0f2b5b;
    margin: 1.5em 0 0.45em;
    border-bottom: 2px solid #c5d0c9;
    padding-bottom: 0.18em;
    line-height: 1.3;
  }
  .ocr-parish-masthead {
    margin: 2.1em 0 1.15em;
    padding: 0.85em 0 0.7em;
    border-top: 3px solid #166678;
    border-bottom: 1px solid #c5d0c9;
  }
  .ocr-parish-masthead:first-child { margin-top: 0; }
  .ocr-parish-name {
    font-family: Georgia, "Iowan Old Style", "Palatino Linotype", Palatino, "Times New Roman", Times, serif;
    font-size: 1.45em;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: #166678;
    margin: 0 0 0.2em;
    line-height: 1.25;
  }
  .ocr-parish-date {
    margin: 0;
    font-size: 0.88rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: #5a6a68;
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  }
  .b-head {
    font-size: 1.2em;
    font-weight: 700;
    color: #0a3333;
    margin: 1.5em 0 0.5em;
    padding: 0.35em 0.55em 0.35em 0.65em;
    border-left: 4px solid #1a6b6b;
    border-bottom: 1px solid #cfd8d4;
    background: #e7ecea;
    line-height: 1.35;
    letter-spacing: 0.01em;
  }
  .b-sub {
    font-size: 1.08em;
    font-weight: 700;
    color: #145a3d;
    margin: 1.1em 0 0.35em;
    line-height: 1.35;
  }
  strong { color: #0f2b5b; }
  a { color: #1554b0; font-weight: 700; text-decoration: underline; text-decoration-thickness: 0.1em; text-underline-offset: 0.16em; overflow-wrap: anywhere; }
  a:visited { color: #6535a5; }
  a:hover, a:focus-visible { color: #103b80; text-decoration-thickness: 0.15em; }
  a:focus-visible { outline: 2px solid #103b80; outline-offset: 2px; }
  table.b-table {
    border-collapse: collapse;
    width: 100%;
    max-width: 100%;
    margin: 0.55em 0 1em;
    font-size: 0.95em;
    display: block;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }
  table.b-table td, table.b-table th {
    border: 1px solid #c9d4cf;
    padding: 6px 10px;
    text-align: left;
    vertical-align: top;
  }
  table.b-table th {
    background: #e4ebe8;
    color: #0f2b5b;
  }
  table.b-table tr:nth-child(even) td {
    background: #f7f9f8;
  }
  @media (max-width: 600px) {
    .scrollable-viewer {
      padding: 16px 14px 28px;
    }
  }
</style>
"""

HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Parish Bulletin {date}</title>
  {css}
</head>
<body>
<div class="scrollable-viewer">
{content}
</div>
</body>
</html>
"""

OCR_PROMPT = (
    "Extract this parish bulletin PDF page as clean, human-readable Markdown. "
    "Focus on readability and preserving the document structure. "
    "Irish Catholic bulletins may mix English and Irish (Gaeilge) — preserve both faithfully; never translate. "
    "Do NOT wrap the response in markdown code fences or backticks. "
    "Do NOT include image references like !img-0.jpeg. "
    "Do NOT summarise, rewrite, invent, rephrase, or autocorrect content. "
    "Mass times, church names, deceased names, and personal names (including Mc/Mac/O'/Ní) must be letter-perfect. "
    "Never guess a name, date, or mass time — if illegible write [illegible]. "
    "Do NOT repeat words or headings (never ORDINARYORDINARY or word word). "
    "\nInstructions:\n"
    "- Preserve the correct reading order.\n"
    "- Correctly process multi-column layouts.\n"
    "- Read columns separately before moving to the next column (top-to-bottom within a column, then left-to-right).\n"
    "- Preserve headings and section titles.\n"
    "- Merge broken lines into complete paragraphs.\n"
    "- Remove unnecessary line breaks.\n"
    "- Correct spacing errors caused by OCR (only spacing — never change letters).\n"
    "- Preserve bullet points and numbered lists.\n"
    "- Preserve tables where possible (markdown tables with a header row).\n"
    "- Preserve dates, times, phone numbers, email addresses and web links exactly.\n"
    "- Remove page numbers.\n"
    "- Remove repeated headers and footers.\n"
    "- Remove scanning artefacts.\n"
    "- Remove decorative elements that do not contain information.\n"
    "- Keep content grouped under its original heading.\n"
    "- Use consistent spacing between sections (one blank line between major blocks).\n"
    "\nFormatting:\n"
    "# Main Title\n"
    "## Section Heading\n"
    "### Subsection Heading\n"
    "Use short readable paragraphs.\n"
    "Output clean publication-quality Markdown suitable for display in a modern document viewer."
)

MARKDOWN_FENCE_PATTERN = re.compile(r"^\s*```(?:[A-Za-z0-9_-]+)?\s*$")
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_PATTERN = re.compile(r"(?<!@)\b(?:https?://|www\.)[^\s<>\"]+", re.IGNORECASE)
# eventbrite.ieTAKINGACTION — the address is stuck to the next word.
_TLD_GLUE = re.compile(
    r"((?:https?://|www\.)[^\s<>\"']*?\.(?:ie|com|org|net|tv|uk))(?=[A-Z])",
    re.IGNORECASE,
)
DIGITS_ONLY_PATTERN = re.compile(r"\D")
# Irish + NI/UK phone formats commonly seen on parish bulletins.
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:"
    r"\+353[\s.-]*\d{1,2}[\s.-]*\d{3}[\s.-]*\d{4}"
    r"|\+44[\s.-]*\d{2,4}[\s.-]*\d{3,4}[\s.-]*\d{3,4}"
    r"|0(?:28|74|1\d|2\d|4\d|5\d|6\d|7\d|8\d|9\d)"
    r"[\s.-]*\d{2,4}[\s.-]*\d{3,5}"
    r")(?!\w)"
)
HEADING_MD_PATTERN = re.compile(r"^(#{1,6})\s+(.*)$")
HR_MD_PATTERN = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
BOLD_MD_PATTERN = re.compile(r"\*\*(.+?)\*\*")
_WORD_DUP_RE = re.compile(r"\b([A-Za-zÀ-ÿ0-9'’&./+-]{2,})\b(?:\s+\1\b)+", re.IGNORECASE)
_ORDINAL_DUP_RE = re.compile(r"\b(\d{2,})\1(st|nd|rd|th)\b", re.IGNORECASE)
# "20 th" is 20th and "21 ST DECEMBER" 21ST. "10:00 St. Stephen's Day" and "29 St. Mary's Villas" stay as they are.
SPACED_ORDINAL = re.compile(r"(?<![\d.:])\b(\d?1(?<!11)(?=\s+st)|\d?1(?<!11)(?=\s+ST\s+[A-Z]{3})|\d?2(?<!12)(?=\s+nd)|\d?2(?<!12)(?=\s+ND)|\d?3(?<!13)(?=\s+rd)|"
                            r"\d?3(?<!13)(?=\s+RD)|\d{1,2}(?=\s+(?:th|TH)))\s+(st|nd|rd|th|ST|ND|RD|TH)\b")
_SPACE_ORDINAL_RE = re.compile(r"\b(\d)\s+(\d)(st|nd|rd|th)\b", re.IGNORECASE)
_WORD_TH_DUP_RE = re.compile(
    r"\b([A-Za-zÀ-ÿ]{3,})(st|nd|rd|th)\s+\1\b", re.IGNORECASE
)
_PUNCT_DUP_RE = re.compile(r"([.,;:!?\u2019'])\1+")
_PHRASE_DUP_RE = re.compile(
    r"\b((?:[A-Za-zÀ-ÿ0-9'’&./+-]+(?:\s+[A-Za-zÀ-ÿ0-9'’&./+-]+){1,6}))\s+\1\b",
    re.IGNORECASE,
)
# Mistral OCR emits image placeholders like ![img-0.jpeg](img-0.jpeg); strip them.
IMAGE_MD_PATTERN = re.compile(r"!\[[^\]]*\]\([^)]*\)")


def pdf_to_images(pdf_path):
    from pdf2image import convert_from_path

    return convert_from_path(pdf_path, dpi=150)


def pdf_images_for_pages(pdf_path, indexes_0based):
    from pdf2image import convert_from_path

    images = []
    for index in indexes_0based:
        images.extend(
            convert_from_path(pdf_path, dpi=150, first_page=index + 1, last_page=index + 1)
        )
    return images


_PROVIDER_OFF_DIR = Path(tempfile.gettempdir())


def _provider_off_marker(name: str) -> Path:
    return _PROVIDER_OFF_DIR / f"parishpress-{name}-off"


def provider_switched_off(name: str) -> bool:
    return _provider_off_marker(name).exists()


def _is_out_for_the_run(exc) -> bool:
    """Daily quota gone, billing off or no model: stop asking this run."""
    text = str(exc).lower()
    return any(
        key in text
        for key in (
            "exceeded your current quota",
            "gemini daily quota used up",
            "gemini still rate-limited after minute retries",
            "per day",
            "(tpd)",
            "(rpd)",
            "account is not active",
            "billing",
            "no gemini model in the list answered",
            "answered with text, not json",
            "paid pages of this run are used up",
            "model_not_found",  # Groq's second model, when the first one's day is over: 62 seconds of waiting for each page to hear it again
        )
    )


def _switch_off_for_run(name: str, exc) -> None:
    try:
        _provider_off_marker(name).write_text(str(exc)[:500], encoding="utf-8")
        print(f"::notice::{name} switched off for the rest of this OCR run ({type(exc).__name__}).")
    except OSError:
        pass


def _reading_seconds(more: float = 0.0) -> float:
    """How long this run has waited for the readers, over all its dioceses (each is a process of its own, hence a file)."""
    path = _PROVIDER_OFF_DIR / "parishpress-reading-seconds"
    try:
        so_far = float(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        so_far = 0.0
    if more:
        try:
            path.write_text(str(so_far + more), encoding="utf-8")
        except OSError:
            pass
    return so_far + more


def reading_time_left(share: float = 1.0, more: float = 0.0) -> bool:
    """The newsletters go live after this step. With OCR_READING_MINUTES set nobody is asked after that many minutes: the pages left say so,
    their dioceses get no receipt (ocr/ocr_done.py), and the next run reads them. *share*: the part of the time that posters may have.
    *more*: seconds of this call that are not in the count yet."""
    try:
        limit = float(os.environ.get("OCR_READING_MINUTES") or 0)
    except ValueError:
        limit = 0.0
    return not limit or _reading_seconds() + more < 60 * limit * share


# Who read each sparse page of the last call (GAMEPLAN 14g count), and how many words the plain reader saw on it (None: it did not look).
LAST_SPARSE_READERS: list[str | None] = []
LAST_WORDS_SEEN: list[int | None] = []
_LAST_CALL_AT: dict[str, float] = {}


_PACE_LOCK = threading.Lock()


def _pace(name: str) -> None:
    """Keep a reader's per-minute limit: its requests start this far apart, whether the one before has been answered or not."""
    gap = {"gemini": GEMINI_SECONDS_BETWEEN_PAGES, "groq": GROQ_SECONDS_BETWEEN_PAGES}.get(name, 0)
    with _PACE_LOCK:
        now = time.monotonic()
        last = _LAST_CALL_AT.get(name)
        start = now if not gap or last is None else max(now, last + gap)
        _LAST_CALL_AT[name] = start
    if start > now:
        time.sleep(start - now)


GEMINI_AT_ONCE = 6


def _geminis_first_look(images, places: list[int], share_of_time: float) -> dict[int, tuple | Exception]:
    """Gemini on the pictures at *places*, several in the air at once: a full page takes it half a minute, and one after the other a Sunday's
    300 pictures took two hours. {place: (lines, reader, stopped before the end?) or the error}; a place that was not asked is left out."""
    from concurrent.futures import ThreadPoolExecutor

    began = time.monotonic()

    def ask(place: int):
        if provider_switched_off("gemini") or not reading_time_left(share_of_time, time.monotonic() - began):
            return None
        _pace("gemini")
        if provider_switched_off("gemini"):
            return None
        try:
            lines_list, reader = ocr_images_with_gemini([images[place]])
        except Exception as exc:  # noqa: BLE001
            print(f"::warning::Gemini OCR failed ({type(exc).__name__}: {str(exc)[:300]}).")
            if _is_out_for_the_run(exc):
                _switch_off_for_run("gemini", exc)
            return exc
        return list((lines_list or [[]])[0] or []), reader, getattr(_GEMINIS_LAST, "broke_off", False)

    with ThreadPoolExecutor(max_workers=GEMINI_AT_ONCE) as pool:
        answers = dict(zip(places, pool.map(ask, places)))
    _reading_seconds(time.monotonic() - began)
    return {place: answer for place, answer in answers.items() if answer is not None}


def ocr_selected_images_with_fallbacks(images, share_of_time: float = 1.0):
    """Gemini, Groq, GitHub Models, OpenAI, then OCR.space — sparse pages only.

    03/12/2026 (Frank: make the free readers last all 25 dioceses):
    - Each page is read on its own, so a reader that runs out mid-diocese
      keeps the pages it already read (Groq read 3 of Armagh's 10 pages on
      02/12, then all 10 went to OCR.space).
    - A page read before (same pixels, last 14 days) is not sent again:
      ``ocr/vision_cache.py``. A saved plain OCR.space read is reused only
      when no AI reader has allowance left.
    - A reader whose daily allowance or billing is gone is switched off for
      the rest of the run.
    Returns (pages, label of the reader that read most pages); per-page
    readers are left in LAST_SPARSE_READERS.
    """
    from ocr import second_look, vision_cache
    from ocr.quota_log import repo_root
    from ocr.sparse_page_ocr import CUT_NOTE

    chain = (
        ("gemini", "Gemini", "GEMINI_API_KEY", ocr_images_with_gemini),
        ("gemini-other", "Gemini's other model", "GEMINI_API_KEY", ocr_images_with_geminis_other_model),
        ("groq", "Groq", "GROQ_API_KEY", ocr_images_with_groq),
        ("github-models", "GitHub Models", "GITHUB_TOKEN", ocr_images_with_github_models),
        ("openai", "OpenAI", "OPENAI_API_KEY", ocr_images_with_openai),
        ("ocrspace", "OCR.space", "OCR_SPACE_API_KEY", ocr_images_with_ocrspace),
    )
    root = repo_root()
    saved = vision_cache.load(root)
    keys = [vision_cache.image_key(image) for image in images]
    looked_over = [k for k, key in enumerate(keys) if "missing" not in (saved.get(key) or {})]
    seen, full = {}, set()  # what the plain reader makes of each; the pictures full of words in any language
    for k, text in zip(looked_over, second_look.go_over([images[k] for k in looked_over])):
        seen[k] = text
        if second_look.full_of_words(text):
            full.add(k)
    pages: list[list[str]] = []
    readers: list[str | None] = []
    changed = False
    for place, text in seen.items():
        if hit := saved.get(keys[place]):
            hit["missing"], changed = second_look.left_out(text, hit["lines"]), True
    first = {}
    if os.environ.get("GEMINI_API_KEY"):
        unread = [place for place, key in enumerate(keys) if key not in keys[:place] and (not (hit := saved.get(key)) or vision_cache.is_weak(hit) and "gemini" not in (hit.get("asked") or []))]
        first = _geminis_first_look(images, unread, share_of_time) if len(unread) > 1 else {}
    for place, image in enumerate(images):
        number, key, words = place + 1, keys[place], seen.get(place)
        hit = saved.get(key)
        if hit and not vision_cache.is_weak(hit):
            print(f"  Page {number}/{len(images)}: saved read from {hit['reader']} (no request sent)")
            pages.append(list(hit["lines"]))
            readers.append(f"Saved read ({hit['reader']})")
            continue
        plain_only = bool(hit) and any(name in hit["reader"] for name in vision_cache.WEAK_READERS)
        asked = set((hit or {}).get("asked") or [])
        got = None  # (words missing in a row, lines, reader)
        for name, label, env_key, fn in chain:
            service = name.partition("-other")[0]
            again = got is not None or bool(hit) and not plain_only  # an AI reader has read it, but not all of it
            early = first.get(place) if name == "gemini" else None
            if isinstance(early, Exception):
                continue
            if early is None and (not os.environ.get(env_key) or provider_switched_off(service) or provider_switched_off(name) or name in asked
                                  or not reading_time_left(share_of_time)):
                continue
            if name == "ocrspace" and (hit or got):
                break  # a saved plain read: keep OCR.space's allowance too
            if name == "gemini-other" and not again or name == "openai" and again:
                continue  # a second look costs nothing
            if early:
                lines_list, provider, broke_off = [early[0]], early[1], early[2]
            else:
                began = time.monotonic()
                _pace(service)
                try:
                    lines_list, provider = fn([image])
                    _reading_seconds(time.monotonic() - began)
                except Exception as e:  # noqa: BLE001
                    _reading_seconds(time.monotonic() - began)
                    print(f"::warning::{label} OCR failed ({type(e).__name__}: {str(e)[:300]}).")
                    if _is_out_for_the_run(e):  # Gemini's other model is gone (404)? Then only that one: on 25/12/2026 it took Gemini with it
                        _switch_off_for_run(name, e)
                    continue
                broke_off = service == "gemini" and getattr(_GEMINIS_LAST, "broke_off", False)
            asked.add(name)
            lines = list((lines_list or [[]])[0] or [])
            if words is None:
                words = second_look.plain_text(image)
            missing = second_look.left_out(words, lines)
            if broke_off:
                missing = max(missing, second_look.MISSING_IN_A_ROW)
            if got is None or missing < got[0]:
                got = (missing, lines, provider)
            if got[0] < second_look.MISSING_IN_A_ROW:
                break
            print(f"  Page {number}/{len(images)}: {provider} left out {missing} words or more in a row; another reader is asked.")
        if got and hit and not plain_only and not vision_cache.cut_off(hit) and int(hit.get("missing") or 0) <= got[0]:
            got = None  # no better than the saved one
        if got and not any(line.strip() for line in got[1]) and (place in full or got[0] >= second_look.MISSING_IN_A_ROW):
            got = None  # nothing from a picture full of words is no reading
        if got:
            missing, lines, provider = got
            vision_cache.remember(saved, key, lines, provider, missing=missing, asked=asked)
            changed = True
            pages.append(lines + ([CUT_NOTE] if missing >= second_look.MISSING_IN_A_ROW else []))
            readers.append(provider)
        elif hit:
            print(f"  Page {number}/{len(images)}: saved read from {hit['reader']}")
            if asked:
                hit["asked"], changed = sorted(asked), True
            pages.append(list(hit["lines"]) + ([] if plain_only else [CUT_NOTE]))
            readers.append(f"Saved read ({hit['reader']})")
        else:
            pages.append([])
            readers.append(None)
    if changed:
        try:
            vision_cache.save(root, saved)
        except OSError as exc:
            print(f"  Vision read cache not saved ({exc}).")
    LAST_SPARSE_READERS[:] = readers
    LAST_WORDS_SEEN[:] = [max(len(second_look.sure_words(seen[place])), 8 * (place in full)) if place in seen else None for place in range(len(images))]
    named = [r for r in readers if r]
    if not named:
        return None, None
    # Unread pages stay [] here; the caller keeps their PDF text.
    top = max(set(named), key=named.count)
    return pages, top


MISTRAL_PAGES_PER_REQUEST = 25


def _mistral_client():
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        raise RuntimeError("MISTRAL_API_KEY is not set.")
    try:
        from mistralai import Mistral
    except ImportError:
        from mistralai.client import Mistral
    client = Mistral(api_key=api_key)
    if not hasattr(client, "ocr"):
        # mistralai 1.0.x has no OCR endpoint. That silently failed every
        # Mistral call until 30/11/2026. requirements.txt now pins >=1.5.1.
        raise RuntimeError("Installed mistralai SDK has no OCR endpoint — upgrade to >=1.5.1.")
    return client


def _mistral_pages_from_pdf_bytes(client, pdf_bytes: bytes) -> list[str]:
    pdf_data = base64.standard_b64encode(pdf_bytes).decode("utf-8")
    ocr_response = client.ocr.process(
        model="mistral-ocr-latest",
        document={
            "type": "document_url",
            "document_url": f"data:application/pdf;base64,{pdf_data}",
        },
    )
    pages = []
    for page in ocr_response.pages:
        text = page.markdown or ""
        lines = [
            line for line in text.splitlines()
            if line.strip()
            and not MARKDOWN_FENCE_PATTERN.match(line)
            and not re.match(r"^\s*!\[[^\]]*\]\([^)]*\)\s*$", line)
        ]
        pages.append("\n".join(lines))
    return pages


def ocr_pages_with_mistral(pdf_path, indexes_0based):
    """Mistral OCR on just *indexes_0based* pages, in that order.

    Builds small sub-PDFs (MISTRAL_PAGES_PER_REQUEST pages each) so a
    134-page Dublin mega never hits the request size limit. Mistral's
    document model keeps multi-column reading order, which Tesseract and
    gpt-4o-mini at 150 dpi do not. Returns ``(pages_text, provider)``.
    """
    import pymupdf

    client = _mistral_client()
    indexes = list(indexes_0based or [])
    out: list[list[str]] = []
    src = pymupdf.open(str(pdf_path))
    try:
        for start in range(0, len(indexes), MISTRAL_PAGES_PER_REQUEST):
            chunk = indexes[start:start + MISTRAL_PAGES_PER_REQUEST]
            sub = pymupdf.open()
            try:
                for index in chunk:
                    sub.insert_pdf(src, from_page=index, to_page=index)
                pdf_bytes = sub.tobytes(garbage=3, deflate=True)
            finally:
                sub.close()
            print(
                f"  Mistral OCR on {len(chunk)} page(s) "
                f"({start + 1}-{start + len(chunk)} of {len(indexes)}) ...",
                flush=True,
            )
            texts = _mistral_pages_from_pdf_bytes(client, pdf_bytes)
            for offset in range(len(chunk)):
                text = texts[offset] if offset < len(texts) else ""
                out.append(text.splitlines())
    finally:
        src.close()
    return out, "Mistral"


def ocr_with_mistral(pdf_path):
    """Run Mistral OCR on a PDF and return list of page strings."""
    import pymupdf

    with pymupdf.open(str(pdf_path)) as doc:
        page_count = doc.page_count
    if page_count > MISTRAL_PAGES_PER_REQUEST:
        pages, _provider = ocr_pages_with_mistral(pdf_path, range(page_count))
        return ["\n".join(lines) for lines in pages]

    client = _mistral_client()

    with open(pdf_path, "rb") as f:
        pdf_data = base64.standard_b64encode(f.read()).decode("utf-8")

    ocr_response = client.ocr.process(
        model="mistral-ocr-latest",
        document={
            "type": "document_url",
            "document_url": f"data:application/pdf;base64,{pdf_data}",
        },
    )

    pages = []
    for page in ocr_response.pages:
        text = page.markdown or ""
        lines = [
            line for line in text.splitlines()
            if line.strip() and not MARKDOWN_FENCE_PATTERN.match(line)
        ]
        pages.append("\n".join(lines))
    return pages


def _image_png_bytes(image) -> bytes:
    """pdf2image often yields PPM. Gemini rejects image/x-portable-pixmap."""
    buffer = io.BytesIO()
    to_save = image
    mode = getattr(image, "mode", None)
    if mode not in ("RGB", "RGBA", "L"):
        to_save = image.convert("RGB")
    to_save.save(buffer, format="PNG")
    return buffer.getvalue()


def _image_to_base64_png(image):
    return base64.b64encode(_image_png_bytes(image)).decode("utf-8")


_GEMINI_WORKING_MODEL: str | None = None
_GEMINIS_LAST = threading.local()  # .broke_off: did its last answer end before the page did?
# Free Flash-Lite allows about 15 requests a minute. 01/12/2026: OCR sent
# pages back-to-back, hit 429 after 14 pages, and the run switched Gemini
# off for good — 128-150 pages per diocese then went to OCR.space instead.
GEMINI_SECONDS_BETWEEN_PAGES = 5.0
GEMINI_MINUTE_RETRIES = 3


def gemini_quota_is_daily(exc) -> bool:
    """True when Google's 429 is the per-day allowance (not per-minute)."""
    text = str(exc)
    return bool(re.search(r"PerDay|per[_ ]day|RequestsPerDay", text, re.I))


class _GeminiRestModel:
    """Gemini generateContent over plain HTTPS (GAMEPLAN 19, 02/12/2026).

    The old google-generativeai SDK is retired by Google. The REST call is
    all OCR needs, the same one harvester/ai_router.py already makes, and
    it adds no package. The key goes in a header, never the URL, so error
    text can be printed safely.
    """

    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, name: str, api_key: str, timeout: float = 120.0):
        self.name = name
        self._api_key = api_key
        self._timeout = timeout

    def generate_content(self, payload):
        import json
        import urllib.error
        import urllib.request

        parts = []
        for item in payload:
            if isinstance(item, str):
                parts.append({"text": item})
            else:
                parts.append({
                    "inline_data": {
                        "mime_type": item["mime_type"],
                        "data": base64.b64encode(item["data"]).decode("ascii"),
                    }
                })
        body = json.dumps({"contents": [{"parts": parts}]}).encode("utf-8")
        request = urllib.request.Request(
            self.URL.format(model=self.name),
            data=body,
            headers={"Content-Type": "application/json", "x-goog-api-key": self._api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:1500]
            # "429 ... GenerateRequestsPerDay..." keeps gemini_quota_is_daily
            # and is_model_missing_error ("404") working on the text.
            raise RuntimeError(f"{exc.code} {exc.reason}: {detail}") from None
        texts, ends = [], []
        for candidate in data.get("candidates") or []:
            ends.append(str(candidate.get("finishReason") or "STOP"))
            for part in (candidate.get("content") or {}).get("parts") or []:
                if part.get("text"):
                    texts.append(part["text"])
        return _GeminiAnswer("".join(texts), next((end for end in ends if end != "STOP"), ""))


class _GeminiAnswer:
    def __init__(self, text: str, broke_off: str = ""):
        self.text = text
        self.broke_off = broke_off  # Google's word for why it stopped before the end, such as MAX_TOKENS


def _gemini_generate_with_minute_retry(model, payload):
    """generate_content, waiting out per-minute 429s; daily 429s are raised."""
    for attempt in range(GEMINI_MINUTE_RETRIES + 1):
        try:
            return model.generate_content(payload)
        except Exception as exc:  # noqa: BLE001
            text = str(exc)
            if "429" not in text and "ResourceExhausted" not in type(exc).__name__:
                raise
            if gemini_quota_is_daily(exc) or attempt == GEMINI_MINUTE_RETRIES:
                print(f"    Gemini 429 detail: {text[:900]}", flush=True)
                raise RuntimeError(
                    ("Gemini daily quota used up (PerDay): " if gemini_quota_is_daily(exc)
                     else "Gemini still rate-limited after minute retries: ") + text[:300]
                ) from exc
            wait = 35 + 15 * attempt
            print(f"    Gemini per-minute limit; waiting {wait}s and trying again", flush=True)
            time.sleep(wait)
    raise RuntimeError("unreachable")


_GEMINI_SPENT_MODELS: set[str] = set()


def ocr_images_with_geminis_other_model(images):
    """A second look by the last model of the list that has not read these pictures: each has an allowance of its own."""
    from harvester.gemini_models import gemini_models

    from harvester.gemini_models import is_model_missing_error

    others = [name for name in gemini_models() if name not in _GEMINI_SPENT_MODELS and name != _GEMINI_WORKING_MODEL]
    for name in reversed(others):
        try:
            return ocr_images_with_gemini(images, only=name)
        except RuntimeError as exc:
            if not is_model_missing_error(exc):
                raise
    raise RuntimeError("No Gemini model in the list answered: there is no other one left.")


def ocr_images_with_gemini(images, only: str | None = None):
    """Run Gemini OCR across images and return (pages_text, provider_summary).

    Tries the models in ``harvester.gemini_models`` in order (Flash-Lite
    first: 500 free requests/day vs 20 for Flash, checked 01/12/2026).
    Each model has its own free daily allowance, so when one model's
    PER-DAY quota is used up the next model is tried (03/12/2026) before
    Gemini is switched off for the run.
    """
    global _GEMINI_WORKING_MODEL
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    from harvester.gemini_models import gemini_models, is_model_missing_error

    pages_text = []
    for i, image in enumerate(images, start=1):
        payload = [OCR_PROMPT, {"mime_type": "image/jpeg", "data": base64.b64decode(_groq_image_b64(image))}]
        if i > 1:
            time.sleep(GEMINI_SECONDS_BETWEEN_PAGES)
        names = [only] if only else [n for n in gemini_models() if n not in _GEMINI_SPENT_MODELS]
        if _GEMINI_WORKING_MODEL in names:
            names.remove(_GEMINI_WORKING_MODEL)
            names.insert(0, _GEMINI_WORKING_MODEL)
        response = None
        last_error = None
        for name in names:
            print(f"  OCR on page {i}/{len(images)} via Gemini ({name}) ...", flush=True)
            try:
                response = _gemini_generate_with_minute_retry(_GeminiRestModel(name, api_key), payload)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if is_model_missing_error(exc):
                    print(f"    Gemini model {name} not available; trying the next one.")
                    _GEMINI_SPENT_MODELS.add(name)
                    continue
                if gemini_quota_is_daily(exc):
                    print(f"    Gemini {name}: today's free allowance used up; trying the next model.")
                    _GEMINI_SPENT_MODELS.add(name)
                    if _GEMINI_WORKING_MODEL == name:
                        _GEMINI_WORKING_MODEL = None
                    continue
                raise
            if not only:
                _GEMINI_WORKING_MODEL = name
            break
        if response is None:
            if last_error is not None and gemini_quota_is_daily(last_error):
                raise RuntimeError(f"Gemini daily quota used up (PerDay) on every model: {last_error}")
            raise RuntimeError(f"No Gemini model in the list answered (last: {last_error}).")
        try:
            text = getattr(response, "text", "") or ""
        except ValueError:
            # Blocked or empty answer (no valid Part): keep the page empty
            # rather than losing every page after it.
            text = ""
        _GEMINIS_LAST.broke_off = bool(getattr(response, "broke_off", ""))
        if _GEMINIS_LAST.broke_off:
            print(f"    Gemini stopped before the end of the page ({response.broke_off}).")
        lines = [
            line for line in text.splitlines()
            if line.strip() and not MARKDOWN_FENCE_PATTERN.match(line)
        ]
        pages_text.append(lines)
    return pages_text, f"Gemini fallback ({only or _GEMINI_WORKING_MODEL})"


GROQ_BASE_URL = "https://api.groq.com/openai/v1"
# Groq retires preview models often; the first one that answers is used.
# Override with GROQ_VISION_MODELS="model-a,model-b". Checked 30/11/2026
# against console.groq.com/docs/vision.
GROQ_VISION_MODELS = (
    "qwen/qwen3.8-27b",
    "qwen/qwen3.6-27b",
)
# Groq free tier (seen 30/11/2026): 1,000 output tokens a minute, 200,000
# tokens a day, and large page images rejected with 413. So: cap each
# answer below the per-minute limit, wait a minute between pages, and send
# a smaller JPEG.
GROQ_MAX_OUTPUT_TOKENS = 950
GROQ_SECONDS_BETWEEN_PAGES = 62
GROQ_MAX_IMAGE_SIDE = 1600
_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)


class PageCutOff(RuntimeError):
    """The reader stopped in the middle of a page. Clonmel's newsletter of 20/12/2026 stood on the site without its Christmas Masses for it."""


def _groq_models() -> list[str]:
    raw = (os.environ.get("GROQ_VISION_MODELS") or "").strip()
    if raw:
        return [m.strip() for m in raw.split(",") if m.strip()]
    return list(GROQ_VISION_MODELS)


def _model_unavailable(exc: Exception) -> bool:
    text = f"{type(exc).__name__} {exc}".lower()
    return any(word in text for word in (
        "model_not_found", "does not exist", "decommissioned", "not supported",
        "invalid model", "notfounderror", "404",
    ))


def _groq_image_b64(image) -> str:
    """JPEG, longest side <= GROQ_MAX_IMAGE_SIDE (Groq rejected big PNGs with 413)."""
    import io

    img = image.convert("RGB") if getattr(image, "mode", "RGB") != "RGB" else image
    longest = max(img.size)
    if longest > GROQ_MAX_IMAGE_SIDE:
        scale = GROQ_MAX_IMAGE_SIDE / float(longest)
        img = img.resize((max(1, int(img.size[0] * scale)), max(1, int(img.size[1] * scale))))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.standard_b64encode(buf.getvalue()).decode("utf-8")


_GROQ_VISION_INDEX = 0


def ocr_images_with_groq(images):
    """Groq vision OCR (key: GROQ_API_KEY, from the GROQNOV2026 secret)."""
    import time

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set.")
    from openai import OpenAI

    global _GROQ_VISION_INDEX
    client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)
    models = _groq_models()
    model_index = min(_GROQ_VISION_INDEX, len(models) - 1)
    pages_text = []
    for i, image in enumerate(images, start=1):
        if i > 1:
            time.sleep(GROQ_SECONDS_BETWEEN_PAGES)
        print(f"  OCR on page {i}/{len(images)} via Groq ({models[model_index]}) ...", flush=True)
        b64 = _groq_image_b64(image)
        text = None
        attempts = 0
        while text is None:
            attempts += 1
            try:
                response = client.chat.completions.create(
                    model=models[model_index],
                    temperature=0,
                    max_tokens=GROQ_MAX_OUTPUT_TOKENS,
                    messages=[{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": OCR_PROMPT},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        ],
                    }],
                )
                text = response.choices[0].message.content or ""
                if getattr(response.choices[0], "finish_reason", None) == "length":
                    raise PageCutOff(f"Groq stopped after {GROQ_MAX_OUTPUT_TOKENS} tokens, in the middle of the page")
            except PageCutOff:
                raise
            except Exception as exc:
                if _model_unavailable(exc) and model_index + 1 < len(models):
                    model_index += 1
                    _GROQ_VISION_INDEX = model_index
                    print(f"  Groq model unavailable, trying {models[model_index]} ...")
                    continue
                message = str(exc)
                if "tokens per day" in message or "(TPD)" in message:
                    # Each Groq model has its own daily tokens (03/12/2026):
                    # move to the next vision model before giving up.
                    if model_index + 1 < len(models):
                        model_index += 1
                        _GROQ_VISION_INDEX = model_index
                        print(f"  Groq daily tokens used up; trying {models[model_index]} ...")
                        continue
                    raise
                if "429" in message and attempts < 4:
                    time.sleep(30 * attempts)  # per-minute limit
                    continue
                raise
        text = _THINK_BLOCK_RE.sub("", text)
        lines = [
            line for line in text.splitlines()
            if line.strip() and not MARKDOWN_FENCE_PATTERN.match(line)
        ]
        pages_text.append(lines)
    return pages_text, f"Groq {models[model_index]}"


def ocr_images_with_github_models(images):
    """Run GitHub Models OCR across images (free in Actions) and return (pages_text, provider_summary)."""
    github_token = os.environ.get("GITHUB_TOKEN")
    if not github_token:
        raise RuntimeError("GITHUB_TOKEN is not set.")

    from openai import OpenAI

    # models.inference.ai.azure.com is the retired preview endpoint. The
    # workflow must also grant ``permissions: models: read`` (added 30/11/2026).
    client = OpenAI(
        api_key=github_token,
        base_url=os.environ.get("GITHUB_MODELS_BASE_URL", "https://models.github.ai/inference"),
    )
    pages_text = []
    for i, image in enumerate(images, start=1):
        print(f"  OCR on page {i}/{len(images)} via GitHub Models ...", flush=True)
        # Same small JPEG as Groq: big PNGs came back as a plain-text error
        # (the SDK then returns a str — "'str' object has no attribute
        # 'choices'", every page on 01/12/2026).
        b64 = _groq_image_b64(image)
        response = client.chat.completions.create(
            model=os.environ.get("GITHUB_MODELS_OCR_MODEL", "openai/gpt-4o-mini"),
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": OCR_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                        },
                    ],
                }
            ],
        )
        if isinstance(response, str):
            raise RuntimeError(f"GitHub Models answered with text, not JSON: {response[:200]!r}")
        text = response.choices[0].message.content or ""
        lines = [
            line for line in text.splitlines()
            if line.strip() and not MARKDOWN_FENCE_PATTERN.match(line)
        ]
        pages_text.append(lines)
    return pages_text, "GitHub Models fallback"


OCR_SPACE_URL = "https://api.ocr.space/parse/image"
# Free key (no card): 25,000 requests/month, 500/day per IP, 1 MB per file.
OCR_SPACE_MAX_BYTES = 1_000_000


def _ocr_space_jpeg_b64(image) -> str:
    """JPEG under 1 MB (OCR.space free limit), shrinking until it fits."""
    img = image.convert("RGB") if getattr(image, "mode", "RGB") != "RGB" else image
    side, quality = 2000, 85
    while True:
        work = img
        if max(work.size) > side:
            scale = side / float(max(work.size))
            work = work.resize((max(1, int(work.size[0] * scale)), max(1, int(work.size[1] * scale))))
        buf = io.BytesIO()
        work.save(buf, format="JPEG", quality=quality)
        data = buf.getvalue()
        if len(data) <= OCR_SPACE_MAX_BYTES * 0.74 or side <= 800:  # base64 adds a third
            return base64.standard_b64encode(data).decode("ascii")
        side, quality = int(side * 0.85), max(60, quality - 5)


_OCRSPACE_SENTENCE_END = re.compile(r'[.!?:;"\u201d)\]]$')
_OCRSPACE_LIST_START = re.compile(r"^(?:[-\u2022*\u00b7>\u00bb]|\d{1,2}[.:)]|\d{1,2}(?:[.:]\d\d)?\s?(?:am|pm)\b)", re.I)


_OCRSPACE_OPEN_WORD = re.compile(
    r"\b(?:the|a|an|of|to|and|or|for|in|on|at|with|by|from|our|your|their|his|her|is|are|was|will|be|that|which)$",
    re.I,
)
_OCRSPACE_DASH_CONTINUE = re.compile(r"^[-\u2013\u2014]\s+[a-z]")
_OCRSPACE_TRAILING_STRAY = re.compile(r"\s+[b-hj-z]$")
_OCRSPACE_URL = re.compile(r"(?:https?://|www\.|@|\.(?:ie|com|org|net)\b)", re.I)


def _ocrspace_is_junk(line: str) -> bool:
    """Stray marks OCR.space reads from rules, icons and borders ("\u30fbT")."""
    return sum(ch.isalnum() for ch in line) < 2 and not line.strip().isdigit()


def _ocrspace_is_heading(line: str) -> bool:
    letters = [ch for ch in line if ch.isalpha()]
    return bool(letters) and sum(ch.isupper() for ch in letters) / len(letters) > 0.8


def reflow_ocrspace_lines(lines: list[str]) -> list[str]:
    """Rejoin OCR.space's printed-line breaks into paragraphs.

    OCR.space returns one line per printed line, so a sentence wrapped over
    three lines in the bulletin comes back as three lines. Join a line onto
    the one before when the one before has not finished its sentence and
    either the new line starts in lower case, or the printed line before is long (28+ characters:
    a wrapped column line). Headings, list items, times, web addresses and short title
    lines stay on their own. Drops one-character stray marks.
    """
    out: list[str] = []
    last_len = 0  # length of the last printed line (not the joined paragraph)
    for raw in lines:
        line = raw.strip().lstrip("\u00bb\u00ab\u30fb").strip()
        line = _OCRSPACE_TRAILING_STRAY.sub("", line)  # "The Meaning of Advent p"
        if not line or _ocrspace_is_junk(line):
            continue
        if out:
            prev = out[-1]
            prev_open = (
                not _OCRSPACE_SENTENCE_END.search(prev)
                and not _ocrspace_is_heading(prev)
                and not _OCRSPACE_URL.search(prev.split()[-1])
            )
            starts_lower = line[0].islower()
            dash_continue = bool(_OCRSPACE_DASH_CONTINUE.match(line))
            new_item = not dash_continue and (
                bool(_OCRSPACE_LIST_START.match(line))
                or _ocrspace_is_heading(line)
                or bool(_OCRSPACE_URL.search(line.split()[0]))
            )
            wrapped = (
                last_len >= 28
                or (starts_lower and last_len >= 18)
                or dash_continue
                or bool(_OCRSPACE_OPEN_WORD.search(prev))
            )
            if prev_open and not new_item and wrapped:
                last_len = len(line)
                if prev.endswith("-") and starts_lower:
                    out[-1] = prev[:-1] + line
                else:
                    out[-1] = prev + " " + line
                continue
        out.append(line)
        last_len = len(line)
    return out


def ocr_images_with_ocrspace(images):
    """OCR.space — plain OCR, last free fallback (key: OCR_SPACE_API_KEY)."""
    import json
    import time
    from urllib import parse, request

    api_key = (os.environ.get("OCR_SPACE_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("OCR_SPACE_API_KEY is not set.")
    pages_text = []
    for i, image in enumerate(images, start=1):
        print(f"  OCR on page {i}/{len(images)} via OCR.space ...", flush=True)
        form = parse.urlencode(
            {
                "apikey": api_key,
                "base64Image": "data:image/jpeg;base64," + _ocr_space_jpeg_b64(image),
                "language": "eng",
                "OCREngine": "2",
                "scale": "true",
                "isOverlayRequired": "false",
            }
        ).encode("ascii")
        req = request.Request(
            OCR_SPACE_URL,
            data=form,
            method="POST",
            headers={"User-Agent": "parishpress-harvester/1.0 (+https://www.parishpress.ie/)"},
        )
        with request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8", "replace"))
        if body.get("IsErroredOnProcessing"):
            message = body.get("ErrorMessage") or body.get("ErrorDetails") or "unknown error"
            if isinstance(message, list):
                message = "; ".join(str(m) for m in message)
            raise RuntimeError(f"OCR.space error: {message}")
        text = "\n".join((r.get("ParsedText") or "") for r in body.get("ParsedResults") or [])
        pages_text.append(reflow_ocrspace_lines(text.splitlines()))
        time.sleep(1)
    return pages_text, "OCR.space fallback"


def _paid_pages(more: int) -> None:
    """Count *more* pages for OpenAI, the one reader that costs money, over all dioceses of a run. Past OCR_PAID_PAGES (20, about 10 to 20 cents) it is
    not asked: with up to 60 pictures a diocese a day without Gemini would spend what is kept for weeks."""
    try:
        most = int(os.environ.get("OCR_PAID_PAGES") or 20)
    except ValueError:
        most = 20
    path = _PROVIDER_OFF_DIR / f"parishpress-paid-pages-{os.environ.get('GITHUB_RUN_ID') or 'local'}"
    try:
        so_far = int(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        so_far = 0
    if so_far + more > most:
        raise RuntimeError(f"The paid pages of this run are used up ({so_far} of {most} read, {more} more asked for).")
    path.write_text(str(so_far + more), encoding="utf-8")  # an error here stops the paid reader: nothing is spent uncounted


def ocr_images_with_openai(images):
    """Run OpenAI OCR across images and return (pages_text, provider_summary)."""
    openai_api_key = os.environ.get("OPENAI_API_KEY")
    if not openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")
    _paid_pages(len(images))

    from openai import OpenAI

    client = OpenAI(api_key=openai_api_key)
    pages_text = []
    for i, image in enumerate(images, start=1):
        print(f"  OCR on page {i}/{len(images)} via OpenAI ...", flush=True)
        b64 = _image_to_base64_png(image)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": OCR_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"},
                        },
                    ],
                }
            ],
        )
        text = response.choices[0].message.content or ""
        lines = [
            line for line in text.splitlines()
            if line.strip() and not MARKDOWN_FENCE_PATTERN.match(line)
        ]
        pages_text.append(lines)
    return pages_text, "OpenAI fallback"


def to_tel_href(display):
    """Normalize matched phone display text to tel: href (+353 IE, +44 UK/NI)."""
    digits = DIGITS_ONLY_PATTERN.sub("", display)
    if not digits:
        return None
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("353"):
        national = digits[3:].lstrip("0")
        return f"+353{national}" if national else None
    if digits.startswith("44"):
        national = digits[2:].lstrip("0")
        return f"+44{national}" if national else None
    if digits.startswith("028"):
        # Northern Ireland landline → +44 28…
        return f"+44{digits[1:]}"
    if digits.startswith("0"):
        national = digits[1:]
        if national:
            return f"+353{national}"
    return None


def collapse_glued_duplicate_token(token: str) -> str:
    """ORDINARYORDINARY / REST IN PEACE.REST → single copy when halves match."""
    raw = token.strip()
    if len(raw) < 8:
        return token
    # Exact doubled token (no space): ABAB where A==B
    n = len(raw)
    if n % 2 == 0:
        half = n // 2
        a, b = raw[:half], raw[half:]
        if a.lower() == b.lower():
            return a
    # Doubled with trailing punctuation on both halves: WORD.WORD.
    for sep in (".", ",", ";", ":", "!", "?"):
        if sep in raw:
            parts = raw.split(sep)
            parts = [p for p in parts if p != ""]
            if len(parts) >= 2 and all(p.lower() == parts[0].lower() for p in parts):
                return parts[0] + (sep if raw.endswith(sep) else "")
    return token


# Born-digital PDF extractors often emit letter-spaced titles (P A R I S H)
# or mid-word splits (S unday, We e k, Fune ral). Spacing-only repairs — never
# change letters. Tuned against Ardara-style dumps (Frank 24/09/2026).
_KNOWN_SPACE_FRAGMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bS\s+unday\b", re.I), "Sunday"),
    (re.compile(r"\bS\s+undays\b", re.I), "Sundays"),
    (re.compile(r"\bSunda\s+y\b", re.I), "Sunday"),
    (re.compile(r"\bS\s+eptember\b", re.I), "September"),
    (re.compile(r"\bPARIS\s+HIONE\s+R\b", re.I), "PARISHIONER"),
    (re.compile(r"\bThe\s+PARIS\s+HIONE\s+R\b", re.I), "The PARISHIONER"),
    (re.compile(r"\bf\s+aithf\s+ul\b", re.I), "faithful"),
    (re.compile(r"\bWebsiteandhos\s*ting\b", re.I), "Website and hosting"),
    (re.compile(r"\bhos\s+ting\b", re.I), "hosting"),
    (re.compile(r"\bM\s+onday\b", re.I), "Monday"),
    (re.compile(r"\bT\s+uesday\b", re.I), "Tuesday"),
    (re.compile(r"\bW\s+ednesday\b", re.I), "Wednesday"),
    (re.compile(r"\bWe\s+dne\s+sday\b", re.I), "Wednesday"),
    (re.compile(r"\bT\s+hursday\b", re.I), "Thursday"),
    (re.compile(r"\bF\s+riday\b", re.I), "Friday"),
    (re.compile(r"\bS\s+aturday\b", re.I), "Saturday"),
    (re.compile(r"\bSa\s+tur\s+da\s+y\b", re.I), "Saturday"),
    # Letter-spaced function words (Ardara dump): w ho w as → who was
    (re.compile(r"\bw\s+ho\s+w\s+as\b", re.I), "who was"),
    (re.compile(r"\bw\s+ho\b", re.I), "who"),
    (re.compile(r"\bw\s+as\b", re.I), "was"),
    (re.compile(r"\bw\s+e\s+re\b", re.I), "were"),
    (re.compile(r"\bw\s+ere\b", re.I), "were"),
    (re.compile(r"\baw\s+ay\b", re.I), "away"),
    (re.compile(r"\be\s+v\s+e\s+ry\b", re.I), "every"),
    (re.compile(r"\bWe\s+e\s+k\s+e\s+nding\b", re.I), "Week ending"),
    (re.compile(r"\bWe\s+e\s+k\s+e\s+nd\b", re.I), "Weekend"),
    (re.compile(r"\bWe\s+e\s+k\b", re.I), "Week"),
    (re.compile(r"\bw\s+e\s+e\s+k\b", re.I), "week"),
    (re.compile(r"\bWeek\s+e\s+nding\b", re.I), "Week ending"),
    (re.compile(r"\bTw\s+e\s+nty\b", re.I), "Twenty"),
    (re.compile(r"\bS\s+e\s+pte\s+mbe\s+r\b", re.I), "September"),
    (re.compile(r"\bM\s+ass\b", re.I), "Mass"),
    (re.compile(r"\bO\s+rdinary\b", re.I), "Ordinary"),
    (re.compile(r"\bbe\s+ginning\b", re.I), "beginning"),
    (re.compile(r"\bBe\s+ginne\s+rs\b", re.I), "Beginners"),
    (re.compile(r"\bw\s+e\s+lcome\b", re.I), "welcome"),
    (re.compile(r"\bFune\s+ral\b", re.I), "Funeral"),
    (re.compile(r"\barrange\s+me\s+nts\b", re.I), "arrangements"),
    (re.compile(r"\bEt\s+ern\s+a\s+l\b", re.I), "Eternal"),
    (re.compile(r"\bSou\s+l\b", re.I), "Soul"),
    (re.compile(r"\bCh\s+rist\b", re.I), "Christ"),
    (re.compile(r"\bsa\s+n\s+ct\s+ify\b", re.I), "sanctify"),
    (re.compile(r"\bsa\s+ve\b", re.I), "save"),
    (re.compile(r"\bPa\s+ssion\b", re.I), "Passion"),
    (re.compile(r"\bst\s+ren\s+gthen\b", re.I), "strengthen"),
    (re.compile(r"\bIr\s+ish\b", re.I), "Irish"),
    (re.compile(r"\bD\s+a\s+ncing\b", re.I), "Dancing"),
    (re.compile(r"\bCla\s+sse\s+s\b", re.I), "Classes"),
    (re.compile(r"\bw\s+ith\b", re.I), "with"),
    (re.compile(r"\bC\s+e\s+ntre\b", re.I), "Centre"),
    (re.compile(r"\bEnv\s+elope\s+s\b", re.I), "Envelopes"),
    (re.compile(r"\bw\s+hose\b", re.I), "whose"),
    (re.compile(r"\binte\s+rre\s+d\b", re.I), "interred"),
    (re.compile(r"\bM\s+c\s+", re.I), "Mc"),
    (re.compile(r"\bburie\s+d\b", re.I), "buried"),
    (re.compile(r"\bw\s+ill\b", re.I), "will"),
    (re.compile(r"\bw\s+ish\b", re.I), "wish"),
    (re.compile(r"\bcov\s+e\s+r\b", re.I), "cover"),
    (re.compile(r"\by\s+our\b", re.I), "your"),
    (re.compile(r"\bgrav\s+e\s+s\b", re.I), "graves"),
    (re.compile(r"\bS\s+chool\b", re.I), "School"),
    (re.compile(r"\bt\s+h\s+e\b", re.I), "the"),
    (re.compile(r"\bashe\s+s\b", re.I), "ashes"),
    (re.compile(r"\bashes?\s*were\s*in\b", re.I), "ashes were in"),
    (re.compile(r"\bwere\s*in\b", re.I), "were in"),
    (re.compile(r"\bfam\s+ily\b", re.I), "family"),
    (re.compile(r"\byou\s+r\b", re.I), "your"),
    (re.compile(r"\bwoun\s+ds\b", re.I), "wounds"),
    (re.compile(r"\bpra\s+ise\b", re.I), "praise"),
    (re.compile(r"\bcome\s+t\s+o\b", re.I), "come to"),
    (re.compile(r"\bTha\s+t\b", re.I), "That"),
    (re.compile(r"\bAm\s+en\b", re.I), "Amen"),
    (re.compile(r"\bevera\s+n\s+d\b", re.I), "ever and"),
    (re.compile(r"\ben\s+emy\b", re.I), "enemy"),
    (re.compile(r"\bF\s+rom\b", re.I), "From"),
    (re.compile(r"\bEnv\s+e\s+lope\s+s\b", re.I), "Envelopes"),
    (re.compile(r"\bwho\s*was\b", re.I), "who was"),
    (re.compile(r"\bwhowas\b", re.I), "who was"),
    (re.compile(r"\bpassed\s*awayon\b", re.I), "passed away on"),
    (re.compile(r"\bawayon\b", re.I), "away on"),
    (re.compile(r"\bSu\s+ffer\b", re.I), "Suffer"),
    (re.compile(r"\bJ\s+esu\s+s\b", re.I), "Jesus"),
    (re.compile(r"\bh\s+ide\b", re.I), "hide"),
    (re.compile(r"\bWit\s+h\b", re.I), "With"),
    (re.compile(r"\bhearme\b", re.I), "hear me"),
    (re.compile(r"\bdefen\s*dme\b", re.I), "defend me"),
    (re.compile(r"\bcallme\b", re.I), "call me"),
    (re.compile(r"\bdea\s+t\s+h\b", re.I), "death"),
    (re.compile(r"\bAmen\s*\.\b", re.I), "Amen."),
)


def _alpha_len(token: str) -> int:
    return len(re.sub(r"[^A-Za-zÀ-ÿ]", "", token or ""))


def _joinable_alpha_len(token: str) -> int:
    """Alpha length for short-token joining. Digits block joining (dates/ordinals)."""
    if not token or re.search(r"\d", token):
        return 0
    return _alpha_len(token)


# PDF / OCR glyph and mid-word splits seen across many live diocese pages (Frank 25/09/2026).
# Spacing + known glyph maps only — do not invent names, times, or Irish wording.
_OCR_GLYPH_MAP: tuple[tuple[str, str], ...] = (
    ("ﬁ", "fi"),
    ("ﬂ", "fl"),
    ("ﬀ", "ff"),
    ("ﬃ", "ffi"),
    ("ﬄ", "ffl"),
    ("Ɵ", "ti"),  # Notice / Bulletin / Sacristies
    ("Ý", "ti"),  # committing
    # Calibri ligatures pypdf/PyMuPDF hand back as odd letters (counted in
    # 72,579 real lines, 02/12/2026): Bennett, Waterford, Coffee, Office.
    ("Ʃ", "tt"),
    ("ƞ", "tf"),
)
# Only between letters: ī and ǘ are real letters elsewhere.
_LIGATURE_BETWEEN_LETTERS = (
    (re.compile(r"(?<=[A-Za-z])ǘ(?=[a-z])"), "ffi"),
    (re.compile(r"(?<=[A-Za-z])ī(?=[a-z])"), "ff"),
)

# Mid-word space splits (second half is the broken suffix).
_MIDWORD_SPLITS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bfam\s+ilies\b", re.I), "families"),
    (re.compile(r"\bSacram\s+ent\b", re.I), "Sacrament"),
    (re.compile(r"\bprogram\s+me\b", re.I), "programme"),
    (re.compile(r"\bcont\s+inue\b", re.I), "continue"),
    (re.compile(r"\bam\s+azing\b", re.I), "amazing"),
    (re.compile(r"\bDevelopm\s+ent\b", re.I), "Development"),
    (re.compile(r"\bcathed\s+ral\b", re.I), "cathedral"),
    (re.compile(r"\bCathed\s+ral\b"), "Cathedral"),
    (re.compile(r"\bChapla\s+incy\b", re.I), "Chaplaincy"),
    (re.compile(r"\bAlterserv\s+ers\b", re.I), "Altar servers"),
    (re.compile(r"\bENRICHME\s+NT\b", re.I), "ENRICHMENT"),
    (re.compile(r"\bREGISTRAT\s+ION\b", re.I), "REGISTRATION"),
    (re.compile(r"\bRREGISTRAT\s+ION\b", re.I), "REGISTRATION"),
    (re.compile(r"\bEGISTRAT\s+ION\b", re.I), "REGISTRATION"),
    (re.compile(r"\bEXP\s+ENDITURE\b", re.I), "EXPENDITURE"),
    (re.compile(r"\bSUNDAYCO\s+LLECTION\b", re.I), "SUNDAY COLLECTION"),
    (re.compile(r"\bSUN\s+DAY\s+CO\s+LLECTION\b"), "SUNDAY COLLECTION"),
    (re.compile(r"\bCO\s+LLECTION\b"), "COLLECTION"),
    (re.compile(r"\bDEE\s+PEST\b"), "DEEPEST"),
    (re.compile(r"\bInisk\s+eel\b"), "Iniskeel"),
    (re.compile(r"\bNE\s+WSLE\s+TTER\b", re.I), "NEWSLETTER"),
    (re.compile(r"\bP\s+ADRE\b"), "PADRE"),
    (re.compile(r"\bwor\s+king\b", re.I), "working"),
    (re.compile(r"\bStream\s+ing\b", re.I), "Streaming"),
    (re.compile(r"\bSept\s+emb\s+er\b", re.I), "September"),
    (re.compile(r"\bFor\s+óige\b", re.I), "Foróige"),
    (re.compile(r"\bCo\s+ffee\b", re.I), "Coffee"),
    (re.compile(r"\bou\s+r\s+school\b", re.I), "our school"),
    (re.compile(r"\bfo\s+r\s+ever\b", re.I), "for ever"),
    (re.compile(r"\bJ\s+esus\b", re.I), "Jesus"),
    (re.compile(r"\bveneraton\b", re.I), "veneration"),
    (re.compile(r"\bcommit\s+ting\b", re.I), "committing"),
    (re.compile(r"\bcommit\s*ti\s*ng\b", re.I), "committing"),
    (re.compile(r"\bFi\s*fth\b", re.I), "Fifth"),
    (re.compile(r"\bTwenty\s+Fi\s*fth\b", re.I), "Twenty Fifth"),
    (re.compile(r"\bGodandputit\b", re.I), "God and put it"),
    (re.compile(r"Godand", re.I), "God and"),
    (re.compile(r"\bandallthe\b", re.I), "and all the"),
    (re.compile(r"\bandforall\b", re.I), "and for all"),
    (re.compile(r"\btheageof\b", re.I), "the age of"),
    (re.compile(r"\bnameandthe\b", re.I), "name and the"),
    (re.compile(r"\bnewly\s*marriedo\s*r\b", re.I), "newly married or"),
    (re.compile(r"\bmarriedo\s*r\b", re.I), "married or"),
    (re.compile(r"\bboo\s+k\s+now\b", re.I), "book now"),
    (re.compile(r"\bholda\s+Seminar\b", re.I), "hold a Seminar"),
    (re.compile(r"\bhostinga\b", re.I), "hosting a"),
    (re.compile(r"\bbea\s+CLEARANCE\b", re.I), "be a CLEARANCE"),
    (re.compile(r"\bthere\s+will\s+bea\b", re.I), "there will be a"),
    (re.compile(r"\bgmail\.\s+com\b", re.I), "gmail.com"),
    (re.compile(r"\boutlook\.\s+com\b", re.I), "outlook.com"),
    (re.compile(r"\bwww\.\s+", re.I), "www."),
    (re.compile(r"\b([A-Za-z0-9-]+)\.\s+(tv|ie|org|com|net|co\.uk)\b", re.I), r"\1.\2"),
    (re.compile(r"\bTiny\.\s+cc\b", re.I), "tiny.cc"),
    (re.compile(r"\btiny\.\s+cc\b", re.I), "tiny.cc"),
)


def _token_is_bridge_junk(token: str) -> bool:
    """A broken glyph between real words, not a date or a real short word."""
    if re.search(r"\d", token):
        return False
    if token.lower() in {"in", "of", "the", "on", "a"}:
        return False
    letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", token)
    if not letters:
        return True
    if len(letters) <= 2:
        return True
    if len(letters) <= 3 and len(letters) < len(token):
        return True
    return token.lower() in {"wm", "ffi", "ffl", "fl"}


def _repair_ordinary_time(text: str) -> str:
    """'Sunday <junk> Ordinary <junk> Time' is the line already on the page.

    Drops the broken glyphs. Does not add a Mass time.
    """
    words = text.split()
    out: list[str] = []
    i = 0
    while i < len(words):
        if words[i].lower() == "sunday":
            j = i + 1
            while j < len(words) and _token_is_bridge_junk(words[j]):
                j += 1
            if j < len(words) and words[j].lower() == "ordinary":
                k = j + 1
                while k < len(words) and _token_is_bridge_junk(words[k]):
                    k += 1
                if k < len(words) and words[k].lower() == "time" and (j > i + 1 or k > j + 1):
                    out.extend(["Sunday", "in", "Ordinary", "Time"])
                    i = k + 1
                    continue
        out.append(words[i])
        i += 1
    return " ".join(out)


_INTENTION_CODE_RE = re.compile(r"\([A-Za-z]{1,3}(?:/[A-Za-z]{1,3})*\)[.,;:]?")


# "R.I.P.", "P.P.", "N.S." stay whole; "K.Brennan" and "Mass.Then" get a
# space. Splitting the initials let the junk filter delete them (gold set,
# 02/12/2026: 85 lines had "R.I.P." cut to "I.").


def _space_after_sentence_dot(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        start = match.start()
        before = text[start - 1] if start else ""
        after_two = text[match.end(): match.end() + 1]
        prev2 = text[start - 2] if start >= 2 else ""
        if before.isupper() and not (prev2.isalnum()) and (after_two == "." or not after_two.isalpha()):
            return match.group(0)  # R.I.P. / P.P. / N.S.
        return ". " + match.group(1)

    return re.sub(r"\.([A-ZÀ-Ÿ])", repl, text)


def _strip_pdf_symbol_junk(text: str) -> str:
    """Drop glyph scraps such as ffi!fl, %@ and a trailing underscore on a time."""
    cleaned = re.sub(r"\bffi!+fl\b", " ", text, flags=re.I)
    cleaned = re.sub(
        r"(?<=\d)['\"Q]\s*(?=(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b)",
        " ",
        cleaned,
        flags=re.I,
    )
    cleaned = re.sub(
        r"(\d(?::\d{2})?\s*(?:am|pm))_+\b",
        r"\1",
        cleaned,
        flags=re.I,
    )
    kept: list[str] = []
    for token in cleaned.split():
        if re.fullmatch(r"[&/|~–—.+]+", token):
            kept.append(token)
            continue
        if re.search(r"\d", token):
            # Keep every number, including a phone written as 074 95 41135.
            # Drop only a one-digit symbol scrap such as <3.
            if re.fullmatch(r"\W*\d\W*", token) and re.search(r"[{}|<>\\^%@]", token):
                continue
            kept.append(token)
            continue
        if re.fullmatch(r"[€£$]+|[,;:!?()\[\]'\"“”‘’….\-–—]+", token):
            kept.append(token)
            continue
        if not re.search(r"[A-Za-zÀ-ÿ]", token):
            continue
        # Mass-intention codes: (A), (B/R), (M/M), (R/D) — gold set 02/12/2026.
        if _INTENTION_CODE_RE.fullmatch(token):
            kept.append(token)
            continue
        letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", token)
        if letters and (len(token) - len(letters)) > len(letters) and len(letters) <= 3:
            continue
        kept.append(token)
    return " ".join(kept)


def _normalize_ocr_glyphs(text: str) -> str:
    cleaned = text
    for src, dst in _OCR_GLYPH_MAP:
        cleaned = cleaned.replace(src, dst)
    for pattern, dst in _LIGATURE_BETWEEN_LETTERS:
        cleaned = pattern.sub(dst, cleaned)
    # Ō is a common stand-in for "ft" in Fifth / after (not Irish Ó)
    cleaned = re.sub(r"Fi\s*Ōh", "Fifth", cleaned)
    cleaned = re.sub(r"\ba\s*Ōer\b", "after", cleaned, flags=re.I)
    cleaned = re.sub(r"Ō", "ft", cleaned)
    for pattern, repl in _MIDWORD_SPLITS:
        cleaned = pattern.sub(repl, cleaned)
    return cleaned


def _apply_known_fragments(text: str) -> str:
    cleaned = text
    for pattern, repl in _KNOWN_SPACE_FRAGMENTS:
        if callable(repl):
            cleaned = pattern.sub(repl, cleaned)
        else:
            cleaned = pattern.sub(repl, cleaned)
    return cleaned


# Real words the letter-spacing joiner must never glue together.
# "any of the" / "You can now" / "más fiú aon ní an" were being smashed.
_REAL_SHORT_WORDS = frozenset({
    "a", "i", "am", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in",
    "is", "it", "me", "my", "no", "of", "on", "or", "so", "to", "up", "us", "we",
    "the", "and", "for", "you", "can", "now", "all", "who", "our", "are", "was",
    "not", "but", "his", "her", "has", "had", "any", "its", "out", "may", "let",
    "one", "two", "per", "via", "new", "old", "day", "god", "see", "ask",
    "na", "ar", "ag", "le", "mo", "sa", "ón", "gan", "mar", "sé", "sí", "ní",
    "má", "más", "fiú", "aon", "go", "is",
})

_URL_PARK = re.compile(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", re.IGNORECASE)


def _pull_spaced_urls(text: str) -> str:
    """Put spaces back out of a web address. Leave the words after it alone."""
    out: list[str] = []
    i = 0
    lower = text.lower()
    while i < len(text):
        if lower.startswith("http://", i) or lower.startswith("https://", i):
            start = i
            while i < len(text) and not text[i].isspace():
                i += 1
            while True:
                j = i
                while j < len(text) and text[j].isspace():
                    j += 1
                if j == i or j >= len(text):
                    break
                k = j
                while k < len(text) and not text[k].isspace():
                    k += 1
                piece = text[j:k]
                if not re.fullmatch(r"[A-Za-z0-9_\-./?=&%#]+", piece):
                    break
                plain = piece.lower().strip("/")
                # Stop at a real word ("and", "please"). Keep id scraps like "Lrsysm".
                if plain in _REAL_SHORT_WORDS or plain in {
                    "please", "come", "then", "this", "that", "with", "from",
                    "your", "have", "will", "mass", "parish", "church", "after",
                    "before", "email", "phone", "words", "sunday", "saturday",
                }:
                    break
                i = k
            out.append(re.sub(r"\s+", "", text[start:i]))
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _park_urls(text: str) -> tuple[str, list[str]]:
    found: list[str] = []

    def repl(match: re.Match[str]) -> str:
        found.append(match.group(0))
        return f"URLPARK{len(found) - 1}END"

    return _URL_PARK.sub(repl, text), found


def _unpark_urls(text: str, found: list[str]) -> str:
    def repl(match: re.Match[str]) -> str:
        return found[int(match.group(1))]

    return re.sub(r"URLPARK(\d+)END", repl, text)


def _counts_as_spaced_letter(token: str) -> bool:
    """A lone letter from 'S e p t', not the word 'a' or 'I'."""
    if _joinable_alpha_len(token) != 1:
        return False
    return token.lower() not in {"a", "i", "á", "í"}


def _word_key(token: str) -> str:
    return re.sub(r"^[^A-Za-zÀ-ÿ]+|[^A-Za-zÀ-ÿ]+$", "", token or "").lower()


def _run_is_letter_spaced(run: list[str]) -> bool:
    """True for 'PA R O C H' / 'Sa tur da y'. False for 'any of the'."""
    if len(run) < 3:
        return False
    if any(not (1 <= _joinable_alpha_len(w) <= 3) for w in run):
        return False
    # "If you, O" is real words plus a capital O. Do not glue them.
    if any(
        _word_key(w) in _REAL_SHORT_WORDS and _joinable_alpha_len(w) > 1
        for w in run
    ):
        return False
    if any(_counts_as_spaced_letter(w) for w in run):
        return True
    return all(_word_key(w) not in _REAL_SHORT_WORDS for w in run)


def _is_title_abbreviation(word: str) -> bool:
    """"Rev" ends a letter run: "V Rev Fr. John" is not "VRev" (gold set
    02/12/2026). Fr / St / Co stay joinable: "Fr iday", "St Mar y’s"."""
    if word in ("Rev", "Rev.", "REV", "REV."):
        return True
    # Mass-intention codes (A), (R/D), (M/M) are never part of a word.
    return bool(_INTENTION_CODE_RE.fullmatch(word))


def _join_letter_spaced_runs(words: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(words):
        if _is_title_abbreviation(words[i]):
            out.append(words[i])
            i += 1
            continue
        j = i
        while (
            j < len(words)
            and 1 <= _joinable_alpha_len(words[j]) <= 3
            and not _is_title_abbreviation(words[j])
        ):
            j += 1
        run = words[i:j]
        if _run_is_letter_spaced(run):
            word = "".join(run)
            # "C H R I S T M A S M E S S A G E" is two words.
            out.append(_segment_letters(word) if len(run) >= 12 and word.isalpha() else word)
            i = j
            continue
        # "aw ay" is a split word. "of the" is not.
        if (
            i + 1 < len(words)
            and 2 <= _joinable_alpha_len(words[i]) <= 3
            and 2 <= _joinable_alpha_len(words[i + 1]) <= 3
            and words[i].lower() not in _REAL_SHORT_WORDS
            and words[i + 1].lower() not in _REAL_SHORT_WORDS
            and not _is_title_abbreviation(words[i])
            and not _is_title_abbreviation(words[i + 1])
        ):
            out.append(words[i] + words[i + 1])
            i += 2
            continue
        out.append(words[i])
        i += 1
    return out


def _join_broken_word_head(text: str) -> str:
    """Join 'E ighth', 'N olan' and 'Co llectors'. Leave 'Fr John' and 'to this'."""

    def repl(match: re.Match[str]) -> str:
        head, tail = match.group(1), match.group(2)
        if re.search(r"[áéíóúÁÉÍÓÚ]", head + tail):
            return match.group(0)
        if head.lower() in _REAL_SHORT_WORDS or tail.lower() in _REAL_SHORT_WORDS:
            return match.group(0)
        if head.lower() in {"fr", "st", "pp", "mr", "ms", "dr", "sr"}:
            return match.group(0)
        return head + tail

    return re.sub(r"\b([A-ZÀ-Ÿ][a-zà-ÿ]?)\s+([a-zà-ÿ]{2,})\b", repl, text)


# Second half of a word split at a line break: "Satur- day", "anniver- sary".
# Not "Prize- fund" or "department- of".
_HYPHEN_TAILS = frozenset({
    "day", "days", "ber", "sary", "saries", "hood", "tion", "tions",
    "ty", "cess", "ning", "nity", "ples", "gance", "selling",
    "lenge", "aged", "tinue", "cation", "tation", "mation", "cate",
})


def _join_line_break_hyphens(text: str) -> str:
    """Join a word split with a hyphen at the line end. Leave real hyphens."""

    def repl(match: re.Match[str]) -> str:
        head, tail = match.group(1), match.group(2)
        if re.search(r"[áéíóúÁÉÍÓÚ]", head + tail):
            return match.group(0)
        if tail.lower() not in _HYPHEN_TAILS:
            return match.group(0)
        if head.lower() in _REAL_SHORT_WORDS:
            return match.group(0)
        return head + tail

    return re.sub(r"\b([A-Za-zÀ-ÿ]{3,})-\s+([a-zà-ÿ]{2,})\b", repl, text)


# Irish initial mutations keep a lowercase prefix on a capital:
# tAifreann, nAthair, hÉireann, bhFlaitheas, gCill, dTeach, mBaile.
# Splitting them ("t Aifreann") breaks the locked "Irish stays Irish" rule.
_IRISH_MUTATION_RE = re.compile(
    r"^(?:bhf|bp|dt|gc|mb|nd|ng|bh|t|n|h|m|b|d|g)[A-ZÁÉÍÓÚ]"
)
_KEEP_CAMEL = frozenset({
    "youtube", "whatsapp", "iphone", "ipad", "parishpress", "paypal",
    "gofundme", "linkedin", "tiktok", "facebook", "ebay", "powerpoint",
    "mailchimp", "zoom", "eircode", "covid", "macbook", "wifi", "gaa",
    "churchservices", "churchmedia", "mcn", "ourparish", "dropbox",
    "onedrive", "googledrive", "jpeg", "pdf", "fm", "nowtv", "rté", "seniorline", "southdoc", "childline", "lifeline", "justgiving", "employability",
})
_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-zà-ÿ])(?=[A-Z])")


def _split_glued_camel_token(token: str) -> str:
    """"ChristmasRetreat" -> "Christmas Retreat"; leave McGill, tAifreann, YouTube."""
    core = re.sub(r"^[^A-Za-zÀ-ÿ]+|[^A-Za-zÀ-ÿ]+$", "", token)
    if not core or not _CAMEL_BOUNDARY_RE.search(core):
        return token
    if re.sub(r"[’']s$", "", core.lower()) in _KEEP_CAMEL or core.startswith("Fitz"):
        return token
    if _IRISH_MUTATION_RE.match(core):
        return token
    if re.match(r"^(?:Mc|Mac|O’|O')[A-ZÀ-Ÿ]", core) and not _CAMEL_BOUNDARY_RE.search(
        core[3 if core.startswith("Mac") else 2:]
    ):
        return token
    if "://" in token or "@" in token or token.lower().startswith("www."):
        return token
    parts = _CAMEL_BOUNDARY_RE.split(token)
    # Re-attach Mc/Mac to the capital that follows (MacBride, McGill).
    joined: list[str] = []
    for part in parts:
        if joined and re.search(r"(?:^|[^A-Za-z])(?:Mc|Mac)$", joined[-1]):
            joined[-1] += part
        else:
            joined.append(part)
    return " ".join(joined)


def split_glued_camel_words(text: str) -> str:
    return " ".join(_split_glued_camel_token(tok) for tok in (text or "").split(" "))


_EN_MONTHS = (
    "Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|"
    "Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
)
_GA_MONTHS = (
    "Eanáir|Feabhra|Márta|Aibreán|Bealtaine|Meitheamh|Iúil|Lúnasa|"
    "Meán\\s+Fómhair|Deireadh\\s+Fómhair|Samhain|Nollaig"
)
# A superscript st/nd/rd/th read as a quote, ™, *, % or ¢ mark:
# "Tuesday 1“ Dec", "2™* December", "30\" November", "8\" Nollaig".
_BROKEN_SUPERSCRIPT_RE = re.compile(
    r"\b(\d{1,2})\s?(?:[“”\"™*%¢°’']{1,3}|™\*)\s*(?=(?:" + _EN_MONTHS + r"|" + _GA_MONTHS
    + r"|Anniversary|Anniv)\b)",
)


def _english_ordinal(day: int) -> str:
    if 10 <= day % 100 <= 20:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")


def repair_broken_superscripts(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        day = int(match.group(1))
        rest = text[match.end():match.end() + 12]
        if re.match(_GA_MONTHS, rest):
            return f"{day}ú "
        return f"{day}{_english_ordinal(day)} "

    return _BROKEN_SUPERSCRIPT_RE.sub(repl, text or "")


_LETTER_SPACED_CHUNK_RE = re.compile(r"^(?:[A-Za-zÀ-ÿ] ){2,}[A-Za-zÀ-ÿ][.,:;!?]?$")


def _segment_letters(letters: str) -> str:
    """Split a glued letter run into dictionary words ("askforhelp" -> "ask for help").

    Uses wordfreq when installed; otherwise returns the run unchanged.
    Only splits when every piece is a common word, so names stay intact.
    """
    try:
        from wordfreq import zipf_frequency
    except Exception:  # pragma: no cover - optional dependency
        return letters
    low = letters.lower()
    places = _local_place_words()
    if len(low) < 6 or zipf_frequency(low, "en") >= 2.5 or low in places:
        return letters
    n = len(low)
    best: list[tuple[float, list[int]] | None] = [None] * (n + 1)
    best[0] = (0.0, [])
    for end in range(1, n + 1):
        for start in range(max(0, end - 14), end):
            prev = best[start]
            if prev is None:
                continue
            word = low[start:end]
            freq = zipf_frequency(word, "en")
            if word in places:  # KILRUSHPARISHNEWSLETTER
                freq = max(freq, 4.0)
            if freq < (3.0 if len(word) > 2 else 4.5):
                continue
            score = prev[0] + (8.0 - freq)
            if best[end] is None or score < best[end][0]:
                best[end] = (score, prev[1] + [end])
    if best[n] is None:
        return letters
    cuts = [0] + best[n][1]
    return " ".join(letters[a:b] for a, b in zip(cuts, cuts[1:]))


_SPLIT_TOKEN_RE = re.compile(r"^([A-Za-zÀ-ÿ]+)([.,:;!?)]*)$")
_FADA_CHARS_RE = re.compile(r"[áéíóúÁÉÍÓÚ]")


@functools.lru_cache(maxsize=1)
def _local_place_words() -> frozenset[str]:
    """Parish and place names (Ardara, Kilclooney, Meentashask …).

    Built from the diocese contacts files and recipe display names, so the
    split-word joiner knows Irish place names that no dictionary has.
    """
    import json

    root = Path(__file__).resolve().parent.parent / "parishes"
    names: list[str] = []
    for path in sorted(root.glob("*contacts.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        rows = data.values() if isinstance(data, dict) else data
        for row in rows:
            if isinstance(row, dict):
                names.append(str(row.get("display_name") or ""))
                names.append(str(row.get("name") or ""))
    for path in sorted(root.glob("recipes/*/*.json")):
        try:
            names.append(str(json.loads(path.read_text(encoding="utf-8")).get("display_name") or ""))
        except (OSError, ValueError, AttributeError):
            continue
    words = set()
    for name in names:
        for word in re.findall(r"[A-Za-zÀ-ÿ]+", name):
            if len(word) >= 5:
                words.add(word.lower())
    return frozenset(words)


_ABBREVIATION_TOKENS = frozenset({
    "st", "fr", "dr", "mr", "mrs", "ms", "co", "rd", "sr", "jr", "nr", "tel",
    "mob", "ph", "rev", "pp", "cc", "am", "pm",
})


def _is_word_fragment(token: str, zipf) -> bool:
    low = token.lower()
    if low in _REAL_SHORT_WORDS or low in _ABBREVIATION_TOKENS:
        return False
    if len(low) <= 2:
        return True
    return zipf(low, "en") < 2.5 and low not in _local_place_words()


def join_split_words(text: str) -> str:
    """Join a word a PDF font split with spaces: "w ill", "you r", "De ce mbe r".

    Replaces the one-bulletin regex patches (Cunningham, Seattle, Jessie,
    Cathleen, "late r" — GAMEPLAN 15) with one dictionary rule. 2–6 tokens
    are joined only when at least one is a fragment (not a word) and the
    joined word is a common English word or a parish/place name. Tokens
    after the first must be lower case, so "Kilcar Community" is never
    glued into one word. Irish words with a fada are left alone. Each output
    word costs (8 - zipf), so the commonest reading wins.
    """
    if not text or " " not in text:
        return text
    try:
        from wordfreq import zipf_frequency
    except Exception:  # pragma: no cover - optional dependency
        return text
    tokens = text.split(" ")
    parts = [_SPLIT_TOKEN_RE.match(tok) for tok in tokens]

    def joined(i: int, size: int) -> str | None:
        window = parts[i : i + size]
        if not all(window) or any(m.group(2) for m in window[:-1]):
            return None
        letters = [m.group(1) for m in window]
        if any(_FADA_CHARS_RE.search(piece) for piece in letters):
            return None
        # Letter-spaced CAPITALS ("PA R O C H IA L") are left to
        # join_letter_spaced_chunks / _join_letter_spaced_runs.
        if not "".join(letters[1:]).islower():
            return None
        if not (letters[0].islower() or letters[0][1:].islower() or len(letters[0]) == 1):
            return None  # "SE a" is junk, not "SEa"
        word = "".join(letters)
        low = word.lower()
        freq = zipf_frequency(low, "en")
        # Three letters only for very common words: "f or", "th e", "o ur".
        if len(low) < 2 or (len(low) == 2 and freq < 6.0) or (len(low) == 3 and freq < 5.0):
            return None
        # "tra c" (traffic with a lost ligature) is not "trac".
        if len(low) == 4 and word[0].islower() and freq < 3.0:
            return None
        # Capitalised first names and surnames are rarer (Cathleen 2.2).
        if not (freq >= (2.0 if word[0].isupper() else 2.5) or low in _local_place_words()):
            return None
        if not any(_is_word_fragment(piece, zipf_frequency) for piece in letters):
            return None
        return word + window[-1].group(2)

    # Each output word costs (8 - zipf), so common words win: "of t he" is
    # "of the", not "ofthe"; "f or t he" is "for the", not "fort he";
    # "and re opens" is "and reopens". A stranded fragment costs 12, so
    # "w ho w as" is "who was", not "w how as".
    def word_cost(letters: str) -> float:
        return max(0.0, 8.0 - zipf_frequency(letters.lower(), "en"))

    n = len(tokens)
    best: list[tuple[float, list[str]] | None] = [None] * (n + 1)
    best[0] = (0.0, [])
    for i in range(n):
        if best[i] is None:
            continue
        cost, words = best[i]
        tok = tokens[i]
        m = parts[i]
        if not m:
            single = 1.0
        elif _is_word_fragment(m.group(1), zipf_frequency):
            single = 12.0
        else:
            single = word_cost(m.group(1))
        if best[i + 1] is None or cost + single < best[i + 1][0]:
            best[i + 1] = (cost + single, words + [tok])
        # "Mary’ s on" is "Mary’s on", never "Mary’ son".
        if i and tokens[i - 1][-1:] in ("'", "’"):
            continue
        # "Emy v ale" is one place name: leave "v ale" for the letter-run
        # joiner rather than make "Emy vale".
        prev = parts[i - 1] if i else None
        if (
            prev
            and m
            and len(m.group(1)) == 1
            and prev.group(1)[:1].isupper()
            and (
                len(prev.group(1)) <= 3  # "Aighe w ho" still gives "who"
                or prev.group(1)[-1] in "áéíóúÁÉÍÓÚ"  # "Tomá s and"
            )
            and _is_word_fragment(prev.group(1), zipf_frequency)
        ):
            continue
        for size in range(2, min(6, n - i) + 1):
            word = joined(i, size)
            if word is None:
                continue
            group_cost = word_cost(_SPLIT_TOKEN_RE.match(word).group(1))
            if word.lower().rstrip(".,:;!?)") in _local_place_words():
                group_cost = min(group_cost, 4.0)
            if best[i + size] is None or cost + group_cost < best[i + size][0]:
                best[i + size] = (cost + group_cost, words + [word])
    return " ".join(best[n][1])


def join_letter_spaced_chunks(text: str) -> str:
    """"C H R I S T M A S  R E T R E A T" -> "CHRISTMAS RETREAT".

    Letter-spaced headings use one space between letters and two or more
    between words. Join each chunk on its own, so words do not run together
    ("a s k  f o r  h e l p" used to become "askforhelp").
    """
    raw = text or ""
    if not re.search(r"(?:\b[A-Za-zÀ-ÿ] ){2,}[A-Za-zÀ-ÿ]\b", raw):
        return raw
    chunks = re.split(r"(\s{2,})", raw)
    spaced = [c for c in chunks[::2] if _LETTER_SPACED_CHUNK_RE.match(c.strip())]
    out: list[str] = []
    for index, chunk in enumerate(chunks):
        if index % 2:
            out.append(" ")
            continue
        stripped = chunk.strip()
        if _LETTER_SPACED_CHUNK_RE.match(stripped):
            joined = stripped.replace(" ", "")
            if len(spaced) == 1 and not re.search(r"\s{2,}", raw):
                joined = _segment_letters(joined)
            out.append(joined)
        else:
            out.append(chunk)
    return "".join(out)


def repair_punctuation_spacing(text: str) -> str:
    """"Nathy’ s" -> "Nathy’s"; "Tuesday , 1st" -> "Tuesday, 1st"; "1 1am" -> "11am"."""
    cleaned = re.sub(r"([A-Za-zÀ-ÿ][’'])\s+(s|ll|re|ve|t|d)\b", r"\1\2", text or "")
    cleaned = re.sub(r"(?<=[A-Za-zÀ-ÿ0-9)])\s+([,;:!?])(?=\s|$)", r"\1", cleaned)
    cleaned = re.sub(r"(?<=[A-Za-zÀ-ÿ)])\s+\.(?=\s|$)", ".", cleaned)
    cleaned = re.sub(r"\b1 1(?=(?:[:.]\d{2})?\s?(?:am|pm|a\.m\.?|p\.m\.?)\b)", "11", cleaned, flags=re.I)
    return cleaned


def collapse_ocr_spacing(text: str) -> str:
    """Fix letter-spaced / mid-split OCR and known PDF glyph maps.

    Does not invent names, Mass times, or Irish wording — only rejoins splits
    and maps known OCR/PDF glyphs (ﬁ→fi, Ɵ→ti, FiŌh→Fifth, …).
    """
    if not text:
        return text
    return _collapse_ocr_spacing_cached(str(text))


def _letters_put_right(text: str) -> str:
    """The least that a line needs: its ligatures and spaces. Nothing is dropped, joined or broken."""
    cleaned = re.sub(r"(?<=\d)['\"Q]\s*(?=(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b)", " ", text, flags=re.I)
    cleaned = re.sub(r"\bZInthe\b", "In the", known_misreadings(cleaned))
    cleaned = re.sub(r"\b(\d{1,2})tl\b", r"\1th", cleaned)
    cleaned = re.sub(r"\bTIME ala,? racy['’]?\s*", "", cleaned)  # Kilbarron's photo
    cleaned = repair_broken_superscripts(_normalize_ocr_glyphs(cleaned))
    cleaned = SPACED_ORDINAL.sub(r"\1\2", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


# The same line is cleaned 4–6 times per diocese (convert, viewer polish,
# tighten, structure, parish pages). This is a pure function of its text and
# was ~45% of page-building time (02/12/2026 profile), so remember results.
@functools.lru_cache(maxsize=200_000)
def _collapse_ocr_spacing_cached(text: str) -> str:
    text = mend_small_capitals(mend_middle_dots(plain_math(text)))
    return keep_words(text, _mend_torn_words(text), _letters_put_right)


_BROKEN_CLOCK_RE = re.compile(r"\b(\d{1,2})(\s*):(\s*)([0-5]\d)(?:(\s*)([ap]\.?m\b\.?)|\b)(?![.:]\d)", re.I)
_NUMBERED_THING_RE = re.compile(
    r"(?:\b(?:session|week|reading|line|day|night|year|round|group|class|option|phase|part|step|room|table|stage|section|page|item|"
    r"unit|lesson|number|no|jan|feb|mar|apr|may|june?|july?|aug|sept?|oct|nov|dec|january|february|march|april|august|september|"
    r"october|november|december)\.?|\bof)\s*$", re.I)


def _mend_clock(m: re.Match) -> str:
    """"7: 00 pm" is a clock time with a gap in it. "Session 2: 11.30am" and "Week 2: 11am" are not: they had become "2:11.30am"
    and "2:11am" (Newbridge, 20/12/2026)."""
    hour, before, after, minutes, gap, half = m.groups()
    if after and (minutes not in {"00", "15", "30", "45"} or int(hour) > (12 if half else 23) or _NUMBERED_THING_RE.search(m.string[: m.start()])):
        return m[0]
    return f"{hour}:{minutes}{half or ''}"


def _mend_torn_words(text: str) -> str:
    """Every pass that was written for a torn text layer. What it does to a line is checked by ocr/keep_words.py."""
    cleaned = _pull_spaced_urls(text)
    cleaned, parked_urls = _park_urls(cleaned)
    cleaned = join_letter_spaced_chunks(cleaned)
    cleaned = _normalize_ocr_glyphs(cleaned)
    # Mid-word gaps from PDF fonts: "w ill", "De ce mbe r", "Ar da r a".
    cleaned = join_split_words(cleaned)
    cleaned = _strip_pdf_symbol_junk(cleaned)
    cleaned = _repair_ordinary_time(cleaned)
    cleaned = _apply_known_fragments(cleaned)
    # Twenty -fourth → Twenty-fourth (space before hyphen only)
    cleaned = re.sub(r"(?<=\w)\s+-(?=\w)", "-", cleaned)
    # Letter glued to a clock time: y6.00pm / y9.30am
    cleaned = re.sub(
        r"([A-Za-zÀ-ÿ])(\d{1,2}[.:]\d{2}\s*(?:[ap]\.?m\.?))",
        r"\1 \2",
        cleaned,
        flags=re.I,
    )
    # am/pm glued to the next place name: 6.00pmArdara / 6pmMass
    # Must stay tied to a clock digit — bare "am"+"p" would smash "example".
    cleaned = re.sub(
        r"(\d{1,2}(?:[.:]\d{2})?\s*(?:[AaPp]\.?[Mm]\.?))([A-ZÀ-Ÿ])",
        r"\1 \2",
        cleaned,
    )
    # lowercase glued to Capital mid-sentence: themO / ChristmasRetreat.
    # Token-wise so Irish mutations (tAifreann, bhFlaitheas), Mc/Mac names
    # and brands (YouTube, WhatsApp) are left alone.
    cleaned = split_glued_camel_words(cleaned)
    # Missing space after , ; : before a letter: s,hearme
    cleaned = re.sub(r"([,;:])([A-Za-zÀ-ÿ])", r"\1 \2", cleaned)
    # Period before a Capital only (sentence end). Do NOT split domain TLDs
    # like parish.website / stmarysonthehill.online (Frank harvest gate 29/09).
    cleaned = _space_after_sentence_dot(cleaned)
    # Trailing letter of a broken word: burie d / Kilcloone y / Sunda y / classe s.
    # Lowercase suffix only. A capital E is the start of "E ighth", not a suffix.
    cleaned = re.sub(
        r"\b([A-Za-zÀ-ÿ]{3,})\s+([ysge]|d(?![’']))\b",  # not Irish "muid d’ainm"
        r"\1\2",
        cleaned,
    )
    # Do NOT join "A bhráithre" / "I am" — that breaks Irish and English.
    # Mc names still spaced: M c Gill → McGill
    cleaned = re.sub(r"\bM\s+c\s+", "Mc", cleaned, flags=re.I)
    cleaned = re.sub(r"\bMc\s+([A-ZÀ-Ÿ][a-zà-ÿ]*)", r"Mc\1", cleaned)
    # Spaced clock times: 7: 00 pm / 10: 30 am
    cleaned = _BROKEN_CLOCK_RE.sub(_mend_clock, cleaned)
    # 7 th → ordinal
    cleaned = SPACED_ORDINAL.sub(r"\1\2", cleaned)

    words = cleaned.split()
    if not words:
        return _unpark_urls(cleaned, parked_urls)

    # Letter-spaced scraps only ("S e p t", "PA R O C H"). Never glue real
    # short words ("any of the", "You can now", "más fiú aon ní an").
    cleaned = " ".join(_join_letter_spaced_runs(words))

    # One gap inside an otherwise normal word: "S ept", "C athy", "Anniversa ry".
    # Do not join "A priest" or "I am". Do not join real short words (on, in, to).
    leading_cap = re.compile(r"\b([B-HJ-Z])\s+([a-zà-ÿ]{2,})\b")
    safe_tail = re.compile(
        r"\b([A-Za-zÀ-ÿ]{4,})\s+(ry|ne|ly|ng|ine|ing|ers|ion|ted|ully|ged|tter|sh|rday)\b",
        re.I,
    )
    for _ in range(2):
        cleaned = leading_cap.sub(r"\1\2", cleaned)
        cleaned = safe_tail.sub(r"\1\2", cleaned)
    cleaned = _join_broken_word_head(cleaned)

    # Re-run known fragments after joining (Et ern a l → Eternal may need a second pass).
    cleaned = _apply_known_fragments(cleaned)
    # grantuntothem / unto themO leftovers after join
    # camelCase split (themO) but keep McGill / MacBride / tAifreann together
    cleaned = split_glued_camel_words(cleaned)
    cleaned = re.sub(r"\b(Mc|Mac|MC)\s+([A-ZÀ-Ÿ])", r"\1\2", cleaned)
    cleaned = re.sub(r"([,;:])([A-Za-zÀ-ÿ])", r"\1 \2", cleaned)
    cleaned = _space_after_sentence_dot(cleaned)
    # who was / passed away style glues still left as one token
    cleaned = re.sub(r"\bWith\s+in\b", "Within", cleaned)
    cleaned = re.sub(r"\bF\s+or\b", "For", cleaned)
    # Common letter-spaced function words left after fragment pass
    cleaned = re.sub(r"\ba\s+n\s+d\b", "and", cleaned, flags=re.I)
    cleaned = re.sub(r"\bt\s+o\b", "to", cleaned, flags=re.I)
    cleaned = re.sub(r"\bFor\s+ever\s+and\s+ever\b", "For ever and ever", cleaned)
    # Second glyph/mid-word pass after short-token joins
    cleaned = _normalize_ocr_glyphs(cleaned)
    # 11t h → 11th. Eunan 's / won ’t → Eunan's / won’t.
    cleaned = re.sub(r"\b(\d{1,2})t\s+h\b", r"\1th", cleaned, flags=re.I)
    cleaned = re.sub(r"([A-Za-zÀ-ÿ])\s+([’'])", r"\1\2", cleaned)

    cleaned = re.sub(r"(\d)a\s+m\b", r"\1am", cleaned, flags=re.I)
    cleaned = re.sub(r"(\d)p\s+m\b", r"\1pm", cleaned, flags=re.I)
    cleaned = _join_broken_word_head(cleaned)
    cleaned = _join_line_break_hyphens(cleaned)
    cleaned = re.sub(r"\bt\s+heme\b", "theme", cleaned)
    cleaned = re.sub(r"\bp\s+rayers\b", "prayers", cleaned)
    cleaned = re.sub(r"\bp\s+rayer\b", "prayer", cleaned)
    cleaned = re.sub(r"\bacti\s+on\b", "action", cleaned)
    cleaned = re.sub(r"\ban\s+d\b", "and", cleaned)
    cleaned = re.sub(r"\bZInthe\b", "In the", cleaned)
    cleaned = re.sub(r"\bInthe\b", "In the", cleaned)
    cleaned = re.sub(r"\binthe\b", "in the", cleaned)
    cleaned = re.sub(r"\boutinto\b", "out into", cleaned)
    cleaned = re.sub(r"\b(\d{1,2})tl\b", r"\1th", cleaned)
    cleaned = re.sub(r"(\d)([ap]\.m\.?)", r"\1 \2", cleaned, flags=re.I)
    cleaned = repair_broken_superscripts(cleaned)
    cleaned = repair_punctuation_spacing(cleaned)
    cleaned = readable_pass(cleaned)
    cleaned = drop_photo_junk_tokens(cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()
    return _unpark_urls(cleaned, parked_urls)


def clean_ocr_line(text: str) -> str:
    """Remove common OCR duplication artefacts before HTML render."""
    if not text:
        return text
    return _clean_ocr_line_cached(str(text))


def _once(match: re.Match) -> str:
    """"CHEQUES CHEQUES" was printed twice for its shadow. "1800 66 66 66" is Childline's number, "10am 10am" are two Masses, "No Mass No Mass" two
    churches, and "THE PARISH OFFICE The Parish Office will close" a heading and its sentence."""
    twice = match[0].split() == match[1].split() * (len(match[0].split()) // len(match[1].split()))
    return match[1] if twice and match[1].isupper() and not re.search(r"\d", match[0]) else match[0]


@functools.lru_cache(maxsize=200_000)
def _clean_ocr_line_cached(text: str) -> str:
    cleaned = collapse_ocr_spacing(text)
    # 1717th → 17th
    cleaned = _ORDINAL_DUP_RE.sub(r"\1\2", cleaned)
    # 1 7th → 17th (common OCR split)
    cleaned = _SPACE_ORDINAL_RE.sub(r"\1\2\3", cleaned)
    # SUNDAYth SUNDAY → SUNDAY
    cleaned = _WORD_TH_DUP_RE.sub(r"\1", cleaned)
    # A heading printed twice, one on the other: "SUNDAY SUNDAY". Until 25/12/2026 every repeated word went, and with it half of the
    # telephone numbers of Childline (1800 66 66 66), Pieta House (1800 247 247) and the Samaritans.
    prev = None
    while prev != cleaned:
        prev = cleaned
        cleaned = _WORD_DUP_RE.sub(_once, cleaned)
        cleaned = _PHRASE_DUP_RE.sub(_once, cleaned)
    # Glued duplicates per whitespace token
    cleaned = " ".join(collapse_glued_duplicate_token(tok) for tok in cleaned.split(" "))
    # Also collapse whole-line glued duplicates with no spaces
    cleaned = collapse_glued_duplicate_token(cleaned)
    # Glued phrase repeats: WE PRAY FOR OUR DEADWE PRAY FOR OUR DEAD
    prev = None
    while prev != cleaned:
        prev = cleaned
        cleaned = re.sub(r"([A-Z][A-Z'’ ]{4,60}?)\1", r"\1", cleaned)
    cleaned = re.sub(r"([,;:])\1+", r"\1", cleaned)
    cleaned = re.sub(r"(?<!\.)\.\.(?!\.)", ".", re.sub(r"\.{4,}", "…", cleaned))
    # ORDINARY TIME.ORDINARY TIME. → ORDINARY TIME.
    cleaned = re.sub(r"\b([A-Z][A-Z ]{2,40})\.\1\b", r"\1", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()
    return cleaned


def linkify(text):
    """Convert escaped text emails, URLs, and phone numbers into HTML links."""
    if not text:
        return text or ""
    text = _TLD_GLUE.sub(r"\1 ", text)
    placeholders = []

    def stash(replacement):
        token = f"__LINKIFY_{len(placeholders)}__"
        placeholders.append(replacement)
        return token

    def split_trailing_punctuation(value):
        trailing = ""
        while value and value[-1] in ".,;:!?":
            trailing = value[-1] + trailing
            value = value[:-1]
        open_parens = value.count("(")
        close_parens = value.count(")")
        while value.endswith(")") and close_parens > open_parens:
            trailing = ")" + trailing
            value = value[:-1]
            close_parens -= 1
        return value, trailing

    def replace_email(match):
        email = match.group(0)
        escaped_email = html_utils.escape(email, quote=True)
        return stash(
            f'<a href="mailto:{escaped_email}" target="_blank" rel="noopener noreferrer">'
            f"{escaped_email}</a>"
        )

    def replace_url(match):
        url = match.group(0)
        trimmed_url, trailing = split_trailing_punctuation(url)
        href = trimmed_url if trimmed_url.startswith(("http://", "https://")) else f"https://{trimmed_url}"
        escaped_href = html_utils.escape(href, quote=True)
        escaped_text = html_utils.escape(trimmed_url)
        link = (
            f'<a href="{escaped_href}" target="_blank" rel="noopener noreferrer">'
            f"{escaped_text}</a>"
        )
        return f"{stash(link)}{trailing}"

    def replace_phone(match):
        phone = match.group(0)
        href = to_tel_href(phone)
        if not href:
            return phone
        escaped_phone = html_utils.escape(phone)
        escaped_href = html_utils.escape(href, quote=True)
        return stash(
            f'<a href="tel:{escaped_href}" style="color:#1d4ed8;font-weight:600;">'
            f"{escaped_phone}</a>"
        )

    linked = EMAIL_PATTERN.sub(replace_email, text)
    linked = URL_PATTERN.sub(replace_url, linked)
    linked = PHONE_PATTERN.sub(replace_phone, linked)

    for i, replacement in enumerate(placeholders):
        linked = linked.replace(f"__LINKIFY_{i}__", replacement)
    return linked


_ANCHOR_RE = re.compile(r"(<a\b[^>]*>.*?</a>)", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"(<[^>]+>)")
_SKIP_BLOCK_RE = re.compile(
    r"(<(?:script|style)\b[^>]*>.*?</(?:script|style)>)",
    re.IGNORECASE | re.DOTALL,
)


def linkify_html(fragment: str) -> str:
    """Link emails and web addresses in text. Leave a link that is already there."""
    if not fragment:
        return fragment or ""

    def link_outside_anchors(chunk: str) -> str:
        pieces = _ANCHOR_RE.split(chunk)
        out: list[str] = []
        for piece in pieces:
            if piece.lower().startswith("<a"):
                out.append(piece)
                continue
            for bit in _HTML_TAG_RE.split(piece):
                if bit.startswith("<"):
                    out.append(bit)
                else:
                    out.append(linkify(bit))
        return "".join(out)

    blocks = _SKIP_BLOCK_RE.split(fragment)
    return "".join(
        block if block.lower().startswith(("<script", "<style")) else link_outside_anchors(block)
        for block in blocks
    )


def _escape_html(value):
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _render_inline(text):
    """Escape one line of OCR text and apply bold + links."""
    text = clean_ocr_line(text)
    text = _escape_html(text)
    text = BOLD_MD_PATTERN.sub(r"<strong>\1</strong>", text)
    return linkify(text)


_BR = re.compile(r"\s*<\s*br\s*/?\s*>\s*", re.I)


def _render_lines(text: str) -> str:
    """"9:00 am Mass<br>11:30 pm Vigil Mass" in one box of a table are two lines. They had become "9:00am Vigil Mass"."""
    return "<br>".join(_render_inline(part) for part in _BR.split(text) if part.strip())


def _is_table_row(line):
    s = line.strip()
    return s.startswith("|") and s.endswith("|") and s.count("|") >= 2


def _is_table_separator(line):
    s = line.strip()
    return bool(re.fullmatch(r"\|?[\s:\-|]+\|?", s)) and "-" in s


def _table_cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _render_table(rows):
    """Turn a block of markdown table rows into a styled HTML table."""
    has_header = any(_is_table_separator(r) for r in rows)
    body = [r for r in rows if not _is_table_separator(r)]
    if not body:
        return ""
    out = ['<table class="b-table">']
    for idx, row in enumerate(body):
        tag = "th" if has_header and idx == 0 else "td"
        cells = _table_cells(row)
        out.append("<tr>" + "".join(f"<{tag}>{_render_lines(c)}</{tag}>" for c in cells) + "</tr>")
    out.append("</table>")
    return "\n".join(out)


def render_markdown_lines(lines: list[str]) -> list[str]:
    """Render one page's OCR lines into HTML.

    Consecutive body lines become one ``<p>`` joined with ``<br>`` so the
    reader is not full of empty gaps (one paragraph tag per OCR line).
    """
    lines = [part for line in lines for part in ([line] if _is_table_row(line) else _BR.split(line))]
    parts: list[str] = []
    body_buf: list[str] = []
    i = 0
    total = len(lines)

    def flush_body() -> None:
        nonlocal body_buf
        if not body_buf:
            return
        rendered = "<br>\n".join(_render_inline(line) for line in body_buf)
        parts.append(f"<p>{rendered}</p>")
        body_buf = []

    while i < total:
        line = IMAGE_MD_PATTERN.sub("", lines[i]).rstrip()
        if not line.strip():
            flush_body()
            i += 1
            continue
        if _is_table_row(line):
            flush_body()
            block = []
            while i < total:
                row = IMAGE_MD_PATTERN.sub("", lines[i]).rstrip()
                if _is_table_row(row):
                    block.append(row)
                    i += 1
                else:
                    break
            table_html = _render_table(block)
            if table_html:
                parts.append(table_html)
            continue
        if HR_MD_PATTERN.match(line):
            flush_body()
            parts.append("<hr>")
            i += 1
            continue
        heading = HEADING_MD_PATTERN.match(line)
        if heading:
            flush_body()
            level = min(len(heading.group(1)), 3)
            tag = {1: "h2", 2: "h3", 3: "h4"}[level]
            css_class = {1: "b-title", 2: "b-head", 3: "b-sub"}[level]
            parts.append(
                f'<{tag} class="{css_class}">{_render_inline(heading.group(2).strip())}</{tag}>'
            )
            i += 1
            continue
        head, rest = split_heading_prefix(line.strip())
        if head and not rest:
            flush_body()
            parts.append(f'<h3 class="b-head">{_render_inline(head)}</h3>')
            i += 1
            continue
        if head and rest:
            flush_body()
            parts.append(f'<h3 class="b-head">{_render_inline(head)}</h3>')
            body_buf.append(rest)
            i += 1
            continue
        body_buf.append(line)
        i += 1
    flush_body()
    return parts


def build_html_content(pages_text):
    parts = []
    for i, lines in enumerate(pages_text, start=1):
        if i > 1:
            parts.append("<hr>")
        parts.append(f'<p class="page-label">Page {i}</p>')
        parts.extend(render_markdown_lines(lines))
    return "\n".join(parts)


def build_stub_html_content(reason: str) -> str:
    safe = html_utils.escape(reason)
    return (
        '<div class="ocr-failed-banner" role="alert">'
        "⚠️ OCR failed this week — use the original PDF above for the full text."
        "</div>\n"
        '<p class="page-label">Page 1</p>\n'
        f"<p><strong>OCR text is temporarily unavailable.</strong> {safe}</p>\n"
        "<p>Please use the original PDF until the next harvest run completes.</p>"
    )


def write_stub_and_fail(date: str, reason: str) -> None:
    """Write a failed-OCR page and exit so CI cannot treat the stub as success."""
    content = build_stub_html_content(reason)
    output_filename = f"bulletin-{date}.html"
    html = HTML_TEMPLATE.format(date=date, css=CSS, content=content)
    with open(output_filename, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Stub output saved to: {output_filename}")
    print(f"::error::OCR stub written — {reason}")
    sys.exit(1)


def _to_be_believed(readers: list[str | None]) -> list[str | None]:
    """The readers whose words may stand on a page. OCR.space is plain OCR like Tesseract: a letter wrong in the name of a dead parishioner, or a
    digit in an hour of Mass. What only that one read counts as not read: the page sends people to the newsletter, and the next run asks again."""
    from ocr.vision_cache import WEAK_READERS

    return [None if who and any(name in who for name in WEAK_READERS) else who for who in readers]


def words_of_pictures(pdf_path, pages_text, leave_out):
    """The words of the posters on typed pages, below those of the page (ocr/picture_words.py). *leave_out*: pages that were read as a whole."""
    from ocr import picture_words

    try:
        found = picture_words.find(pdf_path, pages_text, leave_out)
        if not found:
            return pages_text
        read, _ = ocr_selected_images_with_fallbacks(picture_words.draw(pdf_path, found), share_of_time=0.5)
        lines = [part if who else None for part, who in zip(read, _to_be_believed(LAST_SPARSE_READERS))] if read else [None] * len(found)
        print(f"  Pictures with words on typed pages: {sum(part is not None for part in lines)} of {len(found)} read.")
        return picture_words.add(pages_text, found, lines)
    except Exception as exc:  # noqa: BLE001 - the typed words are worth more than a picture's
        print(f"::warning::The pictures on typed pages were not looked at ({type(exc).__name__}: {str(exc)[:200]}).")
        return pages_text


def main():
    if len(sys.argv) != 3:
        print("Usage: python convert_bulletin.py <pdf_file> <YYYY-MM-DD>")
        sys.exit(1)

    pdf_file = sys.argv[1]
    date = sys.argv[2]

    if not os.path.isfile(pdf_file):
        print(f"Error: '{pdf_file}' not found.")
        sys.exit(1)

    print(f"Converting '{pdf_file}' for date {date} ...")
    pages_text = None
    provider_used = None
    images = None
    native_all = None
    vision_indexes = None
    beside_typed = []  # pages with a few typed words above a picture that holds the newsletter
    sparse_reader = None  # who read the sparse pages (GAMEPLAN 14g count)
    pages_read = set()  # the pages one of the readers answered for

    try:
        from ocr.sparse_page_ocr import vision_page_cap

        native_all = extract_all_page_lines(pdf_file)
        vision_indexes = choose_vision_page_indexes(native_all, max_pages=vision_page_cap())
        if vision_indexes is not None:
            beside_typed = [n for n in pictures_below_a_heading(pdf_file, native_all) if n not in vision_indexes]
            vision_indexes = vision_indexes + beside_typed
        if vision_indexes == []:
            pages_text = native_all
            provider_used = "Tier0-text"
            print(
                f"  Embedded PDF text on all {len(native_all)} page(s) — skipping vision OCR."
            )
            print("0 sparse pages sent to vision")
        elif vision_indexes is not None:
            pages_text = [list(lines or []) for lines in native_all]
            provider_used = "Tier0-text"
            print(
                f"{len(vision_indexes)} sparse pages sent to vision"
            )
    except Exception as e:
        print(f"  Embedded-text check failed ({type(e).__name__}: {e}).")

    mistral_api_key = os.environ.get("MISTRAL_API_KEY")
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    github_token = os.environ.get("GITHUB_TOKEN")
    openai_api_key = os.environ.get("OPENAI_API_KEY")
    has_vision_keys = bool(
        mistral_api_key or gemini_api_key or os.environ.get("GROQ_API_KEY") or github_token or openai_api_key
    )

    if not has_vision_keys:
        print("No vision OCR keys set — trying Tier 0 text extraction only ...")
        try:
            tier0_pages = extract_text_pages(pdf_file)
            if tier0_pages:
                pages_text = tier0_pages
                provider_used = "Tier0-text"
                print(f"  Tier 0 succeeded on {len(tier0_pages)} page(s).")
            else:
                print("  Tier 0 skipped — PDF looks scanned or image-only.")
        except Exception as e:
            print(f"  Tier 0 failed ({type(e).__name__}: {e}).")

    if pages_text is None and not has_vision_keys:
        print("No OCR API keys set and Tier 0 did not apply — writing stub HTML.")
        write_stub_and_fail(date, "No OCR provider configured for this run.")

    if pages_text is not None and vision_indexes and has_vision_keys:
        vision_pages = None
        sparse_provider = None
        from ocr.sparse_page_ocr import (
            MAX_PICTURE_PAGES_PER_PDF,
            mark_mistral_unusable,
            mistral_usable,
        )

        if mistral_usable():
            try:
                vision_pages, sparse_provider = ocr_pages_with_mistral(pdf_file, vision_indexes)
            except Exception as e:
                print(f"::warning::Mistral OCR failed ({type(e).__name__}: {e}). Mistral is off for the rest of this run.")
                mark_mistral_unusable(f"{type(e).__name__}: {e}")
                vision_pages = None
        if not vision_pages and len(vision_indexes) > MAX_PICTURE_PAGES_PER_PDF:
            vision_indexes = vision_indexes[:MAX_PICTURE_PAGES_PER_PDF]  # the free readers have a daily allowance
        page_readers = [sparse_provider] * len(vision_pages or []) if vision_pages else []
        asked_readers: list[str | None] = []
        if not vision_pages:
            try:
                sparse_images = pdf_images_for_pages(pdf_file, vision_indexes)
                vision_pages, sparse_provider = ocr_selected_images_with_fallbacks(sparse_images)
                page_readers, asked_readers = _to_be_believed(LAST_SPARSE_READERS), list(LAST_SPARSE_READERS)
            except Exception as e:
                print(f"  Sparse-page vision failed ({type(e).__name__}: {e}).")
                vision_pages = None
        if vision_pages:
            # A page no reader answered keeps its own PDF text.
            read = [
                (idx, lines)
                for idx, lines, who in zip(vision_indexes, vision_pages, page_readers)
                if who
            ]
            pages_text = merge_vision_into_pages(
                pages_text, [idx for idx, _ in read], [lines for _, lines in read]
            )
            for idx in {idx for idx, _ in read} & set(beside_typed):
                typed = list(native_all[idx])
                pages_text[idx] = typed + [line for line in pages_text[idx] if line.strip("#* ") not in {one.strip("#* ") for one in typed}]
            provider_used = f"Tier0+{sparse_provider}"
            sparse_reader = asked_readers or page_readers  # the count names every one of them
            few = {idx for idx, words in zip(vision_indexes, LAST_WORDS_SEEN) if words is not None and words < 8}  # a photo of the crib
            pages_read = {idx for idx, lines in read if idx in few or sum(len(line.strip()) for line in lines or []) >= 30}
    elif pages_text is None and native_all:
        print(f"{len(native_all)} sparse pages sent to vision")

    from ocr.sparse_page_ocr import mark_mistral_unusable, mistral_usable

    if pages_text is None and mistral_api_key and not mistral_usable():
        print("Mistral already failed earlier in this run — skipping it.")
    elif pages_text is None and mistral_api_key:
        for attempt in (1, 2):
            label = "Trying" if attempt == 1 else "Retrying"
            print(f"{label} Mistral OCR (mistral-ocr-latest) on PDF ...")
            try:
                mistral_pages = ocr_with_mistral(pdf_file)
                pages_text = [page_text.splitlines() for page_text in mistral_pages]
                provider_used = "Mistral"
                print(f"  Mistral OCR succeeded on {len(mistral_pages)} page(s).")
                break
            except Exception as e:
                print(f"  Mistral OCR failed ({type(e).__name__}: {e}).")
                if attempt == 2:
                    print("::warning::Mistral OCR failed twice. Mistral is off for the rest of this run.")
                    mark_mistral_unusable(f"{type(e).__name__}: {e}")
    elif pages_text is None:
        print("MISTRAL_API_KEY not set, skipping Mistral OCR ...")

    if pages_text is None:
        if not gemini_api_key:
            print("GEMINI_API_KEY not set, skipping Gemini OCR ...")
        else:
            if images is None:
                print("Preparing PDF pages for image OCR ...")
                images = pdf_to_images(pdf_file)
                print(f"  {len(images)} page(s) found.")
            print("Running image OCR with Gemini (Flash-Lite list) fallback ...")
            try:
                pages_text, provider_used = ocr_images_with_gemini(images)
            except Exception as e:
                print(f"  Gemini OCR failed ({type(e).__name__}: {e}).")

    if pages_text is None:
        if not github_token:
            print("GITHUB_TOKEN not set, skipping GitHub Models OCR ...")
        else:
            if images is None:
                print("Preparing PDF pages for image OCR ...")
                images = pdf_to_images(pdf_file)
                print(f"  {len(images)} page(s) found.")
            print("Running image OCR with GitHub Models (gpt-4o-mini) fallback ...")
            try:
                pages_text, provider_used = ocr_images_with_github_models(images)
            except Exception as e:
                print(f"  GitHub Models OCR failed ({type(e).__name__}: {e}).")

    if pages_text is None:
        if not openai_api_key:
            print("OPENAI_API_KEY not set, skipping OpenAI OCR ...")
        else:
            if images is None:
                print("Preparing PDF pages for image OCR ...")
                images = pdf_to_images(pdf_file)
                print(f"  {len(images)} page(s) found.")
            print("Running image OCR with OpenAI gpt-4o-mini fallback ...")
            try:
                pages_text, provider_used = ocr_images_with_openai(images)
            except Exception as e:
                print(f"  OpenAI OCR failed ({type(e).__name__}: {e}).")
                pages_text = None

    if pages_text is None and has_vision_keys:
        print("Vision OCR unavailable — trying Tier 0 text extraction as fallback ...")
        try:
            tier0_pages = extract_text_pages(pdf_file)
            if tier0_pages:
                pages_text = tier0_pages
                provider_used = "Tier0-text"
                print(f"  Tier 0 fallback succeeded on {len(tier0_pages)} page(s).")
                print(
                    "::warning::Tier 0 plain PDF text was used — "
                    "bulletin will lack formatted tables and headings."
                )
            else:
                print("  Tier 0 fallback skipped — PDF looks scanned or image-only.")
        except Exception as e:
            print(f"  Tier 0 fallback failed ({type(e).__name__}: {e}).")

    if pages_text is None:
        print("All OCR providers failed — writing stub HTML.")
        write_stub_and_fail(date, "Vision OCR failed and no embedded PDF text was found.")

    try:
        from ocr.quota_log import record_convert_run

        record_convert_run(provider_used, pages_text, vision_indexes)
    except Exception as exc:  # noqa: BLE001
        print(f"  OCR quota log skipped ({type(exc).__name__}: {exc}).")

    try:
        from ocr import reader_count
        from ocr.quota_log import repo_root

        counts = reader_count.page_counts(
            provider_used, len(pages_text or []), vision_indexes, sparse_reader
        )
        reader_count.record(
            repo_root(),
            date,
            reader_count.diocese_from_pdf(pdf_file),
            counts,
        )
        print("  Pages by reader: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    except Exception as exc:  # noqa: BLE001
        print(f"  Reader count skipped ({type(exc).__name__}: {exc}).")

    from ocr.sparse_page_ocr import fill_sparse_ocr_pages, leave_unread_pictures_blank, pages_to_see, repair_image_page_ocr

    print("Filling sparse / banner-only mega pages from page images ...")
    pages_text = fill_sparse_ocr_pages(pdf_file, pages_text)
    pages_text = prefer_embedded_page_text(pdf_file, pages_text)
    print("Repairing smashed image-only pages with column OCR ...")
    pages_text = repair_image_page_ocr(pdf_file, pages_text)
    if provider_used and provider_used.startswith("Tier0"):  # otherwise one reader read the whole book
        pages_text = leave_unread_pictures_blank(pages_text, native_all, pages_read, pages_to_see(pdf_file, native_all))
        pages_text = words_of_pictures(pdf_file, pages_text, set(vision_indexes or []))

    print("Building HTML ...")
    content = build_html_content(pages_text)

    output_filename = f"bulletin-{date}.html"
    html = HTML_TEMPLATE.format(date=date, css=CSS, content=content)

    with open(output_filename, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\nDone! Output saved to: {output_filename}")
    print(f"Summary: Processed {len(pages_text)} page(s) using {provider_used}.")


if __name__ == "__main__":
    main()
