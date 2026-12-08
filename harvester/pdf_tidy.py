"""Tidy one parish's newsletter PDF before it goes into the diocese mega PDF.

Four jobs (Frank, 07/12/2026), all conservative, all logged:

1. **Broken-in-browser pages.**  Blaris (Lisburn) uses Adobe-Japan1 CID fonts
   (Kozuka) with no ToUnicode map.  The site's PDF.js is not given a CMap
   folder, so it cannot load those fonts and draws the coloured boxes with no
   text in them.  Pages that use such fonts are re-drawn as a 150 dpi image
   with an invisible text layer on top, so they read the same everywhere.
2. **Chaff.**  Blank or near-blank pages (>= 97% white AND < 30 characters)
   are dropped.  Never page 1; never a page with a date, Mass times or more
   than ~30 words.
3. **Filler in long newsletters.**  Over 6 pages, pages that are clearly only
   printed Mass texts/readings, colouring/puzzle sheets or copied reflections
   are dropped.  Page 1 and every page with anything useful stay.  Adverts
   stay in the PDF (parishes depend on sponsors).
4. **Advert pages are flagged** so the text version (OCR) can leave them out.

Nothing here ever raises into the harvest: callers get ``None`` back on any
problem and use the original file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

MAX_PAGES_BEFORE_FILLER_TRIM = 6
BLANK_WHITE_FRACTION = 0.97
BLANK_MAX_CHARS = 30
BLANK_MAX_WORDS = 30
FLATTEN_DPI = 150
FLAT_FRACTION = 0.90          # >= 90% one flat colour (white, black, anything) ...
FLAT_MAX_CHARS = 30           # ... and < 30 characters, no date / Mass time: chaff
CROP_MAX_AREA = 0.80          # crop only when the content fills <= 80% of the page
CROP_MARGIN = 0.04            # keep ~4% of the page width/height around the content
CROP_HEADER_STRIP = 24.0      # room for the combined-PDF parish banner on cropped pages
LOWRES_DPI = 100              # image pages sharper than this are fine; below is logged

_MONTHS = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
    r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)
_DATE_RE = re.compile(
    rf"\b\d{{1,2}}\s*(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{_MONTHS})\b|"
    rf"\b(?:{_MONTHS})\s+\d{{1,2}}\b|\b\d{{1,2}}[/.]\d{{1,2}}[/.](?:\d{{2}}|\d{{4}})\b",
    re.I,
)
_TIME_RE = re.compile(
    r"\b\d{1,2}(?:[.:]\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)(?![a-z])|\b\d{1,2}\.\d{2}\b|\bnoon\b|o'clock",
    re.I,
)
_USEFUL_RE = re.compile(
    r"baptisms\b|baptism of|anniversar|deceased|recently died|funeral|rosary|confession|reconciliation|"
    r"adoration|novena|parish office|parish priest|notices?\b|second collection|"
    r"mass intentions|mass times|masses\b|christmas|\blent\b|raffle|lotto|"
    r"meeting|pilgrimage|retreat|first communion",
    re.I,
)
_LITURGY_MARKERS = (
    "a reading from", "the word of the lord", "responsorial psalm", "gospel acclamation",
    "the gospel of the lord", "prayer over the offerings", "eucharistic prayer", "lamb of god",
    "i confess to almighty", "lord, have mercy", "glory to god", "holy, holy", "the lord be with you",
    "let us pray", "introductory rites", "concluding rites", "communion antiphon", "entrance antiphon",
    "prayer of the faithful", "the creed", "first reading", "second reading", "gospel reading",
)
_PUZZLE_MARKERS = (
    "colour in", "colouring", "coloring", "word search", "wordsearch", "crossword", "puzzle",
    "spot the difference", "join the dots", "kids' corner", "kids corner", "children's page",
    "children’s page", "activity sheet", "maze",
)
_REFLECTION_MARKERS = (
    "sunday reflection", "gospel reflection", "thought for the week", "weekly reflection",
    "daily reflections", "a reflection on the gospel", "homily for", "reflection on the readings",
)
_ADVERT_MARKERS = (
    "to advertise", "please support our advertisers", "support our advertisers", "sponsored by",
    "our sponsors", "advertise with us", "advertising enquiries", "advertisers",
)
_BUSINESS_WORDS = re.compile(
    r"\bltd\b|\blimited\b|funeral director|solicitor|insurance|plumb|electri|garage|"
    r"pharmacy|opticians?|estate agent|builders?|auctioneer|taxi|hotel|restaurant|"
    r"supermarket|bakery|butcher|accountant|dental|hair|www\.|\.com\b|\.ie\b|\.co\.uk",
    re.I,
)
_PHONE_RE = re.compile(r"\b0\d{2,4}[\s-]?\d{3}[\s-]?\d{3,4}\b|\b0\d{3}[\s-]?\d{6,7}\b")

# Adobe character collections whose CID fonts need a CMap resource in PDF.js.
_CJK_ORDERINGS = {"Japan1", "GB1", "CNS1", "Korea1", "KR"}


@dataclass
class TidyReport:
    original_pages: int
    kept: list[int] = field(default_factory=list)  # original 0-based indexes, in order
    dropped: list[tuple[int, str, str]] = field(default_factory=list)  # (idx, kind, why)
    flattened: list[int] = field(default_factory=list)
    advert: list[int] = field(default_factory=list)  # original 0-based indexes (kept pages)
    changed: bool = False
    cropped: dict[int, tuple[float, float]] = field(default_factory=dict)  # idx -> (content w, h) as page fractions
    lowres: list[tuple[int, int]] = field(default_factory=list)  # (idx, dpi) full-page images below LOWRES_DPI
    stale_web_date: date | None = None  # web-page capture whose newest date is before the target week
    repaired: list[tuple[int, str]] = field(default_factory=list)  # (idx, what) broken colour profile / render error fixed

    @property
    def dropped_kinds(self) -> set[str]:
        return {k for _, k, _ in self.dropped}

    def log_lines(self, parish: str) -> list[str]:
        out = []
        for idx, kind, why in self.dropped:
            out.append(f"    ✂️  {parish}: dropped page {idx + 1} of {self.original_pages} ({kind}: {why})")
        if self.flattened:
            pages = ", ".join(str(i + 1) for i in self.flattened)
            out.append(
                f"    🖼️  {parish}: re-drew page(s) {pages} as images (fonts the in-browser viewer cannot show)"
            )
        for idx, what in self.repaired:
            out.append(f"    \U0001fa79 {parish}: page {idx + 1} repaired ({what}) so the in-browser viewer can draw it")
        if self.cropped:
            pages = ", ".join(str(i + 1) for i in sorted(self.cropped))
            out.append(f"    \u2702\ufe0f  {parish}: cropped empty margins on page(s) {pages} so the content reads bigger")
        for idx, dpi in self.lowres:
            out.append(f"    \U0001f50d {parish}: page {idx + 1} is a low-resolution image (~{dpi} dpi) - ask the parish for a better file")
        if self.stale_web_date:
            out.append(
                f"    \u26a0\ufe0f  {parish}: web-page capture whose newest date is {self.stale_web_date.isoformat()}, "
                "older than this week - the page may not have been updated"
            )
        if self.advert:
            pages = ", ".join(str(i + 1) for i in self.advert)
            out.append(f"    📢 {parish}: advert page(s) {pages} kept in PDF, left out of the text version")
        return out


def _words(text: str) -> int:
    return len(re.findall(r"[^\W\d_]{2,}", text or ""))


def has_useful_signal(text: str) -> bool:
    """A date, a time, or a parish-notice word: such a page is never dropped."""
    return bool(_DATE_RE.search(text) or _TIME_RE.search(text) or _USEFUL_RE.search(text))


def is_liturgy_filler(text: str) -> bool:
    """Printed Mass texts / readings, puzzles or copied reflections - nothing local."""
    low = (text or "").lower()
    if has_useful_signal(_strip_liturgy_noise(text)):
        return False
    liturgy = sum(1 for m in _LITURGY_MARKERS if m in low)
    if liturgy >= 2:
        return True
    if any(m in low for m in _PUZZLE_MARKERS) and _words(text) < 250:
        return True
    return any(m in low for m in _REFLECTION_MARKERS) and liturgy >= 1


def _strip_liturgy_noise(text: str) -> str:
    """Remove words that are normal inside printed liturgy so they do not look like notices."""
    t = re.sub(r"(?i)\bmass(?:es)?\b|\bchristmas\b|\bnotices?\b|\bbaptism\b|\bbaptist\b|\bconfession\b|\bconfess\b|\badoration\b", " ", text or "")
    # Scripture references like 3:8-14 or 40:1-5 are not times; the time rule needs am/pm
    # or a dotted time, so nothing else to strip.
    return t


def is_advert_page(text: str, n_images: int = 0) -> bool:
    """Conservative: sponsor/advert pages only, never a page with Mass times, dates or notices."""
    low = (text or "").lower()
    if has_useful_signal(text):
        # An ad page can carry a phone number "0.." but never a Mass time or date; the helper
        # above treats a dotted time like 028.9267 loosely, so re-check on text w/o phones.
        stripped = _PHONE_RE.sub(" ", text)
        if _DATE_RE.search(stripped) or re.search(r"\b\d{1,2}(?:[.:]\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)\b", stripped, re.I):
            return False
        if re.search(r"(?i)baptis|anniversar|deceased|rosary|confession|adoration|parish office|"
                     r"mass intentions|mass times|\bmasses\b|second collection|notices", stripped):
            return False
    words = _words(text)
    marker = any(m in low for m in _ADVERT_MARKERS)
    phones = len(_PHONE_RE.findall(text))
    biz = len(_BUSINESS_WORDS.findall(text))
    if marker and words < 150:
        return True
    if phones >= 4 and biz >= 3 and words < 400:
        return True
    if n_images >= 8 and words < 40 and (phones >= 1 or biz >= 1 or marker):
        return True
    return False


def needs_flatten_fonts(doc_path: Path) -> set[int]:
    """0-based pages that use CJK-collection CID fonts without ToUnicode (PDF.js cannot load them)."""
    import pypdf

    bad: set[int] = set()
    reader = pypdf.PdfReader(str(doc_path))
    for idx, page in enumerate(reader.pages):
        try:
            res = page.get("/Resources")
            res = res.get_object() if res is not None else None
            fonts = res.get("/Font") if res else None
            fonts = fonts.get_object() if fonts is not None else None
            if not fonts:
                continue
            for ref in fonts.values():
                font = ref.get_object()
                if font.get("/Subtype") != "/Type0" or "/ToUnicode" in font:
                    continue
                desc = font.get("/DescendantFonts")
                desc = desc.get_object() if desc is not None else None
                if not desc:
                    continue
                info = desc[0].get_object().get("/CIDSystemInfo")
                if info is not None and str(info.get_object().get("/Ordering", "")) in _CJK_ORDERINGS:
                    bad.add(idx)
                    break
        except Exception:
            continue
    return bad


def _white_fraction(page) -> float:
    import pymupdf

    pix = page.get_pixmap(dpi=36, colorspace=pymupdf.csGRAY)
    samples = pix.samples
    if not samples:
        return 1.0
    white = sum(1 for b in samples if b >= 245)
    return white / len(samples)


def _gray_samples(page, dpi: int = 36):
    import pymupdf

    pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    return pix.samples, pix.width, pix.height


def flat_fraction(page) -> tuple[float, int]:
    """(share of the page that is one flat colour, that colour 0-255)."""
    samples, _w, _h = _gray_samples(page)
    if not samples:
        return 1.0, 255
    counts = [0] * 32
    for b in samples:
        counts[b >> 3] += 1
    best = max(range(32), key=counts.__getitem__)
    # include the neighbouring bucket so anti-aliased / gradient-free fills count as one colour
    near = counts[best] + (counts[best - 1] if best > 0 else 0) + (counts[best + 1] if best < 31 else 0)
    return near / len(samples), best * 8 + 4


def content_box(page, dpi: int = 40):
    """Rect (points) holding everything visible on the page: pixels that differ from the
    background, plus every text word and image box. None if nothing found."""
    import pymupdf

    samples, w, h = _gray_samples(page, dpi)
    if not samples or not w or not h:
        return None
    counts = [0] * 256
    for b in samples:
        counts[b] += 1
    bg = max(range(256), key=counts.__getitem__)
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        row = samples[y * w:(y + 1) * w]
        for x, v in enumerate(row):
            if abs(v - bg) > 24:
                if x < x0: x0 = x
                if x > x1: x1 = x
                if y < y0: y0 = y
                if y > y1: y1 = y
    boxes = []
    if x1 >= 0:
        k = 72.0 / dpi
        boxes.append(pymupdf.Rect((x0 - 1) * k, (y0 - 1) * k, (x1 + 2) * k, (y1 + 2) * k))
    for wd in page.get_text("words"):
        boxes.append(pymupdf.Rect(wd[:4]))
    try:
        for info in page.get_image_info():
            boxes.append(pymupdf.Rect(info["bbox"]))
    except Exception:
        pass
    boxes = [b for b in boxes if not b.is_empty and not b.is_infinite]
    if not boxes:
        return None
    r = pymupdf.Rect(boxes[0])
    for b in boxes[1:]:
        r |= b
    return r & page.rect


def crop_rect_for(page):
    """The tighter rect to keep (content + ~4% margin), or None when cropping would not help."""
    import pymupdf

    if page.rotation:
        return None
    pr = page.rect
    box = content_box(page)
    if box is None or box.is_empty:
        return None
    if box.width < pr.width * 0.2 or box.height < pr.height * 0.1:
        return None  # tiny specks: leave alone
    mx, my = pr.width * CROP_MARGIN, pr.height * CROP_MARGIN
    crop = pymupdf.Rect(box.x0 - mx, box.y0 - my, box.x1 + mx, box.y1 + my) & pr
    if crop.get_area() > pr.get_area() * CROP_MAX_AREA:
        return None
    for wd in page.get_text("words"):  # never cut text
        if not crop.contains(pymupdf.Rect(wd[:4])):
            return None
    return crop


def low_res_images(page) -> int | None:
    """Lowest effective dpi among images covering >= 40% of the page, if below LOWRES_DPI."""
    worst = None
    try:
        infos = page.get_image_info()
    except Exception:
        return None
    area = page.rect.get_area() or 1.0
    for info in infos:
        import pymupdf

        r = pymupdf.Rect(info["bbox"]) & page.rect
        if r.get_area() < area * 0.4 or r.width <= 0:
            continue
        dpi = int(info.get("width", 0) / (r.width / 72.0))
        if dpi and dpi < LOWRES_DPI and (worst is None or dpi < worst):
            worst = dpi
    return worst


_STALE_DATE_RE = re.compile(
    rf"\b(\d{{1,2}})\s*(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTHS})\b(?:\s+(\d{{4}}))?", re.I)
_MONTH_NUM = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def newest_text_date(text: str, target: date) -> date | None:
    """Newest 'day month [year]' date in *text*, year inferred near *target*."""
    best = None
    for m in _STALE_DATE_RE.finditer(text or ""):
        day, mon, yr = int(m.group(1)), _MONTH_NUM.get(m.group(2)[:3].lower()), m.group(3)
        if not mon:
            continue
        try:
            d = date(int(yr), mon, day) if yr else None
            if d is None:
                for y in (target.year, target.year - 1, target.year + 1):
                    c = date(y, mon, day)
                    if target - timedelta(days=300) <= c <= target + timedelta(days=60):
                        d = c
                        break
        except ValueError:
            continue
        if d and (best is None or d > best):
            best = d
    return best


def is_web_page_capture(doc) -> bool:
    meta = " ".join(str(v) for v in (doc.metadata or {}).values()).lower()
    if any(k in meta for k in ("chromium", "skia", "chrome", "wkhtml", "headless")):
        return True
    return bool(re.search(r"https?://\S+", doc[0].get_text()[:400])) if len(doc) else False


def _flatten_page(out, src_page) -> None:
    import pymupdf

    rect = src_page.rect
    words = src_page.get_text("words")
    pix = src_page.get_pixmap(dpi=FLATTEN_DPI, alpha=False)
    new = out.new_page(width=rect.width, height=rect.height)
    new.insert_image(new.rect, stream=pix.tobytes("jpg", jpg_quality=82))
    for x0, y0, x1, y1, word, *_ in words:
        try:
            size = max(4.0, (y1 - y0) * 0.5)  # smaller keeps MuPDF from merging overlapping words
            new.insert_text((x0, y1 - (y1 - y0) * 0.2), word, fontsize=size, render_mode=3)
        except Exception:
            continue


_RENDER_ERR_RE = re.compile(r"cmsOpenProfile|lcms|icc|error", re.I)


def render_error(page, dpi: int = 20) -> str | None:
    """Render *page* small; return MuPDF's error/warning text if it complains, else None."""
    import pymupdf

    pymupdf.TOOLS.mupdf_warnings()  # clear
    try:
        page.get_pixmap(dpi=dpi, alpha=False)
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"[:120]
    warn = pymupdf.TOOLS.mupdf_warnings()
    if warn and _RENDER_ERR_RE.search(warn):
        return " | ".join(warn.strip().splitlines())[:120]
    return None


