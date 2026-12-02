# COMMAND: Diocese hunt (learning repo)

**This is a command, not a suggestion.** Use it for every new diocese, including the remaining ~24. Do not stop at the official directory’s first handful of PDFs. When a new trick works, write it here and into the Trainer **the same day**.

Clogher 22/08/2026 proved why: Expand-all cards said “no website.” The Parish Websites page + web search + **browser snapshot** (not HTTP scrape) found Magheracloone, Kilmore, Truagh, Clones `.com`, Tempo `/pdf/230826.pdf`, and Ballybay’s live HTML newsletter.

## Command (do not skip a step)

1. **Official directory first** — Expand all / parish-details / new-tab cards. Keep Irish names. Skip school sites. Facebook stays a clickable link (we cannot scrape Facebook). Parish key must not collide with the diocese folder (`clogher` → `clogherparish`).
2. **Second official list** — diocese “Parish Websites” / links page. Scrape real `href`s in a **browser** (markdown fetch strips them). Then **open every href**. Official lists go stale: `aughnamulleneast.com`, `pettigoparish.ie`, `parishofclontibret.com`, `patrickkavanaghcountry.com/html/bulletin.htm` are dead.
3. **Kitchen sink per remaining parish** — **use every search AI available** (Cursor WebSearch / Google, and any other search or “find website” agent in the chat), not memory. Queries: `"{parish} parish newsletter"`, `"{parish} parish bulletin"`, `"{parish} facebook"`, `"{parish} mcn.live"`, `"{parish} churchmedia"`, `"{parish} google drive newsletter"`, plus alias / Irish / civil / grouped names. Finds `.ie`/`.com` hosts, Facebook, multi-parish hubs (mayo.ie), Drive folders, and webcam hosts. Try `.ie` `.com` `.co.uk`. Open Parish Press / churchservices.tv only as a *pointer*. Ignore Church of Ireland twins.
3b. **Dig unknown hosts (Frank 29/10/2026)** — also check **`mcn.live`** (`/Cameras?County=` then the parish `/Camera/` page — recipe `mcn_live_parish_page` already knows the newsletter is in the church profile JSON / **Latest Bulletin** sidebar, not the webcam). Google `"{parish} bulletin mcn"` often lands on the right Camera page (Dunfanaghy proved). Also **`churchmedia.tv`**. Read old bulletin text for printed site / Drive / Outlook links. Facebook = clickable only.
3c. **Bulk digger (repo, Frank go 29/10/2026)** — `python -m harvester.webcam_bulletin_dig --county Donegal` (MCN). `--hosts churchmedia,churchservices` too. Full island: `--ireland` on **Cursor cloud only**. Match leftovers → recipes.
4. **Fingerprint + snapshot + Trainer tools** — do not trust view-source or urllib. Open the page in a browser / Playwright (`channel="chrome"`). Run Trainer **Find bulletin**, **Guess**, **Save guessed link**, fingerprint (`html_fingerprint.js`). If the listing is JS, the live DOM has the Sunday row even when HTTP scrape is blank.
5. **Prove before you claim** — source page, found URL, HTTP 200, file type, **date on the file or page**. Do not invent this Sunday. Stale-but-real (Bundoran Feb 2025, Dromore June 2026) is harvest + stale, not skip.
6. **Remember the trick** — write it into `docs/DIOCESE_HUNT.md`, `extension/html_fingerprint.js`, `parishes/site_patterns.json` (Back room catalog = its `trainer_catalog` section; then run `python scripts/build_site_memory_js.py` to regenerate `extension/site_memory.js`), and the recipe `operator_notes` / `do_not`. Bump Parish Trainer and tell Frank to Reload.

## Trainer / Back room tools (use them)

- **Find bulletin** + HTML fingerprint — CMS plugin / `/pdf/DDMMYY.pdf` / onewebmedia / Wix hash / RTF.
- **Guess** + **Save guessed link** / **Use this link** — writes a real recipe step.
- **Long bulletin** — 8-page weeklies need `max_bulletin_pages` above the default 4.
- **Save page as PDF** — HTML overwritten in place (`skip_listing_nav: true`).
- **site_memory.js** — this is the Back room memory, generated from `site_patterns.json` `trainer_catalog`. Add a new playbook there and rebuild, so the next diocese sees it.

## Tricks already learned (reuse these)

