# Midweek pickup check, 15/12/2026 09:36 (commit e240f556)

Question: did the pickup replace correct newsletters with old or wrong files?

Method: raw files fetched from raw.githubusercontent.com at 9db59bb (before) and e240f556 (after). Both mega PDFs compared page by page (PyMuPDF text). Every parish in `docs/mega_pdf/down_and_connor_mega_bulletin.pages.json` (97 pages before, 100 after) and every parish_status row with a content change was checked. Local copies are in `api-data/` (not committed): `9db59bb_mega.pdf`, `e240f556_mega.pdf`, the two pages.json and parish_status files, `carrick_old_parish_file.pdf`, `carrick_new_parish_file.pdf`, `new_p80_stgerards.png`, `new_p34_kilmore.png`. Scripts: `api-data/scripts/`.

Results across the whole mega PDF: no parish removed; one parish added (st-colmcilles, pp.76–79); one parish replaced by a wrong document (carrickparish). 34 other ranges moved by 1–3 pages with identical text, so the content was not replaced.

| Parish | Before (mega pages / parish file) | After | Verdict | Evidence |
|---|---|---|---|---|
| carrickparish (Carrickfergus) | pp.19–20; file 295,101 B, 2 pp, 13/12/2026 | p.19 only; file 48,606 B, 1 p, no date | **WRONG: newsletter replaced by a Mass Times sheet** | Before p.19: "Saint Nicholas' 13th Dec 2026 3rd Sunday of Advent Cycle B Week 3 Parish of Carrickfergus & Whitehead". After p.19: "Mass Times Day Mass Time Location Sunday 9.30am…". The 13/12 cover and the Bambinelli page are not in the new mega PDF. New file `_files/ugd/18d125_bac4c9…pdf` has 1 page, starting "Mass Times". parish_status still says outcome ok with no date. |
| st-colmcilles (St Colmcille's, Ballyhackamore) | not in mega; status "held" (Holy Week sheet) | pp.76–79 | OK (fixed) | p.76: "GAUDETE SUNDAY THIRD Sunday of Advent Time (B) … 12/13 DEC 2026". Parish file Parish-Bulletin-13th-December-2026.pdf, 3,213,246 B. |
| ballymenaparish | pp.10–11; file 439,543 B | pp.10–11; file 259,326 B, same URL | OK | URL `13.12.26-3rd-Sunday-of-Advent-.pdf` (13/12/2026). Text changed only by removing a repeated "Ballymena https://…" link label. |
| culfeightrin | pp.23–24 | pp.22–23 | OK (page moved, text same) | "Sun 13th Dec", "Sunday 13th Dec" in both versions. |
| dunsfordandardglassparish | pp.25–26 | pp.24–25 | OK (moved) | "Sunday 13th December" in both. |
| glenavyandkilleadparish | pp.27–30 | pp.26–29 | OK (moved) | "Third Sunday of Advent \| 13 December 2026" in both. |
| holycrossparishbelfast | pp.31–32 | pp.30–31 | OK (moved) | "13TH December 2026" in both. |
| holyrosaryparishbelfast | p.34 | p.33 | OK (moved) | "Sunday 13th Dec" in both. |
| holy-familyparish | p.33 | p.32 | Unchanged; week not readable | Page is an image with only the URL as text. File is `Third-Sunday-of-Advent.pdf.jpg`. |
| loughshoreparishes | pp.41–44 | pp.40–43 | OK (moved) | "13 December 2026" in both. |
| newtownardsandcomber | pp.47–48 | pp.46–47 | OK (moved) | "13TH DECEMBER 2026" in both. |
| ourladyqueenofpeacekilwee | p.49 | p.48 | Unchanged; week not readable | Page is an image with only the URL as text. |
| parishoflisburn (Blaris) | pp.36–40 | pp.35–39 | OK (moved) | "Sunday 13th December" in both. |
| parishofmaghera | pp.45–46 | pp.44–45 | Unchanged; week not readable | Image page, URL only. |
| portaferryparish | pp.50–53 | pp.49–52 | **Wrong week, not caused by this pickup** | "Sunday 6th December 2026 SECOND SUNDAY OF ADVENT" in both. parish_status bulletin 06/12/2026 before and after. |
| portstewartparish | p.54 | p.53 | OK (moved) | "13th December 2026" in both. |
| saintannesparish | pp.55–56 | pp.54–55 | Unchanged; week unclear | Only "Sunday 11" and "Sunday 12" in text. |
| saintmalachysparish | pp.57–58 | pp.56–57 | OK (moved) | "Sunday 13th December" in both. |
| saintmichaelthearchangel | pp.85–88 | pp.88–91 | OK (moved) | "13th December 2026" in both. |
| saulandballeeparish | pp.59–62 | pp.58–61 | OK (moved) | "Third Sunday of Advent … Sunday 13th December" in both. |
| st-patricks-loughguile | pp.94–95 | pp.97–98 | OK (moved) | "Sunday 13th December" in both. |
| stagnesbelfast | pp.63–68 | pp.62–67 | **Old week (06/12), not caused by this pickup; status "disabled"** | "ST AGNES PARISH BULLETIN 6TH DECEMBER 2026" in both. Its own page is in the mega PDF although the status is disabled. |
| stbernadettesparish | p.69 | p.68 | OK (moved) | Contact page; "Sunday 13 December" in text in both. |
| stbrigidsparishbelfast | pp.70–71 | pp.69–70 | OK (moved) | "13th December 2026" in both. |
| stcolmcillesholywood | pp.72–76 | pp.71–75 | OK (link label removed only) | "3rd Sunday in Advent Sunday 13th December 2026" in both. |
| stgerardsparish | p.77 | p.80 | OK (same 13/12 sheet) | Rendered p.80: "Sunday Message … THIRD SUNDAY OF ADVENT … 13 December 2026" (read from image). Status URL `sunday-message-13th-dec-2026`. Before text layer differs only in repeated header lines. |
| stjohnsfallsroad | p.78 | p.81 | OK (link label removed only) | "THIS WEEK IN ST JOHN'S Saturday 12th December … Sunday 13th December Mass 12 noon". |
| stmacnissirandalstown | pp.79–80 | pp.82–83 | OK (moved) | "12th & 13th DECEMBER 2026 THIRD SUNDAY OF ADVENT" in both. |
| stmarysonthehill | pp.81–84 | pp.84–87 | OK (moved) | "Sun 13th" in both. |
| stoliverplunkettparish | pp.89–92 | pp.92–95 | OK (moved) | "SUNDAY 13TH DECEMBER 2026" in both. |
| stpatricksdownpatrick | p.93 | p.96 | OK (moved) | "13 December 2026 … Sunday 13 December" in both. |
| stteresasparish | pp.96–97 | pp.99–100 | OK (moved); week from URL only | Status URL `…sunday-13th-december-2026…`. Page text has no date. |
| kilmoreandkillyleagh | p.35 | p.34 | **Wrong document, pre-existing** | Page is "Media Permission Form" (Safeguarding) in both versions. Status URL is the form PDF before and after. |
| ballyclareballygowan | pp.8–9 | pp.8–9 | Unchanged | Same text. File re-downloaded (sha changed only). |
| parishofardkeen | p.5 | p.5 | Unchanged | Same text. File re-encoded (`13th-December-Bulletin.jpg`). |
| stpatricksbelfast | not in mega | not in mega | Not in mega (correct) | Status failed → stale 06/12/2026, rejected for mega. |
| saintanthony | not in mega | not in mega | Not in mega (correct) | Status failed → stale 09/08/2026, rejected for mega. |

Totals: mega PDF 97 → 100 pages. Parishes in the mega PDF with a wrong or old file after the pickup: carrickparish (caused by this pickup), stagnesbelfast and portaferryparish (already old before it), kilmoreandkillyleagh (wrong document before it).

**For Frank:** Yes, one parish was broken by this pickup: Carrickfergus (carrickparish). Its 13/12 newsletter was replaced by a 1-page Mass Times sheet, so the mega PDF no longer has it. The St Agnes Belfast (06/12) and Portaferry (06/12) pages and the Kilmore form were already wrong before the pickup and still need fixing.
