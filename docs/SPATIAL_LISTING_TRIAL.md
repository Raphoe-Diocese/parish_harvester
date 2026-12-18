# Independent PDF evidence trial (18/12/2026)

This is report-only. It does not declare any bulletin genuine, fill missing values, alter listings or certify completeness. The main release checks still need the exact parish and edition, both directions of comparison, and all unresolved material held.

Run: `python -m scripts.spatial_listing_candidates bulletin.pdf`

The tool records the PDF SHA-256, page and per-line coordinates. It uses [native PDF line boxes](https://pymupdf.readthedocs.io/en/latest/app1.html) or optional local [Tesseract TSV](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html) for image-only pages. It never uses an external OCR API and does not replace the searchable-text viewer. Coverage is currently selected English Christmas wording only.

- [Roscommon, p.1](https://roscommonkilteevanparish.ie/wp-content/uploads/2026/12/13th-Dec-2026.pdf#page=1): recovered all three Christmas Day times in one printed line, without borrowing a church name.
- [Killimer, p.2](https://www.parishpress.ie/parishes/killaloe/killimer.pdf#page=2): recovered the wrapped concert date, 8pm and Ennis Cathedral.
- [Moyraverty, p.1](https://www.parishpress.ie/parishes/dromore/moyraverty.pdf#page=1): identified the explicit 11pm for Lylo rather than inferring midnight from the label.
- [Drumgath, p.1](https://www.parishpress.ie/parishes/dromore/drumgath.pdf#page=1): OCR only recovered two of four reviewed services cleanly. Do not silently fill the remaining clocks or mark the source complete.

Before adding to routine checking, benchmark held-out originals across different layouts, scans and Irish, including same-clock events and joint bulletins. Measure misses separately from wrong or duplicate rows. Run on exact publisher bytes, retain evidence, and keep every unproven candidate open.
