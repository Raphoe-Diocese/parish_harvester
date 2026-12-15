"""The one gate: three proofs before a harvested file is published (Frank, 14/12/2026).

Every file must prove (1) its printed date is in the target week, (2) it belongs to
this parish, (3) it is a parish newsletter (not a poster, accounts page, diocesan
safeguarding newsletter, website error page or archive listing). ``judge`` is the one
function; harvest time (main.py, via ``guard_current_newsletters``) and deploy time
(scripts/withhold_misfiled_kerry.py) both call it. A file that fails is held, never
published and never put over a newer file.

Harvest time holds only on POSITIVE evidence (printed date outside the week, another
parish's name, non-newsletter phrases): OCR has not run yet. Deploy time also treats a
file with no readable date or text as failing, under ``UNDATED_POLICY``.

Original module note (was harvester/current_guard.py):

Never replace a parish's current-week newsletter with an older or undated file.

14/12/2026 (Frank): a late pickup replaced correct 13/12/2026 Ossory
newsletters with a January 2025 issue (Ballyhale), the 17/03/2026 St Patrick's
Day issue (Thomastown) and a parish accounts page (Mooncoin). parish_status
said "ok" with no bulletin_date, so no date guard fired.

Rule. When parish_status already shows an accepted file for *this* harvest
week (``last_pdf_week``) and that file is still on disk, a newly fetched file
replaces it only when it is

  * the same issue (same file or same text), or
  * a newsletter whose printed issue date the harvester can read, inside this
    harvest week, and not older than the current file's own printed date.

Anything else (older issue, no readable issue date, a website error page, an
archive landing page) is rejected: the current file is kept and the reason is
written to the report row (``kept_current``) and parish_status. With no
current-week file yet, nothing changes: the new file is judged by the usual
freshness gates only.

The issue date is read by ``bulletin_freshness.saved_bulletin_issue_date``,
the same reader every other freshness check uses.
"""
from __future__ import annotations

import ast
import shutil
import sys
import html as _html
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from harvester.config import BASE_DIR, CURRENT_DIR, PARISH_STATUS_JSON
from harvester.keep_this_week import (
    PUBLISHED_PARISH_PDFS,
    _published_pdf,
    _status_rows,
    is_archive_landing_page,
)

REJECT_DIRNAME = "_rejected_by_guard"

# DEPLOY-TIME POLICY. A parish PDF with no readable printed date, or no readable text at all,
# has not proved its week. "hold": it gets the holding page. "publish": it is published as
# before. Harvest time ignores this (OCR not run yet).
# Default "publish" (15/12/2026, Frank's brief). Numbers from the 15/12/2026 dry run on the
# live docs/: "hold" hid 44 current-week files that only failed to PROVE a date or text, and
# 32 of those look like correct newsletters, because the date reader does not understand
# "12th/13th December" or "13 - 19 December". "publish" holds 5 more files than the named
# incidents: four are wrong files (thomastown, mooncoin, killeeshil, newtownforbes) and one
# was a FALSE hold (donoreavenue, whose "Collections for Sunday 6 December" line was read as
# the issue date; fixed 15/12/2026, see tests/fixtures/gate_texts.json). Flip this to "hold"
# once the date reader is fixed; both settings are tested (tests/test_gate.py,
# tests/test_gate_deploy.py).
UNDATED_POLICY = "publish"

# HARVEST-TIME "held, no incumbent" rule (a bad new file and no current-week file to fall
# back on). False (default, Sunday 20/12/2026 trial): LOG ONLY. The reason is written to the
# report row and parish_status ("gate_would_hold") and the file is accepted as before. True:
# the parish is held (status error, holding page). The never-replace-current rule is
# always enforced. Deploy-time holds are always enforced: re-running the deploy undoes them.
HARVEST_HOLD_NO_INCUMBENT = False

# Deploy-time circuit breaker: more holds than this in one run means the gate itself is
# probably wrong (a week mismatch, a reader bug). Only positive NON-date reasons then hold.
MAX_DEPLOY_HOLDS = 15

