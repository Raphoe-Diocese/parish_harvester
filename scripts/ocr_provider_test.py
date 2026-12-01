"""Send one mega-PDF page to each named OCR provider and print what came back.

Usage: python scripts/ocr_provider_test.py <pdf> <page-number> <provider> [...]
Providers: ocrspace gemini groq github-models. Exit 1 if any provider failed.
"""
import sys
import time

from ocr import convert_bulletin as cb

FUNCS = {
    "ocrspace": cb.ocr_images_with_ocrspace,
    "gemini": cb.ocr_images_with_gemini,
    "groq": cb.ocr_images_with_groq,
    "github-models": cb.ocr_images_with_github_models,
}


def main() -> int:
    pdf, page, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    images = cb.pdf_images_for_pages(pdf, [page - 1])
    failed = 0
    for name in names:
        start = time.time()
        try:
            pages, label = FUNCS[name]([images[0]])
            lines = pages[0]
            words = sum(len(line.split()) for line in lines)
            print(f"### {name}: OK ({label}) — {len(lines)} lines, {words} words, {time.time() - start:.0f}s")
            for line in lines[:12]:
                print("    " + line[:120])
            if words < 20:
                failed += 1
                print(f"### {name}: too little text")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"### {name}: FAILED ({type(exc).__name__}: {str(exc)[:300]})")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
