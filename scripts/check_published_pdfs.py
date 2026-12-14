"""Read-only check of parish readers. Use --final after Release restoration, before offload."""
import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from html.parser import HTMLParser
from itertools import combinations
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import fitz

from harvester import parish_identity as identity
from harvester.bulletin_freshness import read_pdf_page_texts
from harvester.shared_bulletins import is_declared_shared
from scripts.enrich_site import _status_diocese_folder

CONFIG = Path(__file__).resolve().parents[1] / "parishes"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if (name == "data-pdf-url" and value and value.strip()) or (
                name == "href" and value and value.partition("#")[0].partition("?")[0].lower().endswith(".pdf")
            ):
                self.targets.add((value or "").strip())


@dataclass
class Report:
    readers: int = 0
    linked: int = 0
    checked: int = 0
    external: int = 0
    warnings: int = 0
    missing: list[str] = field(default_factory=list)
    exceptions: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)

    def summary(self):
        lines = [
            f"{self.linked} of {self.readers} readers link to PDFs. "
            f"{self.checked} local PDFs opened, {self.external} external links untested.",
            f"{self.warnings} parish identities need review. "
            f"{len(self.missing)} local files absent. {len(self.failures)} failures.",
        ]
        lines.extend(f"FAIL: {item}" for item in self.failures)
        lines.extend(f"Deployment exception: {item}" for item in self.exceptions)
        lines.extend(f"Check after Release restoration: {item}" for item in self.missing)
        return "\n".join(lines)


def check_identity(path, ref, row, report):
    folder, key = ref.split("/")
    if not row or _status_diocese_folder(row) != folder:
        report.warnings += 1
        return
    pages = [identity.strip_source_card(p) for p in read_pdf_page_texts(path, max_pages=6)]
    terms = identity.own_terms(key, row.get("display_name") or key, folder, row.get("url") or "")
    others = identity.other_parish_names(key, row["diocese"], set().union(*terms.values()))
    verdict, evidence = identity.verdict_for_guard(
        pages[0] if pages else "", " ".join(pages), terms, others
    )
    if verdict == "warn":
        report.warnings += 1
    elif verdict == "refuse":
        other = evidence["other_in_masthead"]
        if not any(is_declared_shared(key, k) for k in other["parishes"]):
            report.failures.append(f"{ref} → {path.name}: check heading match for {other['term']}")


def check_site(site, *, final=False, status=None, exceptions=None):
    site = Path(site).resolve()
    if status is None:
        status = json.loads((CONFIG / "parish_status.json").read_text(encoding="utf-8"))
    if exceptions is None:
        exceptions = json.loads((CONFIG / "publication_exceptions.json").read_text(encoding="utf-8"))
    report = Report()
    owners = defaultdict(set)
    for page in sorted(site.glob("parishes/*/*.html")):
        if page.stem.endswith(("-ocr", "-pdf")):
            continue
        report.readers += 1
        ref = f"{page.parent.name}/{page.stem}"
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        if not parser.targets:
            continue
        report.linked += 1
        rule = exceptions.get(ref, {})
        counted = set()
        for link in sorted(parser.targets):
            try:
                address = urlsplit(urljoin("/" + page.relative_to(site).as_posix(), link))
            except ValueError:
                report.failures.append(f"{ref}: malformed PDF link {link!r}")
                continue
            if address.netloc and address.scheme in ("", "http", "https"):
                report.external += 1
                if rule.get("host") and address.hostname == rule["host"]:
                    report.exceptions.append(f"{ref}: {rule['reason']}")
                continue
            path = (site / unquote(address.path).lstrip("/")).resolve()
            if address.scheme or not link or not path.is_relative_to(site):
                report.failures.append(f"{ref}: invalid PDF link {link!r}")
                continue
            if path in counted:
                continue
            counted.add(path)
            label = f"{ref} → {link}"
            if not path.is_file():
                report.missing.append(label)
                if final:
                    report.failures.append(f"{label}: missing from final site")
                continue
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest == rule.get("sha256") and status["target_date"] < rule.get("release_week", "9999-12-31"):
                report.exceptions.append(f"{label}: {rule['reason']}")
                continue
            owners[digest].add(ref)
            try:
                if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
                    raise ValueError("invalid or incomplete PDF")
                with fitz.open(stream=data, filetype="pdf") as doc:
                    if doc.needs_pass or not len(doc):
                        raise ValueError("locked or empty PDF")
                    doc.load_page(0)
            except (RuntimeError, ValueError, OSError) as exc:
                report.failures.append(f"{label}: {exc}")
                continue
            report.checked += 1
            check_identity(path, ref, status["parishes"].get(page.stem), report)
    if not report.readers or not report.linked:
        report.failures.append("No parish readers with PDF links found. Check the site directory.")
    for digest, refs in owners.items():
        for a, b in combinations(sorted(refs), 2):
            if a.split("/")[0] != b.split("/")[0] or not is_declared_shared(a.split("/")[1], b.split("/")[1]):
                report.failures.append(f"{a} and {b}: identical PDF without declared sharing ({digest[:12]})")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", type=Path)
    cli.add_argument("--final", action="store_true", help="Fail on missing local PDFs")
    args = cli.parse_args()
    result = check_site(args.site, final=args.final)
    print(result.summary())
    raise SystemExit(bool(result.failures))
