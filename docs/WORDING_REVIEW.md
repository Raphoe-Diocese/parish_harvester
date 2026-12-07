# Wording review (advice only) - 07/12/2026

Other wording on the live site that is unclear, misleading or jargon. Nothing here has been changed. Most important first. "Now" is the text as read on the live pages (home page text also checked against the generator, because the cached live copy was older).

Rules used: plain words, short, calm; no "OCR", "stitch", "harvest", "recipe", "scraper"; dates DD/MM/YYYY; "text version" for OCR.

## A. Misleading (readers may act on a wrong idea)

1. **Home page, card status line.** Now: "Bulletins ready @ 16:00" then "10/24 available", with a red or yellow dot. Problem: the time and count run together, the dot colour is unexplained, "@" and "available" mean nothing to a reader, and the count looks like a failure score. Suggest: "10 of 24 parish newsletters this week" (no dot, no time).
2. **Home page card.** Now: "Updated 08/11/2026" on every card (cached copy). If a card date is older than the latest Sunday it looks abandoned; if it is a build date it is not the newsletter date. Suggest: "Newsletters for Sunday 06/12/2026".
3. **Home page intro.** Now: "Parish Press is an ongoing project in experimental mode. Coverage may vary as we improve the service; missing bulletins are linked at the bottom of each diocesan page." The "linked at the bottom" part is no longer true (the groups are now near the top of each diocese page). Suggest: "Some parishes do not put their newsletter online. Each diocese page says which ones, and where to find them."
4. **Home page intro.** Now: "Searchable text is produced automatically from each week's PDFs and may be incomplete". Suggest: "The text version is made automatically from the PDF and may have mistakes. Please check Mass times and names in the PDF."
5. **Diocese page.** Now: "This page is unfinished. We will make small improvements over the weeks and months." Sounds like a broken site. Suggest: delete, or "We add more parishes every week."
6. **Diocese page count.** Now: "22 of 26 parish newsletters were found." "Found" sounds like a search that sometimes fails. Suggest: "22 of 26 parishes have a newsletter here this week."
7. **Diocese and home page "Live dioceses".** Now: heading "Live dioceses" and a collapsed "coming soon" list. "Live" is internal. Suggest: "Dioceses on Parish Press" and "More dioceses soon".
8. **Parish page, stale case.** Now: "Latest bulletin we have for X: DD/MM/YYYY (not this Sunday DD/MM/YYYY)". Good idea, wordy. Suggest: "This is X's newsletter from DD/MM/YYYY. This Sunday's is not online yet."
9. **Parish page with no newsletter (e.g. /parishes/raphoe/burt.html).** Was: "This week's newsletter isn't online yet" / "We don't receive the Burt, Inch and Fahan parish newsletter yet" - "yet" promises a newsletter that may never come, and "we don't receive" suggests parishes send it to us. Now changed in this job to "No newsletter here this week" with a calmer line. Check the live wording after the next deploy.
10. **Parish page, "Download PDF" on a parish that has no PDF of its own.** The button gives the whole diocese PDF. Suggest: hide the button or label it "Download the whole diocese PDF".
11. **Parish office box.** Now: "it will appear on this page every Sunday, free of charge." "Free of charge" invites the question "why would it cost?". Suggest: "and it will appear on this page every week."
12. **Christmas pages.** Now: "As printed in each parish's newsletter (click the parish to check it). Times can change." Good. Add the date of the newsletter next to each parish so readers know how old a time is.

## B. Jargon on the page