# S2: a file whose source URL sits in an upload folder dated this many days before the
# target Sunday is positive evidence of an old issue.
UPLOAD_PATH_MAX_AGE_DAYS = 60
_UPLOAD_PATH_RE = re.compile(r"/uploads/(20\d\d)/(0[1-9]|1[0-2])(?=/)", re.I)
HOLD_RULES = BASE_DIR / "scripts" / "withhold_misfiled_kerry.py"


# ------------------------------------------------------------------ the verdict

# Non-newsletter phrases, read on the first ~350 characters of the front page only: a real
# bulletin may mention accounts or safeguarding further down. (proof 3)
_HEAD_CHARS = 350
NOT_A_NEWSLETTER = (
    ("diocesan_safeguarding_newsletter", re.compile(r"child safeguarding (?:&|and) protection service")),
    ("accounts_page", re.compile(r"\b(?:notes re accounts|parish accounts|annual accounts|financial statements?|"
                                 r"income (?:and|&) expenditure|statement of (?:income|receipts))\b"
                                 r"|\byear (?:ended|ending) \d{1,2}(?:st|nd|rd|th)? (?:of )?\w+ \d{4}")),
    ("website_error_page", re.compile(r"\b(?:404 that s an error|requested url was not found|sorry no posts found)\b")),
    ("policy_or_form", re.compile(r"\b(?:social media policy|media permission form)\b")),
    ("christmas_timetable_only", re.compile(r"^(?:advent (?:and|&) )?christmas (?:mass(?:es)? )?(?:times|timetable|schedule|ceremonies)\b")),
)


@dataclass
class Verdict:
    """What the gate found. ``positive`` reasons are proof of a wrong file; ``unproven``
    reasons mean the file could not prove its date or text (held only by policy)."""
    positive: list[dict] = field(default_factory=list)
    unproven: list[dict] = field(default_factory=list)
    printed_date: str | None = None
    date_way: str = ""

    def held_under(self, policy: str) -> bool:
        return bool(self.positive) or (policy == "hold" and bool(self.unproven))

    @property
    def held(self) -> bool:
        return self.held_under(UNDATED_POLICY)

    @property
    def reasons(self) -> list[dict]:
        return self.positive + self.unproven

    def as_record(self) -> dict:
        return {"held": self.held, "printed_issue_date": self.printed_date, "reasons": self.reasons}


def _reason(proof: str, code: str, detail: str, evidence: str = "") -> dict:
    return {"proof": proof, "code": code, "detail": detail, "evidence": " ".join(evidence.split())[:200]}


def upload_path_date(url: str, target: date) -> date | None:
    """Last day of the month named by a ``/uploads/YYYY/MM/`` folder in *url* when that is
    more than ``UPLOAD_PATH_MAX_AGE_DAYS`` before *target*; else None."""
    m = _UPLOAD_PATH_RE.search(url or "")
    if not m:
        return None
    year, month = int(m.group(1)), int(m.group(2))
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    end = date.fromordinal(nxt.toordinal() - 1)
    return end if (target - end).days > UPLOAD_PATH_MAX_AGE_DAYS else None


