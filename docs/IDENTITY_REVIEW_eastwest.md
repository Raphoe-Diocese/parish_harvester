# Identity review: Dublin, Ferns, Kildare & Leighlin, Ossory, Elphin, Tuam, Achonry, Clonfert, Galway, Killala (08/12/2026)

Format: diocese · parish · verdict · action · proof run. Run A = fetch-check 48045830577 (pdftext replay of 100 recipes, target 2026-12-06), B = 48049595728 (wp-media), C = 48050113743 (links), D = 48051319458 (proof of fixes). "page" = page-1 render read by eye.

## Fixed and proved
- dublin · Ballyfermot · WRONG (Redemptorist LOOK children's sheet, not a newsletter; recipe fell back to 8 Nov) · recipe now scrapes homepage, picks Sunday-Message-6-Dec-2026 · D
- dublin · Monkstown · right parish, recipe picked 25 Oct file · recipe scrapes /newsletter/, picks 2026-12-06 issue · D
- dublin · Ashford · published Wicklow's issue; wrongly marked shared · shared_bulletin_with removed, own af-news-06.12.26.pdf · D
- dublin · Kilbride & Barndarrig · same · own kbb-news-06.12.26.pdf · D
- dublin · Wicklow · pattern ww-news missed ww-06.12.26.pdf · patterns widened, now 6 Dec · D
- achonry · Curry · LINK_ONLY (church photo published as newsletter) · link_only/skip recipe, no current newsletter online · C (diocese card holds only cloonacool.jpg)
- tuam · Cong-Cross-The Neale · was a Christmas 2025 file · recipe already picks 6th-December-2026.pdf · A
- dublin · Ballybrack · stale copy · source now posts newsletter-5th-6th-december-2026 (but its page 1 prints "5th & 6th November": parish error, held as OLD by deploy rule) · A, C
- dublin · Bonnybrook · OLD 29/11 · now picks 6th December 2026 Newsletter · A
- dublin · Sutton · Christmas notice page · now picks Newsletter-47-5th-December-2026 · A
- kildare_and_leighlin · Kildare · Mountrath · OLD · now pick 6 Dec files · A
- ossory · Mooncoin · slice showed an accounts insert · source is Grapevine December 6th 2026.pdf (4 pages) · A (published slice is 1 page of 4: engine page-split issue)

## Not fixed: source names carry wrong dates (engine picks by file-name date)
- dublin · Donnycarney · media has Newsletter-1-online-6.9.2026pub.pdf (typo for 6.12); recipe unpinned to newest media but replay still picks 29.11 · D
- dublin · Palmerstown · bulletin is 01-Dec-No.-1-05-06-Nov-2026.pdf (typo Nov for Dec); replay still picks 28-29 Nov · D

## No current newsletter online (08/12), left under the "not this week" banner
- dublin · Blessington, Glasnevin, Maynooth, Mount Argus, Rush, Cherry Orchard (Advent-2 file exists, but its front page prints a 29/11 collection date so the date gate calls it old: gate false positive), Churchtown (pin left: test requires it, newest media is 29 Nov), Kimmage Manor (MCN 42 has 29 Nov only) · B, C
- elphin · Maugherow (only Drumcliffe's non-M- file posted for 6 Dec) · B
- clonfert · Portumna (card still 22-29 Nov) · A, C

## Verified OK (page or text read: right parish, 6 Dec)
- dublin: Ardlea, Ballymun Road (olv.ie 6-Dec-26.png), Ballymun St Pappin's, Ballyroan, Donore Avenue, Dundrum, Enniskerry (monthly Parish Link), Kilnamanagh, Laurel Lodge, Loughlinstown, Mourne Road, Porterstown, Rathdrum, Sallynoggin, Shankill, Skerries
- ferns: Clonard, Horeswood, Wexford (own Sunday sheet, 6 Dec)
- kildare_and_leighlin: Clonmore, Graiguecullen/Killeshin, Kill/Ardclough, Monasterevin, Naas, Portarlington, Portlaoise, Clonaslee (29/11 on page, banner)
- ossory: Ballyhale, Durrow, Ferrybank, Kilmacow
- elphin: Ahascragh (Caltra/Ahascragh combined issue, handled by quarantine rule), Drumcliffe (own, joint site)
- tuam: An Cnoc Indreabhan, Bekan
- achonry: Ballymote, Bonniconlon, Gurteen, Tubbercurry-Cloonacool
- clonfert: Ballymacward & Gurteen, Clontuskert
- killala: Ballycroy, Belmullet
- galway (not in identity JSON; read by eye): An Spideal, Bearna, Castlegar, Galway Cathedral, Knocknacarra, Claregalway, Moycullen, St Joseph's

## Shared (genuine joint)
- dublin · Confey (combined Leixlip & Confey sheet) · Kimmage Manor (partnership) · Rathdrum (Clara Vale/Greenane) · recorded as joint, no extra declaration needed beyond existing ones
