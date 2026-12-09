"""Recover the specific 6 December Kilmore publication pair, fail closed.

Run after selecting the staged mega PDF/map but before verifying OCR. The
output is a separate directory; only copy its two files into deployment
staging when this command exits successfully. Never rewrites the input pair.
"""
from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

from scripts.verify_ocr_sources import candidate_is_bound, sha
from scripts.withhold_misfiled_kerry import INCIDENTS, clean_pdf

PDF_NAME = "kilmore_mega_bulletin.pdf"
DIRTY_PAIR = (
    "aa98edc8951b5b3319e8d86c11748fdffc25e37218293d876d2e9c2149b2790f",
    "7d35414ac50ac11f03d99cce39f4ce41819fc6279a257f2887ea5244092e351e",
)
CLEAN_PAIR = (
    "59b98b66dc1da18e25803939954b3446933ccf53ba72234840728c2dda911a47",
    "67af121fe0f4095427be645ec3c759cfe7a152672bc12c000ed0ca5feff2a52c",
)
# The next 6 December snapshot contains the genuine uploaded Dromahair
# issue; only Laragh's unrelated Lenten document needs to be withheld.
DROMAHAIR_RESTORED_INPUT = (
    "c970e33a1f96f2d3553bac0366681a95bb5e21135f3c765543a01e5bf31585dc",
    "7d35414ac50ac11f03d99cce39f4ce41819fc6279a257f2887ea5244092e351e",
)
DROMAHAIR_RESTORED_OUTPUT = (
    "c9307d58fef13a11def46195b95345473e43d636ce322589c5041b4301404446",
    "3dff6e483483e992ed351aaae3b081e86e644dc78499dd96e9f6a7edc83b7bec",
)
CALTRA_DIGEST = "307c08d6283081b6e278e0fe4c7d7a4116a0efc30ba4a196c54ed8f3346212af"


def _pair_hashes(pdf: Path) -> tuple[str, str]:
    return sha(pdf), sha(pdf.with_suffix(".pages.json"))


def _kilmore_incidents():
    """Use existing source signatures, not a parish-name-only exclusion."""
    caltra = [
        inc for inc in INCIDENTS
        if inc.diocese == "kilmore" and set(inc.names) == {"dromahair"}
        and inc.digest == CALTRA_DIGEST
    ]
    laragh = [inc for inc in INCIDENTS if inc.diocese == "kilmore" and set(inc.names) == {"laraghkilmore"}]
    if len(caltra) != 1 or len(laragh) != 1:
        raise ValueError("expected one Caltra and one Laragh quarantine rule")
    return caltra[0], laragh[0]


def stage_kilmore_pair(source_pdf: Path, bulletins: Path, output: Path) -> bool:
    """Stage only an exact known input, with a receipt for the exact output."""
    if source_pdf.name != PDF_NAME or output.exists() or not output.parent.is_dir():
        return False
    original = _pair_hashes(source_pdf)
    if original in (DROMAHAIR_RESTORED_INPUT, DROMAHAIR_RESTORED_OUTPUT):
        expected = DROMAHAIR_RESTORED_OUTPUT
    elif original in (DIRTY_PAIR, CLEAN_PAIR):
        expected = CLEAN_PAIR
    else:
        return False
    try:
        with tempfile.TemporaryDirectory(dir=output.parent) as work:
            ready = Path(work) / "verified"
            ready.mkdir()
            pdf = ready / PDF_NAME
            shutil.copyfile(source_pdf, pdf)
            shutil.copyfile(source_pdf.with_suffix(".pages.json"), pdf.with_suffix(".pages.json"))
            if _pair_hashes(pdf) != original:
                return False
            if original == DIRTY_PAIR:
                for incident in _kilmore_incidents():
                    clean_pdf(ready, incident)
            elif original == DROMAHAIR_RESTORED_INPUT:
                clean_pdf(ready, _kilmore_incidents()[1])
            if _pair_hashes(pdf) != expected or not candidate_is_bound(pdf, bulletins):
                return False
            ready.rename(output)
            return True
    except (OSError, ValueError):
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_pdf", type=Path)
    parser.add_argument("bulletins", type=Path)
    parser.add_argument("output", type=Path, help="A new directory for the verified PDF and map")
    args = parser.parse_args()
    if not stage_kilmore_pair(args.source_pdf, args.bulletins, args.output):
        print("No exact receipt-matching Kilmore repair; keep the existing staged pair and text hold.")
        return 1
    print("Staged the verified 6 December Kilmore PDF/map pair for its exact OCR receipt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