13. **Diocese and parish page.** Now: "Tap to go to plain text bulletin". Changed in this job to "Tap to read the text version"; keep "text version" everywhere.
14. **Parish page.** Now: "Bulletin - OCR Extracted Plain Text". Changed in this job to "Text version".
15. **Parish page.** Now: "Open text in new tab". Suggest: "Open the text on its own page".
16. **Parish and diocese page.** Now: "Open PDF" and "Download" side by side in the PDF box, with "Download PDF"/"Download all (PDF)" at the top. Three download buttons. Suggest one "Download (PDF)" and drop the second.
17. **PDF box.** Now: "Loading PDF... This file can take a few moments to open." and "says 'PDF fully loaded' when it is ready". Suggest: "Opening the PDF. On a phone this can take a moment."
18. **Page name.** "Bulletin" and "newsletter" are both used for the same thing (title "Annagry Parish Newsletter", headline "Annagry Parish Bulletin", home page "Weekly parish bulletins"). Pick one. Suggest "newsletter" everywhere readers see it.
19. **Home page top bar.** Now: "Parish Press - Irish Catholic Bulletins" and "Weekly parish bulletins, free to read." Suggest: "Parish Press - parish newsletters from across Ireland".
20. **Home page card buttons.** Now: "Open bulletin", "Mega PDF", "Text". Changed in this job to "Open newsletters", "Download all (PDF)", "Text". Consider "Text version".
21. **Carousel slogans.** Now: "Works on any phone, tablet or computer." and "The mother church of Clogher." sit on the Derry and Clogher slides as if they were about the picture. Suggest one line per slide about the diocese's newsletters.
22. **Newsletter archive page** (/bulletins/). Was "OCR Bulletin Archive" / "Newest generated bulletin viewer pages appear first". Changed in this job to "Newsletter archive". Check the old "Back to dashboard" link text: suggest "Back to home".
23. **Search box.** Was "Search OCR text". Changed in this job to "Search the text".

## C. Unclear instructions

24. **/email/ page, before the script runs.** Now: "One moment..." / "Checking your link." If the browser blocks scripts the reader sees only that. Add a no-script line: "This page needs JavaScript. Open the link in your usual browser."
25. **/email/ page, no link.** Now: "This page is opened from the links in our emails. You can sign up on your diocese page." Good; add a link to the home page.
26. **/email/ expired link.** Now: "This link is not valid or has already been used." Suggest: "This link has been used already or has expired. If you wanted to confirm, sign up again on your diocese page."
27. **/email/ error.** Now: "We could not reach Parish Press just now. Please open the link from your email again in a few minutes." Good.
28. **/email/ confirmed.** Now: "From next Sunday you will receive one short email each week". Say the time ("on Sunday evening") like the sign-up box does.
29. **Sign-up box.** Now: "We will send you a link to confirm first." Add "Check your junk folder if it does not arrive."
30. **/upload/ page, no link.** Now: "This page needs your parish's own private upload link." Add who to ask: "Do not have one? Email bulletins@parishpress.ie."
31. **/upload/ page.** Now: "Your newsletter appears on Parish Press within about an hour." Check this is true after a Sunday-night upload; if not, say "usually within a few hours".
32. **/upload/ page.** Now: "Photos are put together into one PDF" and "Several PDFs are joined into one." Fine; add "Word documents are shown as a PDF."
33. **/upload/ page.** Now: "Publish newsletter" button. A parish worker may fear it is public at once. Suggest: "Send newsletter".
34. **Christmas page.** Now: "Most parishes print their Christmas timetable in mid-December." Say which date the page was last updated.
35. **Christmas page.** Parish rows that say nothing yet: say "Not in the newsletter yet" so readers do not think the parish has no Mass.

## D. Small things

36. **Footer.** "GitHub" and "Donate" with no explanation. Suggest: "Source code (GitHub)" or remove "GitHub" from the reader footer; "Donate" should say where it goes.
37. **Parish pages.** "Photo credits" is repeated at the foot; fine, but the hero credit is tiny (0.72rem). Keep legal text readable.
38. **Email footer line** "Parish Press - Falcarragh, County Donegal, F92 A4Y6" appears alone under the spinner on /email/. Fine for the law; consider adding "Parish Press is run by ... " so readers know who runs it.
39. **/upload/ robots.** The upload page is blocked from search engines (good). Make sure the home page does not link to it.
40. **Dates.** Check every page uses DD/MM/YYYY, not "29 June" or 2026-12-06 (the page title and meta line do; the early cards on the home page showed "Updated 08/11/2026" which is fine).
