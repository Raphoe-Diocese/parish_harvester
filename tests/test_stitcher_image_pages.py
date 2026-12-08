"""A multi-page scan/photo bulletin keeps every page in the mega PDF (Mooncoin, Wexford 08/12/2026)."""
from __future__ import annotations

import json
import random
import tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pypdf
from PIL import Image

from harvester.stitcher import stitch_mega_pdf


def _scan_pdf(path: Path, pages: int) -> None:
    rnd = random.Random(1)
    imgs = []
    for _ in range(pages):
        im = Image.new("RGB", (300, 400), "white")
        im.putdata([(rnd.randrange(256),) * 3 for _ in range(300 * 400)])
        imgs.append(im)
    imgs[0].save(path, "PDF", save_all=True, append_images=imgs[1:])


def test_image_only_pages_are_not_dropped_as_blank():
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        cur = t / "current"
        cur.mkdir()
        pdf = cur / "scanparish.pdf"
        _scan_pdf(pdf, 4)
        res = SimpleNamespace(key="scanparish", display_name="Scanparish", url="https://example.com/x",
                              status="ok", file_path=pdf, is_stale=False, is_fallback=False)
        out = t / "mega.pdf"
        stitch_mega_pdf([res], cur, t / "b", date(2026, 12, 6), output_path=out)
        ranges = json.loads(out.with_name("mega.pages.json").read_text())["parishes"]["scanparish"]
        assert ranges["end_page"] - ranges["start_page"] + 1 == 4
        assert len(pypdf.PdfReader(str(out)).pages) == 4