def judge(
    *,
    key: str,
    target: date,
    pdf: Path | None = None,
    text: str | None = None,
    name: str = "",
    diocese_name: str = "",
    diocese_slug: str = "",
    url: str = "",
    deploy: bool = False,
) -> Verdict:
    """Run the three proofs on a PDF (``pdf``) or on its OCR text (``text``).

    ``text`` is used when the PDF has no text layer (deploy time: the parish -ocr.html).
    ``deploy=True`` also records unproven reasons (no readable text, no readable date).
    Never raises: an unreadable file is "unproven", never a guess.
    """
    from harvester import bulletin_freshness as bf
    from harvester import parish_identity as pid

    v = Verdict()
    pdf = Path(pdf) if pdf else None
    try:
        pages = [pid.strip_source_card(p) for p in bf.read_pdf_page_texts(pdf)] if pdf else []
    except Exception:  # noqa: BLE001 - unreadable PDF: judged on text, or unproven
        pages = []
    layer = sum(len(p.strip()) for p in pages) >= 60
    if not layer and text and len(text.strip()) >= 60:
        pages = [text]
    elif not layer and not pages and text is not None:
        pages = [text]
    has_text = sum(len(p.strip()) for p in pages) >= 60
    front = pages[0] if pages else ""
    head = " ".join(re.sub(r"[^\w&' ]+", " ", _html.unescape(front)).lower().split())

    # 3. is it a newsletter?
    if pdf is not None:
        from harvester.report import _pdf_error_page_reason

        error = _pdf_error_page_reason(pdf, pages if layer else None)
        if error:
            v.positive.append(_reason("newsletter", "website_error_page", error, front))
        elif is_archive_landing_page(pdf, pages if layer else None):
            v.positive.append(_reason("newsletter", "archive_listing_page", "a website page listing many dated issues, not one newsletter", front))
    for code, pattern in NOT_A_NEWSLETTER:
        hit = pattern.search(head[:_HEAD_CHARS])
        if hit and not (code == "christmas_timetable_only" and re.search(r"anniversar|intention|newsletter|bulletin", " ".join(pages).lower())):
            v.positive.append(_reason("newsletter", code, f"front page opens with {hit.group(0)!r}", front))
            break

    if not has_text:
        old_month = upload_path_date(url, target)
        if old_month is not None:
            v.positive.append(_reason("date", "date_outside_week", f"the file's web address is in the {old_month:%m/%Y} uploads folder, "
                                      f"more than {UPLOAD_PATH_MAX_AGE_DAYS} days before the week of {target.isoformat()}", url))
        elif deploy:
            v.unproven.append(_reason("text", "no_readable_text", "no text layer and no OCR text to read"))
        return v

    # 2. is it this parish's?
    try:
        slug = diocese_slug or pid.diocese_slugs().get(diocese_name, "")
        terms = pid.own_terms(key, name or key, slug, url)
        others = pid.other_parish_names(key, diocese_name, set().union(*terms.values()))
        verdict, ev = pid.verdict_for_guard(front, " ".join(pages), terms, others)
        other = ev.get("other_in_masthead") or {}
        if verdict == "refuse":
            from harvester.shared_bulletins import is_declared_shared

            if not any(is_declared_shared(key, k) for k in other.get("parishes", [])):
                v.positive.append(_reason("parish", "other_parish", f"masthead names {other.get('term')!r} "
                                          f"({', '.join(other.get('parishes', []))}); own name is nowhere in the text", front))
    except Exception:  # noqa: BLE001 - no identity evidence: no identity verdict
        pass

    # 1. is the printed date in the target week? (the ONE date reader: bulletin_freshness)
    # A collection report ("Collections for Sunday 6 December 2026") is not an issue date.
    if pages:
        pages = [bf.strip_collection_phrases(pages[0])] + list(pages[1:])
    if pdf is not None and not pages:
        found, way = bf.saved_bulletin_issue_date(pdf, target=target, url=url or None)  # image-only: may OCR page 1
    else:
        found, way = bf.issue_date_from_pages(pages, target, url=url or None)
    if found is not None:
        v.printed_date, v.date_way = found.isoformat(), way
        return v
    old = bf.old_issue_from_pages(pages, target, None)
    if old is not None:
        v.printed_date = old.isoformat()
        v.positive.append(_reason("date", "date_outside_week", f"printed issue date {old.isoformat()} is before the week of {target.isoformat()}", front))
    elif bf.future_sunday_heading(front, target):
        v.positive.append(_reason("date", "date_outside_week", f"front page names a Sunday after {target.isoformat()}", front))
    elif upload_path_date(url, target) is not None:
        old_month = upload_path_date(url, target)
        v.positive.append(_reason("date", "date_outside_week", f"the file's web address is in the {old_month:%m/%Y} uploads folder, "
                                  f"more than {UPLOAD_PATH_MAX_AGE_DAYS} days before the week of {target.isoformat()}", url))
    elif deploy and way == "front_outside":
        # Some date on the front page is outside the week (a collection, an event, a
        # "published" stamp) but no issue date is printed: not proof of a wrong week.
        v.unproven.append(_reason("date", "front_page_date_unclear", "front page shows dates outside this week and no issue date inside it", front))
    elif deploy:
        v.unproven.append(_reason("date", "no_readable_date", "no printed issue date could be read", front))
    return v