def _icc_stream_broken(doc, cs_obj: str) -> tuple[bool, int]:
    """For an ICCBased colour-space object string, (broken?, component count)."""
    m = re.search(r"/ICCBased\s+(\d+)\s+0\s+R", cs_obj)
    if not m:
        return False, 3
    xref = int(m.group(1))
    try:
        n = int(doc.xref_get_key(xref, "N")[1])
    except Exception:
        n = 3
    try:
        data = doc.xref_stream(xref)
    except Exception:
        data = None
    broken = not data or len(data) < 128 or data[36:40] != b"acsp"
    return broken, n if n in (1, 3, 4) else 3


def fix_broken_icc_images(doc) -> list[int]:
    """Replace every colour-space object `[/ICCBased N 0 R]` whose profile is empty/unreadable
    with plain DeviceRGB/Gray/CMYK (page resources, groups and images all point at these
    objects). Pixel data is untouched, so the look is unchanged. Returns the xrefs rewritten.
    Images that carry an inline broken ICC array are rewritten too."""
    fixed: list[int] = []
    names = {1: "/DeviceGray", 3: "/DeviceRGB", 4: "/DeviceCMYK"}
    for xref in range(1, doc.xref_length()):
        try:
            if doc.xref_is_stream(xref):
                continue
            obj = doc.xref_object(xref, compressed=True).strip()
        except Exception:
            continue
        if "/ICCBased" not in obj or not re.fullmatch(r"\[\s*/ICCBased\s+\d+\s+0\s+R\s*\]", obj):
            continue
        broken, n = _icc_stream_broken(doc, obj)
        if broken:
            try:
                doc.update_object(xref, names[n])
                fixed.append(xref)
            except Exception:
                continue
    # images whose ColorSpace is an inline array (not a shared object)
    seen: set[int] = set()
    for i in range(len(doc)):
        try:
            imgs = doc[i].get_images(full=True)
        except Exception:
            continue
        for img in imgs:
            xref = img[0]
            if xref in seen:
                continue
            seen.add(xref)
            try:
                kind, val = doc.xref_get_key(xref, "ColorSpace")
                if kind == "array" and "ICCBased" in val:
                    broken, n = _icc_stream_broken(doc, val)
                    if broken:
                        doc.xref_set_key(xref, "ColorSpace", names[n])
                        fixed.append(xref)
            except Exception:
                continue
    return fixed