| Fingerprint / playbook | What it looks like | Recipe |
|---|---|---|
| `http_scrape_newest_pdf` | Dated `.pdf` in listing HTML | Score **filename** not `/uploads/YYYY/MM/` folder |
| Joomla `/images/newsletter/YY-MM-DD.pdf` | theparishioner.ie and onefaith.ie. 31/10/2026 theparishioner proved `26-10-25.pdf` (25/10/2026) and `26-11-01.pdf` (01/11/2026). onefaith newest proved file was `26-10-12.pdf` (12/10/2026). | Scrape the listing. Do not pin the date. The HTML article is not the PDF. Do not call onefaith fresh while the file is 12/10. |
| `DDMMYYYY.pdf` on a listing | Birr `/newsletter/` on 31/10/2026: `01112026.pdf` and `25102026.pdf`, both application/pdf. | Scrape the listing. Do not pin the filename. |
| This Sunday missing, file up to 8 days ahead | 31/10/2026 target is still 25/10/2026. Arklow's only file was 01/11/2026. Baile an Fheirtearaigh's card had 18/10 and 01/11. The picker kept 18/10, then marked it stale. | Keep this Sunday when it is listed. If it is missing, take the nearest file up to 8 days ahead. Do not take next Sunday when this Sunday is also listed. |
| Sunday harvest drops last Sunday | 01/11/2026 run 41291706897 cut ok from 392 to 295. Rerun 41313748997 reached 344 and kept 43 files dated 25/10/2026, then the final report still rejected 42 Dublin and Tuam files with that same date. | Keep a file dated exactly the previous Sunday for the whole target week. Do not require the computer clock to still be Sunday. Two weeks behind stays stale. When both Sundays are listed, this Sunday still wins. A distance of 0 days must not be treated as missing. Do not pin the filename. |
| Wix blog Download PDF button | Balbriggan `/bulletin` lists dated posts. The PDF is a file-upload button, not an `<a href>`. Proved 02/11/2026: post 25th October → application/pdf 771448 bytes %PDF-1.7. Date 25/10/2026. Harvest 41450529846 ok. | Open newest `/post/parish-newsletter…` post, then click `[data-hook=file-upload-viewer] button`. Do not pin `/_files/ugd/` hash or a wixmp token URL. Do not use the Dublin diocese card. |
| Knocklyon `/download/media/NNNN/` | Listing `/news/weekly-newsletters/` has Sunday rows. Path has no date. Proved 02/11/2026: Sunday 1st November → media/11553/ application/pdf 862623 bytes %PDF-1.5. Content-Disposition `Sunday 1st November.pdf`. | Click the top `/download/media/` link. Do not pin the media id. Do not take the seasonal Knocklyon News magazine. |
| Directory host already harvested | 02/11/2026: `sppd.ie` is St Peter's Drogheda — already ok as `saintpetersdrogheda` on saintpetersdrogheda.ie. `dungivenparish.com` is already ok as `parishofdungiven` on parishofdungiven.com. | Do not add a second recipe for the twin host. |
| Diocese `/parish/` card | 31/10/2026 Birr and Bodyke runs saved `killaloediocese.ie/parish/...` with no date. That card is not the bulletin. | Reject the card. The bulletin is on the parish listing. |
| wp-json media returns 404 | 31/10/2026 Borrisokane `/wp-json/wp/v2/media` was HTTP 404. The homepage still linked `1st-Nov.-2026-newsletter.pdf`. Harvest 41244475049 ok, date 01/11/2026. | Scrape the homepage HTML. Do not keep calling wp-json. Do not pin the filename. |
| Parishes Together `Prefix-DD-MM-YY.pdf` | 31/10/2026 harvests ok for 25/10/2026: Carraig 41244089626, Glanmire 41244092792, Glounthaune 41244096765, Watergrasshill 41244100197. | One prefix per parish. Scrape the list. Do not pin September. Do not mix prefixes. |
| Bantry family, one PDF | `bantryfamilyofparishes.ie/pdf/` is the weekly file for Bantry, Caheragh, Goleen, Muintir Bhaire, and Schull. 31/10/2026 proved `25th_October_2026.2.pdf`. | Harvest once under bantry. Do not add the other four recipes. The `.2` is a site suffix. |
| Booterstown `Sun-D-Month-YYYY` | 31/10/2026 the real file is `Sun-25-October-2026-Booterstown-Weekly-Newsletter.pdf`. Harvest 41244478540 asked for that name. The browser said miss, then the parish timed out. | Do not send Booterstown again. Do not pin the filename. |
| Undated PDF, date in the link | 31/10/2026 Doora-Barefield `doora-Barefield.pdf` has no date. The link says 1st November. Harvest 41251538752 saved that file and stored no date. | Score the link text. Do not call the stored date 01/11/2026. Do not send that harvest again. |
| Ennis `1stB-November.pdf` | 31/10/2026 that filename scored as 01/10/2026. `25th-October.pdf` is also on the list and is this Sunday. Harvest 41252519900 kept `25th-October.pdf`. | Keep this Sunday's file. Do not take `1stB-November.pdf` while `25th-October.pdf` is listed. |
| Kilbrittain `26-11-1.pdf` | 31/10/2026 `/images/bulletin/26-11-1.pdf` is a real PDF, 170128 bytes. The day is one digit. Harvest 41253689732 saved it. Date 01/11/2026. | Read `26-11-1` as 01/11/2026. `26-10-18` stays 18/10/2026. Do not pin the name. |
| Kildare 24-page newsletter | Harvest 41252949103 downloaded Kildare-Parish-Newsletter-25th-October-2026.pdf and rejected 24 pages (max 4). File is application/pdf, 1159659 bytes. | `max_bulletin_pages: 28` on the Kildare recipe only. Do not raise the global cap of 4. Do not pin the filename. |
| Kilbroney media library | 31/10/2026 newest bulletin in wp-json is Bulletin-16.10.26-.pdf, dated 16/10/2026, uploaded 23/10/2026. | Leave it. Do not send the same harvest again. |
| Category page JPG | 31/10/2026 Durrow `/category/newsletter/` has `newsletter-25-oct-2026.jpg`. | Scrape the category. Skip the resized copy. Do not pin the name. |
| `wp_json_newest_media` | WordPress media library | `href_patterns` for bulletin words; harvest UA |
| 403 page, file is still there | Cloyne 24/10/2026. urllib gets a page titled 403 - Forbidden | Ask the browser for this Sunday's uploads name. Cloyne is Newsletter-18th-October-2026-29th-Sunday-in-Ordinary-Time.pdf. Harvest 40095219846 ok, 18/10/2026. Another parish with that same page is the same trick. Do not pin the dated name. Do not retry urllib until the time limit. |
| `predicted_dated_pdf` / `js_dated_pdf_list` | `/pdf/DDMMYY.pdf` (Tempo, Enniskillen, Derry Pattern A) | Listing may be **JavaScript**. HTTP scrape of `news.html` looks empty. Fetch the rewritten PDF. Prefer HTTP if TLS fails. |
| `js_overwritten_html_newsletter` | `parishnews.htm` view-source blank; live page has this Sunday | `print_to_pdf` + `skip_listing_nav` + wait for JS. Do not pin `109.228.27.39/templates/?a=` |
| Wix `/_files/ugd/` hashed PDF | Date is in **link text** only | Click `newest_dated` — never pin the hash (Irvinestown, Truagh) |
| One.com `onewebmedia/*.pdf` | Lisnaskea `23082026.pdf`; Galloon hashed `S25C` + dated text | Click `newest_dated` if cert expired or hash has no date |
| `DD.MM.YYYY` in filename | `Newsletter-23.08.2026.pdf` | Date parser must read 4-digit year **before** `08.20.26` |
| Weekly **RTF** | Magheracloone `23rd-August-2026-.rtf` | HTTP-scrape `.rtf` → LibreOffice to PDF |
| HTML overwritten in place | Culmaine / Donagh / Kilmore parish-news / Tullycorbet | `print_to_pdf` + `skip_listing_nav` |
| Image on Latest Bulletin | Fintona `Sunday-Dth-Month-YYYY.jpg` in an old `/2026/01/` folder | `image_stack` the visible Sunday image. NextGEN `/wp-content/gallery/` is **not** `/uploads/` |
| Canva parish site (photo of sheet) | Ardboe `ardboeparish.my.canva.site/website` — `ardboeparish.com` redirects here. Weekly bulletin is a photo, not a PDF. Frank proved Sunday 25/10/2026 on the sheet. | `image_stack` `prefer=largest` + `img[src*="_assets/media"]`. Skip `blob:` currentSrc. **Never pin** `/_assets/media/<hash>.png` — hash changes when they swap the photo. Accessibility text can miss the image — open the page. |
| Google Drive year folders | Parent Parish Newsletters stays; year folders get new ids each January (2026 → 2027 → 2028). Bruckless parent `1jPOi4GRU…`. Files `YY.MM.DD.pdf` (`26.10.25.pdf` = 25/10/2026). | Start on **parent** only. Click folder named this year. Do not pin year-folder id (`1z9goh6…` is 2026 only) or `/file/d/` id. |
| Dead official hostname | `clonesparish.ie`, `errigaltruparish.com`, `monaghan-rackwallace.ie` | Search the live twin (`.com`, `truaghparish.com`) |
| Shared bulletin | Clontibret + Muckno; Tyholland + Monaghan & Rackwallace | Harvest once under the host parish. The other parish stays on the A-Z list as a labelled link (`bulletin with …`). Do not pin this week's PDF. |
| `faithful_ie_family_newsletters` | Cork family hubs: OneFaith, West Cork, The Parishioner, OurParish, Bantry `/notices`, Cathedral `/notices/newsletter`, Parishes Together `/notices/newsletters`, Kilbrittain `/bulletin` | Harvest the listing once. Official `/parishes/Name` may 404. `familyofparishes.ie/news` is notices only. Do not pin dated PDFs. |
| Expired HTTPS | Lisnaskea / Galloon | Playwright + `ignore_https_errors` — urllib scrape will fail |
| Ardagh Longford `/pdf/DDMMYY.pdf` | St Mel's — `parishnews.htm` looks yearless/stale; real files are `https://longfordparish.com/pdf/270926.pdf` | `predicted_dated_pdf` (same Tempo pattern). Prove from PDF text dates, not the HTML list. |
| Ardagh Edgeworthstown WP compressed | `edgeworthstownparish.ie/.../parish-newsletter/` — `sunday-newsletter-DD-MM-YYYY-edgeworthstown_compressed.pdf` (+ separate `rathowenstreete_compressed`) | `http_scrape_newest_pdf` with href_patterns. Official directory had no site — kitchen-sink. Streete → alias of Rathowen. |
| Ardagh Mohill WP **pages** | Newsletter is a WP *page* slug `newsletter-27th-september-2026`, not a post. Listing thumbnails lag. Fenagh + Gortletteragh text is inside the Mohill page. | `print_to_pdf` newest Newsletter page (discover via `/wp-json/wp/v2/pages?search=Newsletter&orderby=date`). Alias Fenagh + Gortletteragh → mohill. |
| Ardagh Clonguish / Newtownforbes Docdownloads | Official card had no site. Kitchen-sink: `clonguishparish.ie` same CMS as Drumlish/Aughavas. Newest file `Clonguish Newsletter 27.09.2026#####.pdf` (dated in filename; archive row may show Fri before Sunday). | `http_scrape_newest_pdf` on Docdownloads; score **filename** date. |
| Ardagh Kilronan live twin | Official `kilronanparish.ie` dead. Live: `parishofkilronan.ie/newsletter/` with `/wp-content/uploads/DD.MM.YYYY.pdf`. | `http_scrape_newest_pdf`; score filename. |
| Ardagh Kiltubrid overwritten /news/ | Official card no site. Live `kiltubridparish.com/news/` stacks Sunday HTML (Mass Times & Intentions). | `html_text_bulletin` print_to_pdf + skip_listing_nav. |
| Ardagh Moydow + Legan shared PDF | Official `parishardaghmoydow.com` dead. Live: `ardaghmoydow.com/pdf/DDMMYY.pdf`. Same file covers Ardagh, Moydow, Legan, Ballycloghan. | Harvest under `ardaghandmoydow`; alias `leganballycloghan`. |
| Killala ChurchTV Crossmolina | Current PDF is linked on `churchtv.ie/crossmolina/` but stored under `/wp-content/uploads/2021/02/` while the filename is the real Sunday (`4th-October-…pdf`, proved 04/10/2026). | `http_scrape_newest_pdf` the page. Do not date-rewrite the 2021/02 folder. |
| Killala Mayo.ie newsletters | Belmullet PDF and Ballycroy PNG live on `mayo.ie` parish-newsletter pages. The getmedia GUID changes every week. The date is in the link text and the filename. | Scrape the listing. Do not pin the GUID. PNG is not a PDF/JPEG recipe. |
| Mayo.ie hub goldmine | Frank 29/10/2026: https://www.mayo.ie/parish-newsletter cards list many parishes with DD-MM-YYYY (Attymass, Belmullet, Bonniconlon, Charlestown, Kilmovee, Knock, Westport, … — many already 25-10-2026). Google/WebSearch finds this hub. | Always check the hub before writing off a Mayo/Killala/Tuam/Achonry leftover. Then scrape that parish’s mayo.ie listing. Do not pin getmedia GUID. Harvest shared files once. |
| Achonry wrong-file → mayo.ie | Diocese cards print admin HTML (`achonrydiocese.org/parishes/mayo/…`) → “wrong file scraped”. 29/10/2026: Charlestown, Bonniconlon, Kilmovee listings on mayo.ie show October 25th 2026. | Recipes: mayo.ie scrape like Belmullet. Do not harvest diocese profile pages. |
| Multi-engine hunt + dig old bulletins | Frank 29/10/2026: use every search AI / website-finder available; also MCN + churchmedia; read old bulletin text for printed site / Drive / Outlook / SharePoint links. | Kitchen-sink step 3 + 3b. MCN recipe already knows JSON newsletter location. Facebook = clickable only. Do not invent hosts from memory. |
| `mcn_live_parish_page` leftover skips | Diocese card has no site. `mcn.live/Cameras?County=` still lists a camera. JSON newsletter is beside the camera. | `site_type mcn_live_parish_page`. 03/10/2026: Portarlington, Rathmore, Galway St Joseph this-week PDFs. Do not pin CloudFront UUIDs. Same bytes on two Rathmore cameras = harvest once. |
| Kildare `/current-newsletter/` leftovers | Same Pattern F as Arles/Naas. GET 200 `%PDF` then unskip. | 03/10/2026: Bagenalstown, Borris, Mountmellick were 27/09/2026 weekend files. Abbeyleix still redirected to June 2020 — leave skip. |
| Kildare leftover kitchen-sink twins | Official card often only kandle.ie. Live hosts: kildareparish.ie `/newsletter/`, graiguecullenkilleshin.com homepage PDF, mountrathparish.ie `NewsLetters` (spaces + UUID in filename — score **filename** date, quote the URL), parishnewsletter.killparish.ie HTML posts (PNG on page → print_to_pdf). Monasterevin `/current-newsletter/` redirects to scanner `3341_001.pdf` — date is in the listing link text (`4th October`). | 05/10/2026: Kilcock Pattern F 27th-Sunday `/2026/10/`; Kildare town + alias Nurney/Kildangan; Graiguecullen homepage; Monasterevin Pattern F; Kill HTML; Mountrath + alias Ballyfin. Sallins + Two Mile House alias Naas. Do not pin dated names or scanner/UUID ids. |
| Limerick kitchen-sink | Official card is limerickdiocese.org. Live files: `saintnicholasparish.ie/parish-newsletter/` (04/10/2026 PDF, also St Mary's) and `monaleenparish.ie` wp-json PDF (27/09/2026). | Harvest St Nicholas once. `stmarys` stays skip as bulletin with St Nicholas. |
| Limerick leftover Pattern F | Official card is limerickdiocese.org. Live twin `stjosephsparish.ie/current-newsletter/` redirects to this-week PDF. | `permanent_redirect_document`. 05/10/2026: stjosephs 04/10 PDF 372227 bytes. Do not pin dated name. Do not map Killaloe `sixmilebridgeparish.ie` onto Limerick Cratloe. |
| Limerick diocese-card websites 07/10/2026 | Walked the 51 `limerickdiocese.org` skip cards. None host a PDF. Globe links that have a this-week file: `shannonwestchurches.ie/newsletter-archive/` and `dkrparish.ie/useful-links/newsletters/`. | `http_scrape_newest_pdf`. Score the filename. Do not pin the dated name. Shannon West PDF text names Coolcappa/Kilcolman, Shanagolden/Foynes/Robertstown, Loughill/Ballyhahill and Glin. Harvest once under `shanagoldenrobertstownfoynes`. Alias the other three. DKR file is Donoughmore/Knockea/Roxboro only. 07/10/2026 proved: NL-4th-Oct.-2026.pdf GET 200 application/pdf 520491 bytes %PDF, link text Newsletter 4th October 2026. Newsletter-2026-10-04-1.pdf (folder `/2026/09/`) GET 200 application/pdf 377564 bytes %PDF, link text Newsletter 2026-10-04. Listing also has Newsletter 2026-10-11 (401542 bytes). Ardagh homepage still 20/09/2026. Askeaton homepage still 07/12/2025. Croom news still 2021. Kilmallock has no bulletin file. bruffparish.ie and stsaviourslimerick.com do not resolve. moyrossparish.com is a hosting default page. 37 cards have no website and no file. |
| Kilfenora covered by Galway LIVE | Homepage had a separate coming-soon stub `kilfenora-and-kilmacduagh` while Galway card is already `galway-kilmacduagh-and-kilfenora`. | Remove the duplicate stub from `_CANONICAL_DIOCESES`. Recipes stay in `parishes/recipes/galway/`. Redirect old stub URL to the Galway viewer. |
| Armagh continuous leftover 05/10/2026 | Beragh /pdf/DDMMYY.pdf (041026). Dunleer Pattern F /current-newsletter/. Cullyhanna live twin lowercregganparish.com JPEG Sunday-4th-October-2026-page-001. | predicted_dated_pdf / permanent_redirect_document / http_scrape_newest_images. Do not pin dated names. Official card was Facebook-only for Cullyhanna. |
| Limerick Mura hashed newsletter | Cathedral `Current Newsletter` and Caherdavin listing `Newsletter 270926` use `/index.cfm/_api/render/file/?method=inline&fileID=` hashes. Date is in the PDF or the **link text**, not the UUID. | Click Current Newsletter / scrape newest_dated listing. Do not pin fileID. 05/10/2026: stjohnscathedral 04/10 PDF 2134463 bytes; christtheking 27/09 PDF 860033 bytes. |
| Kilfenora / Kilmacduagh leftovers | Recipes live in `parishes/recipes/galway/` (no separate kilfenora folder). Kinvara JPEG stack is this-week. Ballinderreen is the same file. | Harvest Kinvara once. `ballinderreen` stays skip (`alias_of` kinvara). Clonfertgalway cards, Lisdoonvarna PNG screenshots, Ballyvaughan 20/09 HTML, Ardrahan June 2025 PDFs stay skip. |
| Galway Bearna Duilleog | Official card is clonfertgalway. Live `barnafurboparish.ie/index.php/weekly-duilleog-newsletter/` has dated `4thOct2026.pdf`. Keep Irish (Duilleog, Aifrinn, An Domhnach). | `http_scrape_newest_pdf`. Score filename. Do not pin dated name. |
| Galway Castlegar churchmedia | Official card no file. `churchmedia.tv/st-columba` API newsletter covers Castlegar + Coolough. PDF text `4th Oct 2026`. | `churchmedia_newsletter` slug `st-columba`. Do not pin `/newsletter/<token>`. |
| Galway MCN name collision | `mcn.live/Camera/st-annins-church` is Killannin Rosscahill (no newsletter). `seipeal-n-ainnin-2` is Paróiste an Chnoic / Indreabhán (Tuam-side; not a Galway recipe key). | Do not map Indreabhán’s Nuachtlitir onto `killannin`. |
| Elphin Roscommon wp-json | Joint card achonryelphin.ie/parish/roscommon/ has no file. `roscommonkilteevanparish.ie/bulletin/` table is empty. Media library has `4th-Oct-2026.pdf`. | `wp_json_newest_media`. 07/10/2026: GET 200 application/pdf 502862 bytes. Text Sacred Heart, Roscommon, Sunday 4th October. Kilteevan is the same file. Do not pin the dated name. Achonry folder has no remaining skips. |
| Cloyne Carrigtwohill and Newmarket 07/10/2026 | Cards link the parish hosts. Weekly files are wp-json media, not homepage hrefs. | Carrigtwohill `27th-Sunday-4th-October.pdf` 360084 bytes, text 3rd/4th October 2026 (filename has no year; media date is 04/10). Newmarket newest newsletter is `Newsletter-Sunday-27th-September-2026.pdf` 615183 bytes. A later Newmarket JPEG is a photo, not the bulletin. `wp_json_newest_media`. Do not pin dated names. |
| Kilmore leftovers 07/10/2026 | Diocese pages are WordPress. Cloonclare `/newsletter` lists `Bulletin 4th October 2026.pdf` (spaces in the name). Laragh `/wp/newsletter/` lists `4th-October-2026.pdf`. Ballinamore `/newsletters/` posts then a PDF for Oughteragh and Drumreilly Lower. | `http_scrape_newest_pdf`. Score filename. Do not pin dated names. Corlough is not named in the Ballinamore file. Church of Ireland dkea.ie is not this diocese. |
| Dingle Fógraí | `dingleparish.ie` wp-json media has `October-4th-2026.pdf` plus JPEG previews. HTML Fógraí post is the same week. Keep Irish. | `wp_json_newest_media`, skip jpg. Do not pin the dated PDF. |
| Ferns cards are mass times | ferns.ie parish rows are mass times plus a 2013 church photo. The Website line, when present, is the live host. | 07/10/2026: Ferns town `fernsparish.ie/parish-newsletter/` PDF (filename 3–4 Oct; text is 27th Sunday 04/10 and also prints 10–11 Oct intentions). Kilmore `kilmoreparish.com/newsletter` GoDaddy `2026100304.pdf` (weekend span; PDF text 3–4 October). Wexford `wexfordparish.com` four `Sunday-October-4th-*-scaled.jpg` (page 1 text 4th October 2026). Do not pin dated names. Kilrush newest is June 2026. Cushinstown media newest is Easter 2024. Bunclody DNS dead and MCN camera 232 has a null newsletter URL. |
| Ferns first-25 cards 24/10/2026 | The hunt probed ferns.ie itself. The file is on the parish host named on the card, or on a host the card never lists. | Adamstown Website line is saintabbans.com. Newsletters page lists 18th October, 2026. HTML, no PDF. Print it. Do not pin ?p=1605. St Senan's host is stsenansenniscorthy.ie. n18october2026.pdf is 18/10/2026, 664827 bytes, %PDF. current-newsletter already redirects to n25october2026.pdf. Do not take 25/10 while the harvest Sunday is 18/10. Clonardparish.ie shows a Sunday Mass sheet dated 25/10/2026. St Aidan's current-newsletter is Newsletter-3rd-October-2026.pdf. |
| Cashel cards have no file | cashel-emly.ie parish rows are priests, mass times, and 2018 church photos. | 07/10/2026: Doon `doonparish.ie/current-newsletter/` redirects to this week's PDF (text Sunday 4 October, St Patrick's Doon). Killenaule & Moyglass `killenaule.net/category/newsletter/` posts two JPEGs (`Sunday-` mass sheet and `Newsletter-` parish sheet, both 4th October 2026). Filter those names so the theme background and lotto ads are not stacked. Do not pin dated names. Do not harvest Church of Ireland cashelunion.ie. |