def held_digests(week: str, rules: Path = HOLD_RULES) -> frozenset[str]:
    """sha256 of files the reviewed withhold rules hold for harvest week *week*.

    A held file is a wrong file that was accepted earlier (14/12/2026
    Ballyhale, Thomastown, Mooncoin). It is not a protected current newsletter,
    so any ok candidate may replace it. The rules are read from the source of
    scripts/withhold_misfiled_kerry.py without importing it (it pulls in
    deploy code): every ``Incident(...)`` with a digest and ``issue`` equal to
    *week*. A missing or unreadable file means no held digests.
    """
    try:
        tree = ast.parse(Path(rules).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return frozenset()
    default_issue = ""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ISSUE" for t in node.targets):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                default_issue = node.value.value
    held: set[str] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Incident"):
            continue
        digest = ""
        if len(node.args) > 2 and isinstance(node.args[2], ast.Constant) and isinstance(node.args[2].value, str):
            digest = node.args[2].value
        issue = default_issue
        for kw in node.keywords:
            if kw.arg == "digest" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                digest = kw.value.value
            if kw.arg == "issue" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                issue = kw.value.value
        if len(digest) == 64 and issue == week:
            held.add(digest.lower())
    return frozenset(held)


def _existing_current_file(row: dict, key: str, target: date, current_dir: Path, published_root: Path) -> Path | None:
    """The file already accepted for *target*'s week, or None."""
    from harvester.report import _copy_dated_this_week, _same_file_as, _saved_copies

    copies = _saved_copies(Path(current_dir), key)
    proof = _same_file_as(row, copies) or _copy_dated_this_week(row, copies, target)
    if proof is not None:
        return proof
    # Same trust as keep_this_week: last_pdf_week only moves when a harvest
    # accepts a file, and the published slice is removed when a parish stops
    # being ok, so a published copy is the accepted file.
    published = _published_pdf(key, published_root)
    if published is not None and not is_archive_landing_page(published):
        return published
    return None


def _same_issue(candidate: Path, row: dict, existing: Path) -> bool:
    from harvester.bulletin_freshness import pdf_sha256, pdf_text_sha256

    digest = pdf_sha256(candidate)
    text_digest = pdf_text_sha256(candidate)
    for sha, text_sha in (
        (row.get("last_pdf_sha256"), row.get("last_pdf_text_sha256")),
        (pdf_sha256(existing), pdf_text_sha256(existing)),
    ):
        if digest and sha and digest == sha:
            return True
        if text_digest and text_sha and text_digest == text_sha:
            return True
    return False


def _verdict_date(verdict: Verdict) -> tuple[date | None, date | None]:
    """(in-week printed date, out-of-week printed date) from a verdict: the one date decision."""
    if not verdict.printed_date:
        return None, None
    printed = date.fromisoformat(verdict.printed_date)
    if any(r.get("code") == "date_outside_week" for r in verdict.positive):
        return None, printed
    return printed, None


def refusal_for_candidate(
    candidate: Path, existing: Path, row: dict, target: date, url: str | None,
    verdict: Verdict | None = None,
) -> tuple[str, str, date | None] | None:
    """(reason_code, human detail, printed issue date) when *candidate* must not
    replace *existing*; None when it may. The candidate's date comes from *verdict*
    (``judge``, run once by the caller; run here when not given), never read a second time."""
    from harvester.bulletin_freshness import saved_bulletin_issue_date
    from harvester.report import _pdf_error_page_reason

    if _same_issue(candidate, row, existing):
        return None
    error = _pdf_error_page_reason(candidate)
    if error:
        return "not_a_newsletter", error, None
    if is_archive_landing_page(candidate):
        return "not_a_newsletter", "a website page listing many dated issues, not one newsletter", None
    if verdict is None:
        verdict = judge(key=str(row.get("key") or ""), target=target, pdf=candidate, url=url or "")
    found, old = _verdict_date(verdict)
    if found is None:
        if old is not None:
            return "older_issue", f"printed issue date {old.isoformat()} is before this week", old
        return "no_issue_date", "no readable printed issue date", None
    current, _ = saved_bulletin_issue_date(existing, target=target)
    if current is not None and found < current:
        return "older_issue", f"printed issue date {found.isoformat()} is older than the current file's {current.isoformat()}", found
    return None


def _kept_record(result, existing: Path, week: str, reason: str, detail: str, printed: date | None, verdict: Verdict | None = None) -> dict:
    try:
        kept_from = str(existing.relative_to(BASE_DIR)) if existing.is_relative_to(BASE_DIR) else str(existing)
    except (OSError, ValueError):
        kept_from = str(existing)
    record = {
        "reason": reason,
        "detail": detail,
        "rejected_url": str(getattr(result, "url", "") or ""),
        "rejected_issue_date": printed.isoformat() if printed else None,
        "kept_from": kept_from,
        "week": week,
    }
    if verdict is not None and verdict.positive:
        record["reasons"] = verdict.positive  # the gate's evidence (extends kept_current)
    return record


def _copy_rejected(path: Path, raw_dir: Path, key: str) -> None:
    """Proof copy of a refused file under raw/_rejected_by_guard/ (never published)."""
    try:
        reject_dir = Path(raw_dir) / REJECT_DIRNAME
        reject_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, reject_dir / f"{key}.pdf")
    except OSError:
        pass  # proof copy only