def _flatten_in_place(doc, idx: int) -> None:
    import pymupdf

    tmp = pymupdf.open()
    try:
        _flatten_page(tmp, doc[idx])
        doc.insert_pdf(tmp, start_at=idx)
        doc.delete_page(idx + 1)
    finally:
        tmp.close()


def repair_doc(doc, log=None) -> list[tuple[int, str]]:
    """Make every page drawable by PDF.js, keeping the page count: broken ICC images become
    DeviceRGB/Gray; any page MuPDF still errors on is re-drawn as an image with a hidden
    text layer. Returns [(page index, what was done)]."""
    done: list[tuple[int, str]] = []
    errs = {i: render_error(doc[i]) for i in range(len(doc))}  # before: which pages MuPDF complains about
    fixed = fix_broken_icc_images(doc)
    if fixed:
        for i, e in errs.items():
            if e:
                done.append((i, "broken colour profile"))
        if not done:
            done.append((0, "broken colour profile"))
    for i in range(len(doc)):
        err = render_error(doc[i])
        if err:
            try:
                _flatten_in_place(doc, i)
                done.append((i, f"render error, re-drawn as image: {err[:60]}"))
            except Exception as exc:
                done.append((i, f"render error, could not repair ({exc})"))
    if log:
        for i, what in done:
            log(f"page {i + 1}: {what}")
    return sorted(done)