| Meath St Mary's Drogheda A3 | Diocese map has no file. `stmarysdrogheda.ie` HTML is Cloudflare 403. Weekly file is `/wp-content/uploads/YYYY/MM/a3-bulletin-DD.MM.YYYY.pdf`. | `predicted_dated_pdf`. 07/10/2026: 04.10.2026 PDF 491126 bytes, text Sunday 4th October, also Holy Family intentions. Harvest once. `holyfamilydrogheda` stays skip (`alias_of`). Do not pin the dated name. Do not use holyfamilyparish.ie (Dublin). |
| Meath Wix map is not a parish list | https://www.dioceseofmeath.ie/map-of-parishes is Wix CMS (68 parish rows). urllib/SSR showed almost no cards. Second official list: `/priests`. Pastoral areas page has no parish hrefs. | Browser / kitchen-sink the remaining parishes. Do not harvest `facebook.com/dioceseofmeath`. |
| Meath `/current-newsletter/` | Athboy, Dunshaughlin, Kells, Kilbeggan redirect to this-week PDF (same as Kildare). | `permanent_redirect_document` on `/current-newsletter/`. Do not pin the dated file. |
| Meath Squarespace listing with no `.pdf` href | Tullamore `/parish-weekly-bulletin` titles the Sunday file as an article. The PDF is on an inner `/s/` page. Article slug is a hash with no Sunday date, so `post_slug_patterns` cannot score it. | Skip until a listing scrape works. Do not pin `/s/Bulletin-…pdf`. |
| Meath Navan Squarespace dated article + `/s/` PDF | `/bulletin/04-october-2026` carries the Sunday in the slug. Inner `/s/04-October-2026.pdf`. | `http_scrape_newest_pdf` + `post_slug_patterns` `/bulletin/`. Do not pin `/s/`. Not the same as Tullamore hashes. |
| Meath Curraha listing + Ardcath alias | `/bulletin/` has dated Sunday PDF hrefs. PDF title names Ardcath/Clonalvy and Curraha. | `http_scrape_newest_pdf` on `/bulletin/`. Alias `ardcath`. Do not pin dated uploads. |
| Meath Kingscourt WP media iframe | Weekly PDF is in wp-json media / post iframe, not a listing href. | `wp_json_newest_media` with `bulletin` + skip Gyproc. Do not pin `phooriss` dated names. |
| Meath Kilskyre Joomla HTML | `/parish-bulletin/` is this week's notices (no PDF). | `html_text_bulletin` print_to_pdf + `skip_listing_nav`. |
| Meath Clara HTML posts | `/wp/category/newsletter/` newest post is the weekly HTML newsletter. | Click `first_match` then print_to_pdf. Do not pin the dated slug. |
| Meath Beauparc MCN leftover | Parish site newsletters stale. Camera JSON has this-week PDF. Kentstown camera same bytes. | `mcn_live_parish_page` id 629. Harvest once. Do not pin CloudFront UUID. |
| `mcn.live` /Camera/ | Webcam page. Weekly PDF is in the church profile JSON (Glenfin and others Frank trained). | `mcn_live_parish_page`. Do not harvest the stream. Do not pin a dated file. |
| `churchmedia.tv` | “View Our Latest Newsletter” on the livestream page (Portaferry). | `churchmedia_newsletter`. Do not pin `/newsletter/<token>`. |
| `churchservices.tv` | Webcam. Sometimes a pointer to a real parish site. | Look for a newsletter on the page. Do not invent a PDF. Do not harvest the stream. |
| `/current-newsletter/` | Same path every week; redirects to this Sunday’s PDF (Naas / Kildare / Meath / Bellaghy). | `permanent_redirect_document`. Do not pin the dated upload. Always set `disable_stale_rescrape_fallback`. |
| Stale `/current-newsletter/` + homepage admin files | Bellaghy 28/10/2026: redirect was 11-Oct PDF (honest stale). Rescrape of homepage grabbed `pope-francis-….jpeg` → false failed. | Leave stale. Never homepage-rescrape permanent redirects. Referee: `manual_review` for `permanent_redirect_document` / `/current-newsletter/`. |
| Recipe `ignore_https_errors` | Clonmany `ERR_CERT_COMMON_NAME_INVALID`. Flag on recipe only helped if Playwright `new_context` sees it. | Merge recipe flag in **replay** (`_apply_recipe_host_overrides`) and fetcher `_apply_recipe_timeouts`. host_profiles.json is sparse. |
| Clonmany `.ie` → `.com` `/pdf/DDMMYY.pdf` | `.ie/newsletter/` has bad cert + JS showcase with no PDF hrefs. Redirects to `.com/index.html`. Real file `https://clonmanyparish.com/pdf/251026.pdf`. | `dated_pdf_path` on `.com`. Rewrite DDMMYY. Harvest 40791335597 ok 25/10/2026. Do not pin the dated name. Do not train on `.ie/newsletter/`. |
| Banagher Dropfiles newest at top | Homepage lists `/files/9/Newsletters/406/…25th-October-2026`. SEF and `task=frontfile.download&catid=9&id=406` both return `%PDF-1.3`. Old recipe pinned June id 395 + position bottom → false stale. | `joomla_dropfiles`, `newest_dated`, position **top**. Do not pin id 406. Harvest 40863590686 ok. |
| Parish Messenger needs click+download | Melmount / Sion Mills used bare `print_to_pdf` and stayed on September text. Buncrana / Carndonagh click `CLICK HERE to load Current Newsletter` then download and get this week. | `parish_messenger`: goto → click Current Newsletter → download `use_captured_url`. Do not print the listing page alone. |
| Parish Messenger dead `.pdf` fallback | Sion Mills harvest 40866608255: click fallback `a[href$=.pdf]` grabbed homepage `/pdf/090820.pdf` → HTTP 404. | Text selectors only (`CLICK HERE to load Current Newsletter`). `href_skip_patterns` for GiftAid, CatholicIreland, old pdf names. Never fall back to bare `.pdf` on the listing. |
| Melmount + Sion shared HTML news | 29/10/2026 browser: `melmountparish.com/parishnews.html` already shows 25 Oct HTML (Fr Sean, Melmount + Sion collections). Messenger click is gone. | `html_text_bulletin` print_to_pdf + `skip_listing_nav`. Alias `parishofsionmills` → `melmountparish`. Do not print Sion news.html alone. |
| Clonleigh category lags homepage | 29/10/2026: `/category/newsletter/` still top = 18 Oct; homepage already has 25 Oct at `/2026/10/25/...` (Sunday publish, not Saturday). | Recipe start_url = homepage. Click top Strabane Pastoral Area Newsletter. `clonleigh_candidate_urls` tries Sat then Sun folders. |
| Derry churchtv / foxfordparish | Recipes under `recipes/derry/` with no evidence rows → `no_evidence`. Real homes are `achonry/gurteen` and `achonry/foxford`. | `skip: true` the Derry duplicates. |
| Ardstraw Latest vs Past list | 29/10/2026: Latest Parish Newsletter on parishnews.html already shows 25 Oct body; Past Newsletters top is still 18 Oct. | Print parishnews.html (skip Past click) when Latest has real text. |
| Bellaghy /current-newsletter/ | 29/10/2026 HEAD → `25-Oct-2026.pdf`. Was honest stale on 11-Oct. | Same permanent_redirect download. Reharvest. Keep disable_stale_rescrape_fallback. |
| Carrickmacross 5-page PDF | Harvest failed Too many pages: 5 (max 4). | `max_bulletin_pages: 8` on recipe (same lesson as Claudy). |
| Ballygall name shape | Blog has `Newsletter-for-October25th.pdf`. Pinned `2026-09-27-newsletter.pdf` / guessed `2026-10-25-newsletter.pdf` 404. | `http_scrape_newest_pdf` on `/index.php/blog/`. |
| Straide/Bohola shared Oct PDF | `Bohola-Straide-Newsletter-25th-October-2026.pdf` HTTP 200. | Scrape under straide; alias Bohola → straide. |
| Dublin pinned dated downloads | Baldoyle/Ballinteer recipes pinned 18 Oct; sites already have 25 Oct (`Newsletter-25th-October.pdf`, `Sunday_Message_20261025.pdf`). Ballybrack pinned 17–18 Oct HTML while news.html top is 24th & 25th. | `http_scrape_newest_pdf` for Baldoyle/Ballinteer. Ballybrack: start news.html → click top Newsletter → print_to_pdf. |
| Blanchardstown current-newsletter | 29/10/2026: `/current-newsletter/` is the weekly PDF. Archive is `/newsletters/` (plural). Recipe had singular `/newsletter/`. | `permanent_redirect_document` + `disable_stale_rescrape_fallback` (Bellaghy pattern). |
| ISO `YYYY-MM-DDandDD` filename | `newsletter-2026-10-18and25_new.pdf` — plain ISO stopped at 18 → false stale. | Referee: `_ISO_AND_DAY_RE` before plain ISO; take the later day (Sunday). |
| Long Word / pastoral newsletter | Claudy `NEWSLETTER 25-10-26.docx` is 5 pages; default max is 4. | Set `max_bulletin_pages` on the recipe (Claudy 8). Same lesson as Clonleigh / Long bulletin. |
| Askea `/newsletters/` dated folder | Holy Family Askea + Bennekerry + Tinryland. Listing HTML has `…/newsletters/YYYY/MM/YYYYMMDD-….pdf`. `/current-newsletter/` is **404**. | `http_scrape_newest_pdf` on `/newsletters/`. Score **filename**. Harvest once under `askea`. Alias Bennekerry + Tinryland. Do not pin `20261004-…pdf`. |
| Kerry diocese card leftovers | Many skips only had the official card. Later weeks upload `Download Newsletter` PDFs under `/wp-content/uploads/2026/10/`. | `http_scrape_newest_pdf` on `dioceseofkerry.ie/parish/<slug>/`. Score filename. 05/10/2026 unskipped 13 (incl. Castlemaine, Abbeydorney, Annascaul, Spa). Do not pin dated names. |
| Kerry Kenmare live twin | Diocese Kenmare card still June 2026. Live listing `kenmareparish.ie/other-information/newsletters/` has `40-Sunday-4th-October-2026-….pdf`. Header names the Kenmare Pastoral Area; the file is Kenmare parish (Holy Cross). Kilgarvan + Tuosist have their own card PDFs. | `http_scrape_newest_pdf` the Kenmare listing. Score filename. Do not harvest that file twice for Glengarriff or Sneem. |
| Kerry St John's wp-json | Diocese St John's card says no newsletter. `stjohns.ie/newsletter/` HTML still linked `2025/07/Newsletter.pdf`. Media library has `041026-newsletter-.pdf` (trailing hyphen; `041026` = 04/10/2026). Keep 9.00am as Gaeilge. | `wp_json_newest_media` on `stjohns.ie`. Do not pin the dated name. Ignore Church of Ireland Ashe Street. |
| Moycullen `/2016/02/` + `DD.MM.YYYY.pdf` | Listing `/newsletter/` has `04.10.2026.pdf` in a stale upload folder. | Score **filename**. Do not date-rewrite `/2016/02/`. Same as ChurchTV `/2021/02/`. |
| Killeigh HTML newsletter | `killeigh.com/newsletter.html` is the weekly bulletin (no PDF). kandle.ie card has no file. | `html_text_bulletin` print_to_pdf + `skip_listing_nav`. Keep Irish. |
| Knocknacarra Wix hash | Homepage hashed `/_files/ugd/` PDF; text `4th October, 2026` / Paróiste Naomh Eoin. | `wix_html` click `newest_dated`. Do not pin the hash. |
| Dublin official A-Z | https://www.dublindiocese.ie/parishes/parishes-a-z/ — 194 territorial `/parish/<slug>/` cards. Website is the table Website cell. Footer Payzone/Crosscare/vocations are not parish sites. | Scrape the card. Do not store facebook.com/dublindiocese. |
| Upload folder is not the Sunday | Balally PDF lives in `/wp-content/uploads/2020/06/` with filename `4th-October-2026-…`. Tuam cathedral PDF lives in `/2026/06/` with filename `Newsletter-October-4th-2026.pdf`. | Score filename date. Do not date-rewrite the folder. Same lesson as Killala ChurchTV `/2021/02/`. |
| Ossory cards 403 | ossory.ie parish pages often hit SiteGround captcha from cloud IP. | Kitchen-sink `{parish}parish.ie` and `{parish}parish.com`. Do not pin dated names. Castlecomer listing titles Twenty sixth Sunday but the PDF filename `Newsletter-2-2.pdf` has no date — leave skip until the file itself is dated. |
| Ossory leftover kitchen-sink 05/10/2026 | Mooncoin Grapevine homepage PDF. Templeorum `/newsletter/` (also `/current-newsletter/` redirect). Ferrybank+Slieverue shared `ferrybankslieverueparishes.ie`. Rosbercon `YYYY.MM.DD.pdf` is the joint Glenmore file from Aug 2026. Ballyhale liturgical `27th-Sunday-in-Ordinary-Time-2026`. Kilmacow `.com` listing 403 — `wp_json_newest_media`. Durrow.ie JPEG `newsletter-04-oct-2026.jpg` in `/2026/09/`. | Scrape the listing. Alias Slieverue → ferrybank, Glenmore → rosbercon. Score filename not folder. |
| Tuam vocations.ie | Many parish-details cards repeat vocations.ie from the diocese footer. | Ignore. Use the real parish host (castlebarparish.ie, tuamparish.com, athenryparish.ie). |
| Tuam MCN nuachtlitir 07/10/2026 | Official cards have no file. `mcn.live/Camera/an-cheathru-rua` (id 531) and `seipeal-n-ainnin-2` (id 95) JSON titles are Nuachtlitir 4ú Deireadh Fómhair 2026. | `mcn_live_parish_page`. PDFs 259588 and 300797 bytes. Keep Irish (Paróiste an Chillín / Paróiste an Chnoic). Do not pin CloudFront UUIDs. Do not map Indreabhán onto Galway `killannin`. Tuam cathedral MCN is the parish already harvested at tuamparish.com. Bekan post is a PNG, not a PDF or JPEG. |
| Shared Dublin / Waterford files | Edenmore + Grange Park same stbenedicts-stmonicas PDF. Narraghmore + Moone same listing. St Paul’s + Butlerstown same stpaulsandbutlerstown.ie PDF (also MCN `st-paul-s` / `buttlerstown` same bytes). Portmarnock + Kinsealy same `/newsletters/` PDF. Saggart + Newcastle same `srbnparishes.ie` PDF. | Harvest once. Alias the other key. |
| Waterford leftover kitchen-sink 05/10/2026 | Clonmel St Mary’s `/newsletter` dated `/images/3rd october 2026.pdf` (link text 4th October). Clonmel SS Peter & Paul `newsletter.php` DDMMYY Web JPEG scans under `/resources/`. Dungarvan monthly `St.-Marys-Parish-Newsletter-October-2026.pdf` — skip Faith-at-Home (not the parish bulletin). Abbeyside newest 13/09. Cappoquin newest July. Sacred Heart `curr_newsletter.pdf` still Sept week. JBM archive ends March. MCN Waterford cameras mostly empty/stale. | Scrape the listing. Alias butlerstown → stpaulswaterford. Do not pin dated names. Do not harvest Faith-at-Home. |
| Tuam mayo.ie leftovers | Official Tuam cards often have no site. Mayo County Council `mayo.ie/en-ie/parish-newsletters/` hosts this-week PDFs for Burrishoole, Kilvine (Ballindine), Ballyhaunis, Balla-Belcarra, Islandeady-Glenisland, Partry-Tourmakeady (27/09). | Same Killala mayo.ie pattern. Scrape the listing. Do not pin getmedia GUID. PNG is not a recipe. Ballintubber/Carnacon/Killawalla same shared file — harvest once (already LIVE). |
| Tuam Corofin `/newsletter.pdf` | Cummer & Kilmoylan live on `corofinbelclare.ie`. Homepage links `/newsletter.pdf` overwritten each week. PDF text carries the Sunday. | `http_scrape_newest_pdf` the homepage. Path is stable undated — not a pin. |
| Tuam Louisburgh `/newsletter/` | Homepage has wide banner JPEGs only. The dated weekly PDF is on `/newsletter/` (`2026-10-04-….pdf`). | Scrape `/newsletter/`. Do not harvest banner JPEGs. Do not pin dated names. |
| Tuam Annaghdown live twin | Official `corrandullachurch.com` DNS dead. Live `annaghdownchurch.com/newsletters/` has `Newsletter-October-4th-2026.pdf`. | `http_scrape_newest_pdf`. Score filename. Keep Irish. |
| Tuam Westport Wix PDF Viewer Pro | `westportparish.ie` post titled 4th October 2026. File is inside PDF Viewer Pro; no scrapeable `.pdf` / ugd href. | Leave skip until a PDF/JPEG href exists (same as Balbriggan). Alias Kilmeena → Westport. |
| Shared Dublin / Waterford files | Edenmore + Grange Park same stbenedicts-stmonicas PDF. Narraghmore + Moone same listing. St Paul’s + Butlerstown same stpaulsandbutlerstown.ie PDF. Portmarnock + Kinsealy same `/newsletters/` PDF. Saggart + Newcastle same `srbnparishes.ie` PDF. | Harvest once. Alias the other key. |
| Dublin leftover kitchen-sink 05/10/2026 | Skip recipes still had a parish host. Later week: `/newsletters/` dated JPEG (Ardlea), `/current-newsletter/` (Blackrock SJB), wp-json `NL2026-MM-DD.pdf` (Terenure), SRBN hub trailing-hyphen `2026-10-Oct-04-News-.pdf`. Firhouse `Weekly-Notice-Partners.pdf` is the amalgam. | Unskip only GET 200 `%PDF`/JPEG + date. Alias shared files. Do not pin dated names. Squarespace `/s/` (Malahide) and Wix `October.pdf` (Balbriggan) stay skip until listing scrape works. |