def _held_result(result, week: str, verdict: Verdict):
    """A new file that failed a proof and has no current-week file to fall back on:
    the parish is a failure this week (holding page), never an ok publication."""
    from harvester.fetcher import FetchResult

    first = verdict.positive[0]
    return FetchResult(
        key=result.key,
        display_name=result.display_name,
        status="error",
        url=str(getattr(result, "url", "") or ""),
        error=f"Held by the gate ({first['code']}): {first['detail']}"[:300],
        diagnosis={"source": "gate_held", "gate_held": {**verdict.as_record(), "week": week,
                                                         "rejected_url": str(getattr(result, "url", "") or "")}},
    )


def _harvest_verdict(result, path: Path, row: dict | None, target: date) -> Verdict | None:
    """The gate on a newly fetched file: positive evidence only (OCR has not run)."""
    try:
        return judge(
            key=result.key, target=target, pdf=path, name=getattr(result, "display_name", "") or result.key,
            diocese_name=str((row or {}).get("diocese") or ""), url=str(getattr(result, "url", "") or ""),
        )
    except Exception as exc:  # noqa: BLE001 - fail open at harvest: a guard error never drops a parish
        print(f"  WARNING gate could not judge {getattr(result, 'key', '?')}: {exc}", file=sys.stderr)
        return None