def analyse(src: Path, target: date | None = None) -> tuple[TidyReport, set[int]]:
    """Decide what to drop / flatten / flag. Returns (report, flatten_set)."""
    import pymupdf

    doc = pymupdf.open(str(src))
    try:
        n = len(doc)
        rep = TidyReport(original_pages=n)
        texts = [doc[i].get_text() for i in range(n)]
        images = [len(doc[i].get_images()) for i in range(n)]
        long_issue = n > MAX_PAGES_BEFORE_FILLER_TRIM
        seen: set[str] = set()
        for i in range(n):
            text = texts[i]
            meaningful = re.sub(r"[\s\W_]+", "", text)
            if i > 0:
                if (
                    len(meaningful) < BLANK_MAX_CHARS
                    and _words(text) <= BLANK_MAX_WORDS
                    and not has_useful_signal(text)
                    and _white_fraction(doc[i]) >= BLANK_WHITE_FRACTION
                ):
                    rep.dropped.append((i, "blank", f"{_white_fraction(doc[i]):.0%} white, {len(meaningful)} characters"))
                    continue
                norm = re.sub(r"\s+", " ", text).strip().lower()
                if len(norm) >= 400 and norm in seen:
                    rep.dropped.append((i, "duplicate", "same text as an earlier page"))
                    continue
                seen.add(norm)
                if (
                    len(meaningful) < FLAT_MAX_CHARS
                    and _words(text) <= BLANK_MAX_WORDS
                    and not has_useful_signal(text)
                    and flat_fraction(doc[i])[0] >= FLAT_FRACTION
                ):
                    frac, grey = flat_fraction(doc[i])
                    shade = "dark" if grey < 90 else "flat"
                    rep.dropped.append((i, "blank", f"{frac:.0%} one {shade} colour, {len(meaningful)} characters"))
                    continue
                if long_issue and is_liturgy_filler(text) and not is_advert_page(text, images[i]):
                    rep.dropped.append((i, "filler", "printed readings/prayers, puzzle or copied reflection"))
                    continue
            rep.kept.append(i)
            if i > 0 and is_advert_page(text, images[i]):
                rep.advert.append(i)
        flat = needs_flatten_fonts(src) & set(rep.kept)
        rep.flattened = sorted(flat)
        for i in rep.kept:
            if i in flat:
                continue
            try:
                crop = crop_rect_for(doc[i])
                if crop is not None:
                    pr = doc[i].rect
                    rep.cropped[i] = (round(crop.width / pr.width, 2), round(crop.height / pr.height, 2))
                dpi = low_res_images(doc[i])
                if dpi:
                    rep.lowres.append((i, dpi))
            except Exception:
                continue
        if target is not None and len(doc) and is_web_page_capture(doc):
            newest = newest_text_date("\n".join(texts), target)
            if newest is not None and newest < target - timedelta(days=6):
                rep.stale_web_date = newest
        rep.changed = bool(rep.dropped or flat or rep.cropped)
        return rep, flat
    finally:
        doc.close()