## Clogher leftover after kitchen sink (do not re-hunt blindly)

Facebook / no live weekly file on 22/08/2026: Aughnamullen East, Belleek-Garrison, Brookeboro-Fivemiletown, Cleenish (`parishofcleenish.com` is a COVID ticket page), Clogher town, Eskra, Inniskeen (Kavanagh bulletin **404**), Killeevan, Latton, Pettigo, Rockcorry, Trillick, Tydavnet. Shared (leave skipped): Clontibret → Castleblayney / Muckno; Tyholland → Monaghan & Rackwallace (`past-newsletters`). Killanny `/parish-bulletin` is harvested as stale HTML (May / 2021 lockdown text) until they overwrite it.

## Do not

- Do not harvest Facebook, or invent a PDF because a card says “weekly newsletter.”
- Do not harvest the same shared file twice into the mega PDF.
- Do not harvest Church of Ireland / Anglican twins.
- Do not pin dated filenames, Wix hashes, or `109.228` article ids.
- Do not mark the public diocese page done until harvest writes `docs/dioceses/<key>/`.
- Do not disable `HARVEST_MEGA_PDF`.

## Onboarding pack (one day)

Do **not** start until Frank names the diocese. Kitchen-sink search is the command above. This pack is how that diocese becomes a folder harvest can see.