def guard_current_newsletters(
    results: list,
    target: date,
    raw_dir: Path,
    status_path: Path = PARISH_STATUS_JSON,
    current_dir: Path = CURRENT_DIR,
    published_root: Path = PUBLISHED_PARISH_PDFS,
    hold_rules: Path = HOLD_RULES,
) -> list[dict]:
    """Harvest-time gate hook (main.py, straight after fetch).

    Every new ok file goes through ``judge`` on positive evidence. A file that fails
    is never accepted: it swaps for the current-week file already accepted (kept
    current), or, with none, the parish is held (status error, holding page).
    Independently, a new file never replaces the current-week file unless it proves a
    readable in-week issue date (the original current_guard rule).

    Never raises and never drops a parish. If the current file cannot be found
    or read, the parish is treated as having none. If the new file cannot be assessed
    against the current one, the current file is kept (reason ``guard_error``). A
    current file held by the reviewed withhold rules for this week is not protected.

    Returns one record per parish kept or held (also stored in the replacement
    result's ``diagnosis`` so the report row shows it).
    """
    from harvester.fetcher import FetchResult

    try:
        rows = _status_rows(status_path)
        held = held_digests(target.isoformat(), hold_rules)
    except Exception:  # noqa: BLE001 - the guard must never stop a harvest
        return []
    week = target.isoformat()
    kept: list[dict] = []
    for i, result in enumerate(results):
        try:
            path = getattr(result, "file_path", None)
            if getattr(result, "status", "") != "ok" or getattr(result, "is_stale", False) or not path:
                continue
            diag = getattr(result, "diagnosis", None)
            if isinstance(diag, dict) and diag.get("source") == "kept_this_week":
                continue
            path = Path(path)
            row = rows.get(result.key)
            if not path.is_file() or (isinstance(row, dict) and row.get("outcome") == "disabled"):
                continue
            row = row if isinstance(row, dict) else {}
            existing = None
            if row and str(row.get("last_pdf_week") or "") == week and str(row.get("last_pdf_sha256") or "").lower() not in held:
                try:
                    existing = _existing_current_file(row, result.key, target, current_dir, published_root)
                    if existing is not None:
                        from harvester.bulletin_freshness import pdf_sha256

                        if existing.resolve() == path.resolve() or (pdf_sha256(existing) or "").lower() in held:
                            existing = None
                except Exception:  # noqa: BLE001 - current file unreadable: behave as before
                    existing = None
            if existing is not None and _same_issue(path, row, existing):
                continue  # the same issue again: nothing to judge
            verdict = _harvest_verdict(result, path, row, target)
            if existing is not None and verdict is not None and not verdict.positive:
                # An incumbent is protected only if it has itself proved an in-week date: an
                # undated one does not block a candidate that proves one.
                cand_found, _old = _verdict_date(verdict)
                if cand_found is not None:
                    try:
                        from harvester.bulletin_freshness import saved_bulletin_issue_date

                        if saved_bulletin_issue_date(existing, target=target)[0] is None:
                            existing = None
                    except Exception:  # noqa: BLE001 - cannot read the incumbent: it stays protected
                        pass
            if existing is None:
                if verdict is not None and verdict.positive:
                    first = verdict.positive[0]
                    entry = {"key": result.key, "reason": first["code"], "detail": first["detail"]}
                    if HARVEST_HOLD_NO_INCUMBENT:
                        _copy_rejected(path, raw_dir, result.key)
                        results[i] = _held_result(result, week, verdict)
                        kept.append({**entry, "action": "held"})
                    else:  # log only: the report row and parish_status say what the gate would have done
                        record = {**entry, "week": week, "reasons": verdict.positive, "log_only": True}
                        result.diagnosis = {**(result.diagnosis if isinstance(result.diagnosis, dict) else {}), "gate_would_hold": record}
                        kept.append({**entry, "action": "would_hold_log_only"})
                continue
            try:
                refusal = refusal_for_candidate(path, existing, row, target, getattr(result, "url", "") or "", verdict) if verdict is not None \
                    else refusal_for_candidate(path, existing, row, target, getattr(result, "url", "") or "")
                if refusal is None and verdict is not None and verdict.positive:
                    first = verdict.positive[0]
                    refusal = (first["code"], first["detail"], None)
            except Exception as exc:  # noqa: BLE001 - fail closed: keep the current file
                refusal = ("guard_error", f"{type(exc).__name__}: {exc}"[:300], None)
            if refusal is None:
                continue
            code, detail, printed = refusal
            raw_dir = Path(raw_dir)
            _copy_rejected(path, raw_dir, result.key)
            try:
                dest = raw_dir / f"{result.key}.pdf"
                shutil.copyfile(existing, dest)
            except OSError:
                dest = existing  # use the current file in place
            record = _kept_record(result, existing, week, code, detail, printed, verdict)
            results[i] = FetchResult(
                key=result.key,
                display_name=result.display_name,
                status="ok",
                url=str(row.get("url") or result.url or ""),
                file_path=dest,
                file_type="pdf",
                diagnosis={"source": "kept_current_guard", "kept_current_guard": record},
            )
            kept.append({"key": result.key, "action": "kept_current", **record})
        except Exception as exc:  # noqa: BLE001 - never crash a harvest or drop a parish
            print(f"  WARNING current-newsletter guard skipped {getattr(result, 'key', '?')}: {exc}", file=sys.stderr)
    return kept
