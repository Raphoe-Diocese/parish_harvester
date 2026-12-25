"""Does a newsletter really belong to the parish it is published under?

Shared by ``scripts/verify_parish_identity.py`` (whole-site audit) and the
harvest-time guard in ``harvester/report.py`` (conservative refusal).

Frank 08/12/2026: a published newsletter must name its own parish; a different
parish of the same diocese in the masthead (first ~400 characters) with no own
name anywhere is refused rather than published.
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
MASTHEAD_CHARS = 400

# Irish / Irish-English variants, folded to one spelling on BOTH sides of a match.
_VARIANTS = {
    "gaoth dobhair": "gweedore", "an clochan liath": "dungloe", "na rosa": "rosses",
    "ard an rata": "ardara", "gleann cholm cille": "glencolmcille", "dun luiche": "dunlewey",
    "cloich cheann fhaola": "cloughaneely", "an fal carrach": "falcarragh",
    "gort a choirce": "gortahork", "anagaire": "annagry", "cionn caslach": "kincasslagh",
    "na gleanntai": "glenties", "an bun beag": "bunbeg", "doire beaga": "derrybeg",
    "tir chonaill": "tyrconnell", "dun na ngall": "donegal", "leitir ceanainn": "letterkenny",
    "baile atha cliath": "dublin", "corcaigh": "cork", "ciarrai": "kerry",
    "gaillimh": "galway", "tuaim": "tuam", "doire": "derry", "an uaimh": "navan",
    "port lairge": "waterford", "luimneach": "limerick", "an cabhan": "cavan",
    "ard mhacha": "armagh", "dun dealgan": "dundalk", "baile locha riach": "loughrea",
    "cill airne": "killarney", "trá li": "tralee", "tra li": "tralee",
    "lios tuathail": "listowel", "cill chainnigh": "kilkenny", "an cheathru rua": "carraroe",
}

GENERIC = frozenset("""
st mary marys patrick patricks joseph josephs john johns paul pauls peter peters anne annes
brigid brigids bridget bridgets columba columbas colmcille michael michaels our lady ladys
holy family cross church parish cathedral of the and in sacred heart immaculate conception
assumption saints apostles martyrs irish blessed virgin queen peace redeemer trinity
christ king divine mercy good shepherd name jesus nicholas catherine margaret ita kevin
francis xavier ciaran aidan eunan connell oliver malachy killian fintan finbarr
fachtna brendan mochta laurence lawrence thomas james andrew bernard cuthbert
saint monastery chapel
""".split())

# Words that are not a parish name on their own (never counted as "another parish").
NOT_A_NAME = frozenset("""
cathedral church parish town new old upper lower north south east west mount bridge
saint abbey union chapel central main street road college school
""".split())

# A parish's name that is a feast or a title as well. Every newsletter of the diocese has it at its head once a year: "The Nativity of the
# Lord" on 25 December, "Corpus Christi" in June, "Our Lady of Lourdes" in February. It never says that a paper is that parish's.
FEASTS = frozenset({"nativity", "corpus christi", "our lady of lourdes", "our lady of knock", "star of the sea", "st michael the archangel"})

HOST_GENERIC = frozenset("""
www com org net ie co uk eu info parish parishes church churches catholic diocese dioceseof
mcn live churchtv dioceseofkerry drive google docs facebook wixsite wordpress wix weebly
squarespace sites site godaddysites com wp content uploads bulletin bulletins newsletter
news home index page pages online raw githubusercontent filesafe github io
""".split())

_WORD_RE = re.compile(r"[a-z0-9]+")
SOURCE_CARD = re.compile(r"(?:\A|\n)[^\n]{1,90}?(?:\n|\s)\s*https?://\S+\s*\Z")


def strip_source_card(text: str) -> str:
    """Drop the trailing '<Parish name>\\nhttps://source' card the site adds to published PDFs."""
    return SOURCE_CARD.sub("", text or "") if text else ""


def normalize(text: str) -> str:
    """Lowercase, accent-free, ``&``→and, St/Saint/St. → st, apostrophes dropped,
    Irish variants folded; words separated by single spaces."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = text.replace("&amp;", " and ").replace("&", " and ")
    text = re.sub(r"[‘’'`´]", "", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = f" {text.strip()} "
    for src, dst in _VARIANTS.items():
        if src in text:
            text = text.replace(f" {src} ", f" {dst} ")
    text = re.sub(r" saint ", " st ", text)
    text = re.sub(r" (?:an|na) t(?=[a-z]) ", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_distinctive(term: str) -> bool:
    return any(t not in GENERIC and len(t) >= 4 and not t.isdigit() for t in term.split())


def name_variants(name: str) -> set[str]:
    """Normalised search terms for one display name (whole, parts, without suffix words)."""
    out: set[str] = set()
    raw = name or ""
    pieces = [raw, re.sub(r"\([^)]*\)", " ", raw)]
    pieces += re.findall(r"\(([^)]*)\)", raw)
    for p in list(pieces):
        pieces += re.split(r"[/,]| and | & |-", p)
    for piece in pieces:
        n = normalize(piece)
        for _ in range(2):
            n = re.sub(r"^(?:the )?(?:parish of |parishes of |church of |diocese of )", "", n)
            n = re.sub(r" (?:parish|parishes|church|cathedral|pastoral area|union of parishes)$", "", n)
        n = n.strip()
        if len(n) >= 3 and n not in NOT_A_NAME:
            out.add(n)
    return out


def host_tokens(url: str) -> set[str]:
    host = (urlparse(url or "").hostname or "").lower()
    out = set()
    for label in re.split(r"[.]", host):
        for suffix in ("parishes", "parish", "church", "online"):
            if label.endswith(suffix) and len(label) > len(suffix) + 3:
                label = label[: -len(suffix)]
        label = normalize(label).replace(" ", "")
        if len(label) >= 5 and label not in HOST_GENERIC and not label.startswith("drive"):
            out.add(label)
    return out


def slug_terms(key: str) -> set[str]:
    key = (key or "").lower()
    if key.startswith("drive-") or len(key) < 4:
        return set()
    out = set()
    parts = [p for p in key.split("-") if p and not re.fullmatch(r"[a-z0-9]{3,4}", p) or p in ("st", "ss")]
    n = " ".join(parts)
    if n:
        out |= name_variants(n)
    return out


def _word_hit(haystack: str, term: str) -> bool:
    return f" {term} " in f" {haystack} "


_EMBED_SUFFIX = {"parish", "parishes", "church", "pp", "online", "cathedral", "parishoffice", "newsletter", "pastoralarea",
                 "parishnews", "parishchurch", "parishpriest", "ppc", "gaa", "bulletin"}
_EMBED_PREFIX = {"parishof", "parish", "stjohns", "stmarys", "www", "pp", "parishofst", "stpatricks"}


def find_term(haystack: str, terms, *, fuzzy: bool = True) -> tuple[str, str] | None:
    """(term, how) for the first term found in the normalised haystack, longest first.
    how is 'exact', 'condensed' or 'fuzzy'."""
    terms = sorted(set(terms), key=lambda t: (-len(t), t))
    for t in terms:
        if _word_hit(haystack, t):
            return t, "exact"
    condensed = haystack.replace(" ", "")
    for t in terms:
        c = t.replace(" ", "")
        if len(c) >= 8 and " " in t and c in condensed:
            return t, "condensed"
    words = set(haystack.split())
    for t in terms:  # emails / web addresses: kiltubridparish@gmail.com, www.firhouseparish.ie
        c = t.replace(" ", "")
        if len(c) >= 6 and is_distinctive(t):
            for w in words:
                if w.startswith(c) and w[len(c):] in _EMBED_SUFFIX or w.endswith(c) and w[:-len(c)] in _EMBED_PREFIX:
                    return t, "embedded"
    if fuzzy:
        for t in terms:
            if " " in t or len(t) < 6 or not is_distinctive(t):
                continue
            for w in words:
                if len(w) >= 5 and w[0] == t[0] and abs(len(w) - len(t)) <= 2 \
                        and difflib.SequenceMatcher(None, w, t).ratio() >= 0.86:
                    return t, f"fuzzy:{w}"
    return None


_DIOCESE_PHRASE = re.compile(r"\b(?:arch)?diocese of [a-z]+(?: and [a-z]+)?|\b[a-z]+ (?:arch)?diocese\b")


def masthead(text: str, chars: int = MASTHEAD_CHARS) -> str:
    """First ~chars characters of the raw text, normalised; 'Diocese of X' phrases
    removed (the diocese name is not another parish)."""
    compact = re.sub(r"\s+", " ", text or "").strip()
    out = normalize(compact[:chars])
    return _DIOCESE_PHRASE.sub(" ", out)


# ---------------------------------------------------------------- data loading

@lru_cache(maxsize=1)
def load_status() -> dict:
    return json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def diocese_slugs() -> dict[str, str]:
    d = json.loads((ROOT / "parishes" / "dioceses.json").read_text(encoding="utf-8"))
    return {x["display_name"]: x["key"] for x in d["dioceses"]}


@lru_cache(maxsize=None)
def recipe_for(key: str, diocese_slug: str = "") -> dict:
    base = ROOT / "parishes" / "recipes"
    paths = [base / diocese_slug / f"{key}.json"] if diocese_slug else []
    paths += list(base.glob(f"*/{key}.json"))
    for p in paths:
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return {}
    return {}


@lru_cache(maxsize=None)
def evidence_sections(diocese_slug: str) -> dict[str, set[str]]:
    """{key or normalised section name: names from '# --- Name ---', page URL slugs}."""
    out: dict[str, set[str]] = {}
    for p in (ROOT / "parishes").glob(f"{diocese_slug}_*bulletin_urls.txt"):
        section_name, keys, names = None, set(), set()

        def flush():
            if section_name is None:
                return
            for k in (keys or {"~" + normalize(section_name)}):
                out.setdefault(k, set()).update(names)

        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"#\s*---\s*(.+?)\s*---", line)
            if m:
                flush()
                section_name, keys, names = m[1], set(), set(name_variants(m[1]))
                out.setdefault("~" + normalize(m[1]), set()).update(names)
                continue
            m = re.match(r"#\s*key:\s*(\S+)", line)
            if m and section_name is not None:
                keys.add(m[1])
                names |= slug_terms(m[1])
            m = re.match(r"#\s*(?:page|Source):\s*(\S+)", line)
            if m and section_name is not None:
                u = urlparse(m[1])
                if (u.hostname or "").endswith(("mcn.live", "churchtv.ie", "dioceseofkerry.ie")):
                    slug = u.path.rstrip("/").split("/")[-1]
                    names |= slug_terms(slug.replace(",", ""))
        flush()
    return out


@lru_cache(maxsize=None)
def contacts_for(diocese_slug: str) -> dict:
    out = {}
    for p in (ROOT / "parishes").glob(f"{diocese_slug}_*contacts.json"):
        try:
            out.update(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return out


def _alias_names(key: str) -> set[str]:
    from .parish_aliases import ALIAS_TO_CANONICAL, COMBINED_DISPLAY_NAMES

    out: set[str] = set()
    canon = ALIAS_TO_CANONICAL.get(key, key)
    for k in {key, canon}:
        if k in COMBINED_DISPLAY_NAMES:
            out |= name_variants(COMBINED_DISPLAY_NAMES[k])
    return out


def own_terms(key: str, display_name: str, diocese_slug: str, url: str = "") -> dict[str, set[str]]:
    """Identity terms for a parish, by source. ``partner`` = declared sharers."""
    from .shared_bulletins import load_partners

    status_rows = load_status().get("parishes", {})
    recipe = recipe_for(key, diocese_slug)
    terms: dict[str, set[str]] = {"name": set(), "alias": set(), "recipe": set(),
                                  "evidence": set(), "domain": set(), "partner": set()}
    terms["name"] |= name_variants(display_name)
    terms["name"] |= name_variants(str(status_rows.get(key, {}).get("display_name") or ""))
    terms["name"] |= slug_terms(key)
    terms["alias"] |= _alias_names(key)
    terms["recipe"] |= name_variants(str(recipe.get("display_name") or ""))
    for note in recipe.get("operator_notes") or []:
        # Only names the notes put in quotes or before 'parish'/'church' ("Church of the Holy Family").
        for m in re.finditer(r"([A-Z][A-Za-z'’-]+(?: [A-Z][A-Za-z'’-]+){0,2}) (?:Parish|Church)\b", str(note)):
            terms["recipe"] |= name_variants(m[1])
    ev = evidence_sections(diocese_slug)
    terms["evidence"] |= ev.get(key, set()) | ev.get("~" + normalize(display_name), set())
    c = contacts_for(diocese_slug).get(key, {})
    terms["evidence"] |= name_variants(str(c.get("display_name") or ""))
    for u in (recipe.get("start_url"), c.get("website"), url):
        terms["domain"] |= host_tokens(str(u or ""))
    partners = load_partners().get(key, set())
    for pk in partners:
        row = status_rows.get(pk, {})
        terms["partner"] |= name_variants(str(row.get("display_name") or "")) | slug_terms(pk)
        terms["partner"] |= name_variants(str(recipe_for(pk).get("display_name") or ""))
    for k in terms:
        terms[k] = {t for t in terms[k] if t and t not in NOT_A_NAME}
    return terms


def other_parish_names(key: str, diocese_name: str, own_all: set[str]) -> dict[str, set[str]]:
    """{normalised name: {parish keys}} for OTHER parishes of the same diocese,
    only names distinctive enough to mean one parish."""
    out: dict[str, set[str]] = {}
    own_tokens = {t for term in own_all for t in term.split()}
    for k, row in load_status().get("parishes", {}).items():
        if k == key or row.get("diocese") != diocese_name:
            continue
        names = name_variants(str(row.get("display_name") or "")) | _alias_names(k)
        for n in names:
            if n in own_all or not is_distinctive(n) or len(n) < 5 or n in FEASTS:
                continue
            if all(t in own_tokens for t in n.split()):
                continue
            out.setdefault(n, set()).add(k)
    # A name used by 3+ parishes (St Mary's...) says nothing about which one.
    return {n: ks for n, ks in out.items() if len(ks) <= 2}


# --------------------------------------------------------------- verdict logic

def evidence_snippet(text: str, term: str, width: int = 70) -> str:
    """Raw-text snippet around the first occurrence of a (normalised) term."""
    raw = re.sub(r"\s+", " ", text or "")
    words = term.split()
    pat = r"[^A-Za-z0-9]{1,3}".join(re.escape(w) for w in words)
    m = re.search(pat, unicodedata.normalize("NFKD", raw), re.I)
    if not m:
        return raw[:2 * width]
    s = max(0, m.start() - width)
    return raw[s:m.end() + width]


def judge(first_page: str, full_text: str, terms: dict[str, set[str]],
          others: dict[str, set[str]]) -> dict:
    """Identity evidence for one newsletter. ``first_page`` and ``full_text`` are raw text."""
    head = masthead(first_page)
    page1 = normalize(first_page)
    full = normalize(full_text) if full_text else page1
    own = set().union(*terms.values())
    strong_own = set(terms["name"] | terms["alias"] | terms["recipe"] | terms["evidence"] | terms["partner"])
    res = {"own_in_masthead": None, "own_in_page1": None, "own_anywhere": None,
           "other_in_masthead": None, "weak_only": False}

    def locate(hay, pool):
        hit = find_term(hay, pool)
        if hit:
            return {"term": hit[0], "how": hit[1], "distinctive": is_distinctive(hit[0]),
                    "kind": next((k for k, v in terms.items() if hit[0] in v), "?")}
        return None

    res["own_in_masthead"] = locate(head, strong_own) or locate(head, terms["domain"])
    res["own_in_page1"] = res["own_in_masthead"] or locate(page1, strong_own) or locate(page1, terms["domain"])
    res["own_anywhere"] = res["own_in_page1"] or locate(full, strong_own) or locate(full, terms["domain"])
    best = res["own_in_masthead"] or res["own_in_page1"] or res["own_anywhere"]
    res["weak_only"] = bool(best) and (not best["distinctive"] or best["kind"] == "domain")
    other_hit = None
    for n in sorted(others, key=lambda x: -len(x)):
        if _word_hit(head, n):
            other_hit = {"term": n, "parishes": sorted(others[n])}
            break
    res["other_in_masthead"] = other_hit
    return res


def verdict_for_guard(first_page: str, full_text: str, terms, others) -> tuple[str, dict]:
    """Harvest-time: ('refuse'|'warn'|'ok', evidence). Refuse only when another
    parish of the diocese is in the masthead AND the own name is nowhere in the text."""
    if len((first_page or "").strip()) < 40:
        return "warn", {"why": "no text to judge"}
    ev = judge(first_page, full_text, terms, others)
    if ev["own_anywhere"]:
        return "ok", ev
    if ev["other_in_masthead"]:
        # Church title and town can be separated by the schedule. A
        # neighbour in that schedule is inconclusive, never positive proof.
        heading = normalize(first_page.strip().splitlines()[0])
        page = normalize(first_page)
        for name in terms["name"]:
            parts = name.split()
            if (len(parts) == 3 and parts[0] == "st"
                    and heading == "church of " + " ".join(parts[:2])
                    and is_distinctive(parts[2]) and _word_hit(page, parts[2])
                    and not _word_hit(heading, ev["other_in_masthead"]["term"])):
                return "warn", {**ev, "why": "church title and town printed separately"}
        return "refuse", ev
    return "warn", ev


# ------------------------------------------------------------ harvest-time guard

def guard_results(results, target=None) -> tuple[dict[str, str], dict[str, str]]:
    """Harvest guard over this batch's ok results -> ``(refusals, warnings)``, each
    ``{parish key: reason}``.

    refuse: a different parish of the same diocese is named in the masthead (first
    ~400 characters of the front page) and the own name is nowhere in the text.
    warn:   the own name is nowhere in the text (image-only / unreadable files are
    never judged). Conservative on purpose: an undeclared joint masthead that also
    names the own parish passes; only a clear wrong-parish file is refused.
    Every refusal and warning is logged.
    """
    import logging

    from . import paper_marks
    from .shared_bulletins import is_declared_shared

    log = logging.getLogger(__name__)
    refusals: dict[str, str] = {}
    warnings: dict[str, str] = {}
    names_by_slug = {v: k for k, v in diocese_slugs().items()}
    for r in results:
        path = getattr(r, "file_path", None)
        if getattr(r, "status", "") != "ok" or not path or not Path(path).exists() or str(path).lower().endswith(".html"):
            continue
        try:
            from .bulletin_freshness import read_pdf_page_texts

            pages = [strip_source_card(p) for p in read_pdf_page_texts(Path(path), max_pages=6)]
            first = pages[0] if pages else ""
            if len(first.strip()) < 40:
                warnings[r.key] = "Unreadable heading. Verify parish and edition visually."
                continue
            slug = str(recipe_for(r.key).get("diocese") or "")
            row = load_status().get("parishes", {}).get(r.key, {})
            diocese_name = names_by_slug.get(slug) or row.get("diocese") or ""
            if not diocese_name:
                continue
            slug = slug or diocese_slugs().get(diocese_name, "")
            terms = own_terms(r.key, getattr(r, "display_name", "") or r.key, slug, getattr(r, "url", ""))
            others = other_parish_names(r.key, diocese_name, set().union(*terms.values()))
            verdict, ev = verdict_for_guard(first, " ".join(pages), terms, others)
        except Exception as exc:  # the guard must never stop a harvest
            warnings[r.key] = "Identity check failed. Verify the source manually."
            log.debug("identity guard skipped %s: %s", getattr(r, "key", "?"), exc)
            continue
        other = ev.get("other_in_masthead") or {}
        if verdict == "refuse" and paper_marks.whose(" ".join(pages), r.key) == paper_marks.OURS:
            log.info("%s: another name at its head, but the marks of its own newsletter", r.key)
        elif verdict == "refuse" and not any(is_declared_shared(r.key, k) for k in other.get("parishes", [])):
            refusals[r.key] = (
                f"wrong-parish newsletter refused: masthead names {other.get('term')!r} "
                f"({', '.join(other.get('parishes', []))}) and this parish's own name is not in the text"
            )
            log.warning("IDENTITY REFUSAL %s: %s", r.key, refusals[r.key])
        elif verdict == "warn":
            warnings[r.key] = "own parish name not found in the newsletter text (check it is the right parish's file)"
            log.warning("IDENTITY WARNING %s: %s", r.key, warnings[r.key])
    return refusals, warnings