Killala onboarding started 02/10/2026 (folder `killala`, stem `killala_diocese`, town key `killalaparish`). Official list: https://www.killaladiocese.org/parishes-ministries/parish-details/ (22). Not on the public homepage until a harvest writes `docs/dioceses/killala/`. Do not store `facebook.com/dioceseofkillala` as a parish Facebook. `ballycastleparish.com` is Down and Connor (Antrim), not Mayo Ballycastle.

Today’s live matrix: `clogher`, `cork_and_ross`, `derry`, `down_and_connor`, `raphoe`. **Achonry** onboarding started 27/09/2026 (folder `achonry`, stem `achonry_diocese`) — not live on the public site until first harvest writes `docs/dioceses/achonry/`. Official Achonry cards: https://achonrydiocese.org/parishes/ (23). Joint Achonry+Elphin A–Z: https://achonryelphin.ie/find-your-parish/ — Elphin is a separate diocese letter, do not mix into Achonry evidence. Frank named **Cork** (17/09/2026) — that is **Cork and Ross**, not Cloyne. Harvest `--diocese` uses the **evidence stem**, not the folder name: `achonry_diocese`, `ardagh_diocese`, `armagh_diocese`, `clogher_diocese`, `derry_diocese`, `raphoe_diocese`, `down_and_connor`, `cork_and_ross`.

