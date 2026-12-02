"""OCR must never roll Bulletins/report.json back (Arklow, 01/12/2026).

OCR runs queue for hours. The OCR job copied the harvest artefact's
report.json over main's and committed it; ``rebase -X theirs`` let that older
copy win. Arklow's row vanished and the next status rebuild marked it
``no_evidence``.
"""
from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OCR = (REPO / ".github" / "workflows" / "ocr-bulletin.yml").read_text(encoding="utf-8")


def _step(name: str) -> str:
    start = OCR.index(f"- name: {name}")
    nxt = OCR.find("\n      - name:", start + 1)
    return OCR[start: nxt if nxt != -1 else len(OCR)]


class OcrReportRollbackTests(unittest.TestCase):
    def test_stage_step_does_not_blindly_overwrite_main_report(self):
        stage = _step("Validate and stage the current harvest PDF and page index")
        self.assertNotIn('shutil.copy2(report_path, "Bulletins/report.json")', stage)
        self.assertIn("if main_week != week.isoformat():", stage)

    def test_commit_step_never_stages_report_json(self):
        commit = _step("Commit generated bulletin pages")
        add = commit.index("git add docs Bulletins")
        reset = commit.index("git reset -q HEAD -- Bulletins/report.json")
        checkout = commit.index("git checkout -q HEAD -- Bulletins/report.json")
        diff = commit.index("git diff --cached --quiet")
        self.assertLess(add, reset)
        self.assertLess(reset, diff)
        self.assertLess(checkout, diff)


if __name__ == "__main__":
    unittest.main()