def _crop_page(out, doc, idx: int) -> bool:
    """Redraw page *idx* tighter (vector text kept); False if anything looks off."""
    import pymupdf

    src = doc[idx]
    crop = crop_rect_for(src)
    if crop is None:
        return False
    width = src.rect.width
    scale = width / crop.width
    height = crop.height * scale
    new = out.new_page(width=width, height=height + CROP_HEADER_STRIP)
    new.show_pdf_page(pymupdf.Rect(0, CROP_HEADER_STRIP, width, CROP_HEADER_STRIP + height), doc, idx, clip=crop)
    before = len(src.get_text("words"))
    after = len(new.get_text("words"))
    if after < before:  # text lost: undo
        out.delete_page(len(out) - 1)
        return False
    return True


def tidy_pdf(src: Path, dst: Path, target: date | None = None) -> TidyReport | None:
    """Write the tidied copy of *src* to *dst*.

    Returns the report (``changed`` False means *dst* was not written and the
    original should be used as-is), or None if anything went wrong.
    """
    import pymupdf
    import shutil

    work = None
    repaired: list[tuple[int, str]] = []
    try:
        src = Path(src)
        probe = pymupdf.open(str(src))
        try:
            repaired = repair_doc(probe)
            if repaired:
                work = Path(dst).with_suffix(".fixed.pdf")
                probe.save(str(work), garbage=3, deflate=True)
        finally:
            probe.close()
        if work is not None:
            src = work
        rep, flat = analyse(Path(src), target)
        rep.repaired = repaired
        if repaired and (not rep.changed or not rep.kept):
            shutil.move(str(work), str(dst))
            work = None
            rep.changed = True
            if not rep.kept:
                rep.kept = list(range(rep.original_pages))
            return rep
        if not rep.changed or not rep.kept:
            rep.changed = False
            return rep
        doc = pymupdf.open(str(src))
        out = pymupdf.open()
        try:
            for i in rep.kept:
                if i in flat:
                    _flatten_page(out, doc[i])
                elif i in rep.cropped and _crop_page(out, doc, i):
                    pass
                else:
                    rep.cropped.pop(i, None)
                    out.insert_pdf(doc, from_page=i, to_page=i)
            out.save(str(dst), garbage=3, deflate=True)
        finally:
            out.close()
            doc.close()
        return rep
    except Exception as exc:  # never break a harvest over tidying
        print(f"    ⚠️  PDF tidy skipped ({type(exc).__name__}: {exc})")
        return None
    finally:
        if work is not None:
            Path(work).unlink(missing_ok=True)


def shortened_phrase(kinds: set[str]) -> str:
    """Reader-facing words for what was left out."""
    parts = []
    if "filler" in kinds:
        parts.append("readings and articles")
    if "blank" in kinds:
        parts.append("blank pages")
    if "duplicate" in kinds:
        parts.append("repeated pages")
    return " and ".join(parts) if parts else "extra pages"