### 1. Parish list

1. Write the official directory URL (Expand all / parish-details). Keep Irish names. Skip schools. Facebook is a clickable link only.
2. Create `parishes/recipes/<folder>/` — lowercase, underscores, same style as `down_and_connor`.
3. Create the evidence file `parishes/<stem>_bulletin_urls.txt` (copy the Clogher header style). Every parish harvest should see needs a `# --- Name ---` block with `# key:`, `# page:`, then the URL.
4. Create `parishes/<stem>_contacts.json` (or `parishes/down_and_connor_contacts.json` — match today’s four). Each key: `display_name`, `website`, `facebook`.
5. A recipe with no evidence row is invisible (`NO_EVIDENCE_ERROR`). Do not add recipes you did not list.

### 2. Keys and names

- `parish_key` = filename stem, lowercase, no spaces.
- `parish_key` must not equal the folder name (`clogher` parish → `clogherparish`).
- `display_name` is the human name. Keep Gaeilge as Gaeilge.
- Recipe `"diocese"` is the **folder** name (`clogher`), not `clogher_diocese`.

### 3. Wire the diocese (same day, before first harvest)

Add the new stem/folder in **all** of these, copying an existing diocese:

- `parishes/dioceses.json`
- `.github/workflows/harvest.yml` — workflow_dispatch list **and** the S1 matrix
- `harvester/parish_status.py` — `_DIOCESE_LABELS` (stem) and `_RECIPE_FOLDER_DIOCESE` (folder)
- `ocr/generate_bulletin_pages.py` — `CONTACTS_PATH_BY_DIOCESE` (and `_FALLBACK_DIOCESES` only if `dioceses.json` is not enough)

Do **not** add the diocese to `LIVE_DIOCESES` / `OCR_DIOCESE_KEYS` / `EVIDENCE_DIOCESE_KEYS` in `harvester/site_builder.py` until a harvest has written `docs/dioceses/<key>/`. The public page stays a placeholder until then.

`site_patterns.json` — seed a pattern only after a real trick works on this diocese. Copy an existing pattern. Do not invent one.

### 4. First harvest (not on this PC)

```
python main.py --diocese <stem> --dry-run
```

Use GitHub Actions (`workflow_dispatch`, that stem). Do not run a full harvest or download mega PDFs on the 16GB laptop.

`--dry-run` fetches only. It does not move files or stitch the mega PDF.

### 5. Expected `parish_status.json` shape

Each new key must appear under `parishes` with at least:

- `display_name`, `diocese` (the label, e.g. `Clogher Diocese`)
- `category` / `outcome`: `ok` | `stale` | `failed` | `html_only` | `disabled` | `skipped`
- `bulletin_date` as ISO; `bulletin_date_uk` as DD/MM/YYYY
- `actionable` true only when Problems should show the row
- `last_tested_at` set when harvest ran

`summary.total` goes up by the new parish count. `actionable_keys` is the Problems tab.

### 6. Stop / proof

- Stop after this one diocese. Do not start the other 22.
- Proof for S4: folder on `main` with **≥ 10** recipes **and** a green single-diocese harvest run ID written in `GAMEPLAN.md`.

## Proof pack (every new parish)

Source page · found URL · HTTP · file type · date · files changed · tests run.
