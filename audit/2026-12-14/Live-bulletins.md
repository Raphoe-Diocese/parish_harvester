# Live parish checks on 14/12/2026

Harvest for 13/12/2026. Compared with ef94ae1. This is a sample selected by the repository checker. No live changes were made.

## What needs action

Four unusable copies and one old issue are listed below. The proposed staging repair matches the exact public PDF and the 13/12 harvest. The combined book must also match every rendered page before removal. A replacement PDF, another Sunday or a rebuilt file with different bytes needs fresh checking. This is temporary containment. The selection of archive lists, partial HTML captures, devotional images and event posters still needs a permanent fix.

In a local copy of docs the five ranges were removed, eight pages in total. The new page counts matched the last indexed page in Derry (103), Dublin (145), Meath (48), Ossory (23) and Down and Connor (94). Randalstown stayed available under 06/12/2026. All four fallback websites returned HTTP 200. Christmas validation returned zero errors and 146 warnings, including 143 carried-over issue warnings. The local copy lacks the Release restoration. Recheck the finished site including text, events, Christmas, direct files and jump links after deployment.

## Reader suggestions and scrolling

[Draft 726](https://github.com/Raphoe-Diocese/parish_harvester/pull/726) is disabled. A private destination and a successful anonymous submission through to the correct parish and issue are outstanding. Test a report from a collection and a proposed public source. No automatic changes from reader input.

The live Raphoe and Dublin viewers accepted a request for the first 1,024 bytes (HTTP 206). Chromium replay at 390 × 844 with captured files showed Raphoe fetching all 16,935,644 bytes before drawing the first few of 33 pages. Dublin (41,660,065 bytes, 146 pages) used ranges but requested many before scrolling. This tests request behaviour, not live speed. Trial a small initial batch with adjacent pages loaded on scroll and preserve parish jumps and full download. Measure bytes to first page on a phone before rollout.

## 73 identity warnings

All reader pages returned 200. Five were already held. The 68 openable linked PDFs matched repository bytes. For those, the recorded source was fetched without the synthetic bulletin_date. 31 downloads matched the original harvest receipt. Equality with that receipt cannot prove publisher authority, parish or printed date. A conversion can also change the bytes. The 63 open copies outside the five findings remain unconfirmed. Verify masthead and issue independently. Never infer the Sunday from a generated label.

Reader | Recorded source and response | Finding | Public PDF SHA-256
---|---|---|---
[ardagh/edgeworthstown](https://www.parishpress.ie/parishes/ardagh/edgeworthstown.html) | [200 application/pdf](https://edgeworthstownparish.ie/wp-content/uploads/2026/12/sunday-newsletter-13-12-2026-edgeworthstown_compressed.pdf) receipt match | Review needed | [`673ece9caeb04628a7a5d2abbf9d91bf2655985cd5c6a8efe64c25c8ee702092`](https://www.parishpress.ie/parishes/ardagh/edgeworthstown.pdf)
[ardagh/newtowncashel](https://www.parishpress.ie/parishes/ardagh/newtowncashel.html) | [200 image/webp](https://images.squarespace-cdn.com/content/v1/69c01534a155cc487bfc777e/fa3c4ad5-1ed1-4ae7-b872-41631932f1b6/Newsletter_20261213.png) | Review needed | [`748e0352f6e491c728f29864c541743e053b8b84e5cbcf8968bd804268069cdf`](https://www.parishpress.ie/parishes/ardagh/newtowncashel.pdf)
[ardagh/rathowen](https://www.parishpress.ie/parishes/ardagh/rathowen.html) | [200 application/pdf](https://edgeworthstownparish.ie/wp-content/uploads/2026/12/sunday-newsletter-13-12-2026-rathowenstreete_compressed.pdf) receipt match | Review needed | [`fcb6f87d1ddd320b10082427f7056f7ac230dd223e7340e6aced9c296f03edfc`](https://www.parishpress.ie/parishes/ardagh/rathowen.pdf)
[armagh/haggardstownandblackrock](https://www.parishpress.ie/parishes/armagh/haggardstownandblackrock.html) | [200 application/pdf](https://www.hbp.ie/wp-content/uploads/2026/12/Parish-Bulletin-Sun-13th-Dec-2026.pdf) | Review needed | [`4c8a2b72d4feea44a8367de81629ee63142f1fafb3796a28698bcef9ed5683ce`](https://www.parishpress.ie/parishes/armagh/haggardstownandblackrock.pdf)
[armagh/monasterboice](https://www.parishpress.ie/parishes/armagh/monasterboice.html) | [200 application/pdf](https://vkuedrqdpixdzlnpskzl.supabase.co/storage/v1/object/public/parish-media/bulletins/2026-12-13-Bulletin%20__Third%20Sunday%20Of%20Advent%20__%20-%20___(Gaudete%20Sunday)___%2013th%20December%202026.pdf) receipt match | Review needed | [`09a06d696d45826dd01ec72bb86ecf96e396bc417dc4d0f0c7b6ef6253d1be2c`](https://www.parishpress.ie/parishes/armagh/monasterboice.pdf)
[armagh/termonfechin](https://www.parishpress.ie/parishes/armagh/termonfechin.html) | [200 application/pdf](https://termonfechinparish.ie/wp-content/uploads/2026/12/Bulletin-__Third-Sunday-Of-Advent-__-___Gaudete-Sunday___-13th-December-2026.pdf) receipt match | Review needed | [`f0ce614f8d268f9e0aa349e0161effc24677311a48a386e9ab5a3b101a6f39a4`](https://www.parishpress.ie/parishes/armagh/termonfechin.pdf)
[armagh/termonmaguirc](https://www.parishpress.ie/parishes/armagh/termonmaguirc.html) | [200 application/pdf](https://www.termonmaguircparish.com/wp-content/uploads/2026/12/Third-Sunday-of-Advent-13-Dec-2026.pdf) receipt match | Review needed | [`c683f9111bb8de22df0c68841ab243880dcf7395b1c31a90cadf7164f5356a1d`](https://www.parishpress.ie/parishes/armagh/termonmaguirc.pdf)
[cashel_and_emly/holycrossballycahill](https://www.parishpress.ie/parishes/cashel_and_emly/holycrossballycahill.html) | [200 image/jpeg](http://www.holycrossballycahill.com/news/wp-content/uploads/2026/12/Parish-Newsletter-13th-December-2026-scaled.jpg) | Review needed | [`5d02ebe7dbafcff5a0a9194b68b5e732f53bf976f4836a62e16bceb14d1edcfd`](https://www.parishpress.ie/parishes/cashel_and_emly/holycrossballycahill.pdf)
[clogher/dromore](https://www.parishpress.ie/parishes/clogher/dromore.html) | — | Held | 404
[clogher/fintona](https://www.parishpress.ie/parishes/clogher/fintona.html) | [200 image/jpeg](https://fintonaparish.com/wp-content/uploads/2026/01/Sunday-13th-December-2026-1-1-1024x724.jpg) | Review needed | [`eb38d7d4d3f413ab457121de8c2d8f4c90d06f81c50e1b57737df998f67e9df2`](https://www.parishpress.ie/parishes/clogher/fintona.pdf)
[clonfert/taughmaconnell](https://www.parishpress.ie/parishes/clonfert/taughmaconnell.html) | [200 application/pdf](https://clonfertgalway.ie/wp-content/uploads/2021/01/Taughmaconnell-13th-December.pdf) receipt match | Review needed | [`e8cd2b8cbf13c7ac29cf5745bcb6d51832842d5a91e1889a3488f977f0c6c5a7`](https://www.parishpress.ie/parishes/clonfert/taughmaconnell.pdf)
[derry/cappaghparish](https://www.parishpress.ie/parishes/derry/cappaghparish.html) | [200 application/pdf](https://cappaghparish.com/b/28) receipt match | Review needed | [`3de05a71a2312bd917651c823da259f53e7035c80f1dab2acfdb33aed08cf471`](https://www.parishpress.ie/parishes/derry/cappaghparish.pdf)
[derry/iskaheenparish](https://www.parishpress.ie/parishes/derry/iskaheenparish.html) | [200 image/jpeg](https://www.iskaheenparish.com/images/b2a7dcb9-4e52-4d50-8b80-52736ef83463.jpg) | Review needed | [`3c14fd07054e642bedb04e681a107597450573b1b69afd64d040339987810f69`](https://www.parishpress.ie/parishes/derry/iskaheenparish.pdf)
[derry/staroftheseacatholic](https://www.parishpress.ie/parishes/derry/staroftheseacatholic.html) | — | Held | 404
[derry/stmarysparishcreggan](https://www.parishpress.ie/parishes/derry/stmarysparishcreggan.html) | [200 text/html](https://www.stmarysparishcreggan.com/bulletins) | Archive list through 29/11, three pages | [`b8b1470b5f33a1dbe3cf8a03e9b2eb2500bcd1e901d1a792cb62758ebc15a719`](https://www.parishpress.ie/parishes/derry/stmarysparishcreggan.pdf)
[down_and_connor/aghagallonandballinderryparish](https://www.parishpress.ie/parishes/down_and_connor/aghagallonandballinderryparish.html) | [200 application/pdf](https://www.aghagallonandballinderryparish.ie/wp-content/uploads/2026/12/13th-December-2026.pdf) receipt match | Review needed | [`784d0e050b1adde2f5141ef6cc26ef37f7811082dd0847c12f1f653410c675a0`](https://www.parishpress.ie/parishes/down_and_connor/aghagallonandballinderryparish.pdf)
[down_and_connor/holy-familyparish](https://www.parishpress.ie/parishes/down_and_connor/holy-familyparish.html) | [200 image/jpeg](https://www.holy-familyparish.com/app/uploads/2026/12/Third-Sunday-of-Advent.pdf.jpg) | Review needed | [`7037911b87f1010b1c0a02b5682a6a39b141227bb8569a1b91584fa16ce4c67b`](https://www.parishpress.ie/parishes/down_and_connor/holy-familyparish.pdf)
[down_and_connor/ourladyqueenofpeacekilwee](https://www.parishpress.ie/parishes/down_and_connor/ourladyqueenofpeacekilwee.html) | [200 application/pdf](https://www.ourladyqueenofpeacekilwee.com/_files/ugd/024943_4791778ed8124bb39f870afd4aa36714.pdf) receipt match | Review needed | [`736678017d879d31643637d4afc27c30a27b942afa1b783f4a2ca1f0e286de2a`](https://www.parishpress.ie/parishes/down_and_connor/ourladyqueenofpeacekilwee.pdf)
[down_and_connor/parishofardkeen](https://www.parishpress.ie/parishes/down_and_connor/parishofardkeen.html) | [200 image/jpeg](https://parishofardkeen.co.uk/wp-content/uploads/2026/12/13th-December-Bulletin.jpg) | Review needed | [`7c977096a2bb0a6014f142810b1e5d717817c1c5c8d9735565747b566aedd2e8`](https://www.parishpress.ie/parishes/down_and_connor/parishofardkeen.pdf)
[down_and_connor/parishofmaghera](https://www.parishpress.ie/parishes/down_and_connor/parishofmaghera.html) | [200 image/jpeg](https://static.wixstatic.com/media/596648_80c55309952f4fa9998a5cd90a005efb~mv2.jpg/v1/fill/w_423,h_600,al_c,q_80,usm_0.66_1.00_0.01,enc_avif,quality_auto/935065800_1636394165193767_5699252392004153774_n.jpg) | Review needed | [`5ed450b205cee2c80400daed86ed3cd8aea2f7ef6583e05c2e8888ca8ae5d754`](https://www.parishpress.ie/parishes/down_and_connor/parishofmaghera.pdf)
[down_and_connor/st-patricks-loughguile](https://www.parishpress.ie/parishes/down_and_connor/st-patricks-loughguile.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/317/NewsLetter/adc4b25d-e2ab-4c2f-b3f0-dee7a115de1c.pdf) receipt match | Review needed | [`30aa25e51f308b784ded277a43210a5c6329d6766124f5531ab166381f9c50a6`](https://www.parishpress.ie/parishes/down_and_connor/st-patricks-loughguile.pdf)
[down_and_connor/stgerardsparish](https://www.parishpress.ie/parishes/down_and_connor/stgerardsparish.html) | [202 text/html](https://stgerardsparish.org/sunday-message-13th-dec-2026/) | Review needed | [`3324e030c1ae47fb2b995b9fff4aea95e4524f7f2bdb0bf9ae891dcfd890d9f1`](https://www.parishpress.ie/parishes/down_and_connor/stgerardsparish.pdf)
[down_and_connor/stmacnissirandalstown](https://www.parishpress.ie/parishes/down_and_connor/stmacnissirandalstown.html) | [200 application/pdf](https://www.stmacnissirandalstown.com/_files/ugd/60a4f5_9c99dd4f17e04bb8997f83178b6d844d.pdf) receipt match | Printed 5–6 December. Keep as older | [`2900665f8e73bd3fd55d7f30e7daf37f964de3370278853d7cde7c19371c72f9`](https://www.parishpress.ie/parishes/down_and_connor/stmacnissirandalstown.pdf)
[down_and_connor/stteresasparish](https://www.parishpress.ie/parishes/down_and_connor/stteresasparish.html) | [200 text/html](https://stteresasparish.church/2026/12/11/the-st-teresas-parish-bulletin-for-sunday-13th-december-2026-third-sunday-of-advent/) | Review needed | [`94458c0836006ed810ea44de09fef7fc96a71e7944bf2667e6f8e08e600b4e20`](https://www.parishpress.ie/parishes/down_and_connor/stteresasparish.pdf)
[dromore/clonduff](https://www.parishpress.ie/parishes/dromore/clonduff.html) | [200 application/pdf](https://clonduffparish.com/app/uploads/2026/12/Sunday-13th-December-2026.pdf) receipt match | Review needed | [`d72ba53641b9014e3ed120fe359111357a25259e578723f735abaa2df233a36b`](https://www.parishpress.ie/parishes/dromore/clonduff.pdf)
[dromore/drumgath](https://www.parishpress.ie/parishes/dromore/drumgath.html) | [200 image/png](https://cdn.prod.website-files.com/611a3c259f744676accd2be9/6b1b01fecf4cbd37ca554bfc_2026-12-13%203rd%20Sunday%20of%20Advent%20Cycle%20B.png) | Review needed | [`e999f2ef1fb2d64108076bf81f56404c6851a5567659d847a657ab655e73d897`](https://www.parishpress.ie/parishes/dromore/drumgath.pdf)
[dromore/seapatrick](https://www.parishpress.ie/parishes/dromore/seapatrick.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/615/NewsLetter/8ffa0e35-8207-4319-9604-bce6c1cfee66.pdf) receipt match | Review needed | [`00a7eb79f3bc9905ad98b6aa22f7db06d77ad916377062787082dc45478ddc8d`](https://www.parishpress.ie/parishes/dromore/seapatrick.pdf)
[dublin/ardlea](https://www.parishpress.ie/parishes/dublin/ardlea.html) | [200 image/jpeg](https://johnvianneydublin.com/resources/13%20Dec%202026%2C%20page%20two.jpg) | Review needed | [`7c7bb22408116fde2f199a55532790c16a036742a2d4d5908bc90c4e899061b8`](https://www.parishpress.ie/parishes/dublin/ardlea.pdf)
[dublin/ballyboden](https://www.parishpress.ie/parishes/dublin/ballyboden.html) | [200 image/jpeg](https://www.ballybodenparish.ie//images/gonewsletter/Newsletter December 13th 2026.jpg) | Review needed | [`fe0b89ddd7cfaefd79b5f4d884e0f951485707df3e6b5b8b8e86e5224b34e55d`](https://www.parishpress.ie/parishes/dublin/ballyboden.pdf)
[dublin/ballyfermotassumption](https://www.parishpress.ie/parishes/dublin/ballyfermotassumption.html) | [202 text/html](https://assumptionballyfermot.ie/assets/uploads/files/sunday-message-13-dec-2026-3rd-sunday-of-advent-a4-double.pdf) | Review needed | [`dc8a53fe5e0ca55e4391d493851d385d988dd6079233ca30451c4c2467be0aa2`](https://www.parishpress.ie/parishes/dublin/ballyfermotassumption.pdf)
[dublin/ballymunstpappinsparish](https://www.parishpress.ie/parishes/dublin/ballymunstpappinsparish.html) | [200 text/html](https://www.stpappinsparish.net/post/3rd-sunday-of-advent-~-13th-december-2026) | Review needed | [`234c0753f8f90aab3159483d8a7e34e08a83e705609fd83c66c56465ae0737ad`](https://www.parishpress.ie/parishes/dublin/ballymunstpappinsparish.pdf)
[dublin/ballyroan](https://www.parishpress.ie/parishes/dublin/ballyroan.html) | [200 application/pdf](https://ballyroanparish.ie/wp-content/uploads/2026/12/Weekend-12th-13th-December-2026.pdf) receipt match | Review needed | [`dca2bc9312f618608d41bae7adfb168ebfe2be88847dfd7943f8a658d9570c99`](https://www.parishpress.ie/parishes/dublin/ballyroan.pdf)
[dublin/cityquay](https://www.parishpress.ie/parishes/dublin/cityquay.html) | [200 text/html](https://cityquayparish.com/newsletter/newsletter-3rd-sunday-of-advent) | Heading and candle only. Publisher page has Share the Light reflection | [`68d5c7865ad4b10d89acedded9bcf6f156f4f0761b01e52618dc7316c16ef608`](https://www.parishpress.ie/parishes/dublin/cityquay.pdf)
[dublin/confey](https://www.parishpress.ie/parishes/dublin/confey.html) | [200 image/jpeg](https://www.confeyparish.ie/wp-content/uploads/2026/12/2026-12-13_P1-3rd-Sun-Advent_YrB-1024x1448.jpg) | Review needed | [`3868fa5be13ebf35f3f4e47e64ee6c45e9d85c03fe2fd99289ed1832bf5a2da5`](https://www.parishpress.ie/parishes/dublin/confey.pdf)
[dublin/donnycarney](https://www.parishpress.ie/parishes/dublin/donnycarney.html) | [403 text/html](https://donnycarneyparish.ie/wp-content/uploads/2026/12/Newsletter-online-13.12.2026pub.pdf) | Review needed | [`6e021c64c90620fa3491a07f6b9cb2458d0af1baf7965e3f485a0e7dd7f0cee4`](https://www.parishpress.ie/parishes/dublin/donnycarney.pdf)
[dublin/dundrum](https://www.parishpress.ie/parishes/dublin/dundrum.html) | [200 text/html](https://www.dundrumparish.com/parish-newsletter-dec-13th-2026/) | Review needed | [`6504aeaa4a43cca2f7b375e8a94d8e1bf47ebf913f4439f3fb325a68ecd76d79`](https://www.parishpress.ie/parishes/dublin/dundrum.pdf)
[dublin/firhouse](https://www.parishpress.ie/parishes/dublin/firhouse.html) | [200 application/pdf](https://www.firhouseparish.ie/wp-content/uploads/2026/12/2026-12-13-Weekly-Notice.pdf) receipt match | Review needed | [`e3f68b16b96d13706ef0df0559ead31007e88edd7d5a1d1d78780b40ea568fa0`](https://www.parishpress.ie/parishes/dublin/firhouse.pdf)
[dublin/marleygrange](https://www.parishpress.ie/parishes/dublin/marleygrange.html) | [200 application/pdf](https://www.marleygrangeparish.ie/wp-content/uploads/newsletters/2026/12/Third-Sunday-in-Advent-13th-December.pdf) receipt match | Review needed | [`3d3d705e210bb8151b4e7aad0023f9d0d121de43c461e419df24c0cfda44f4d2`](https://www.parishpress.ie/parishes/dublin/marleygrange.pdf)
[dublin/meadowbrook](https://www.parishpress.ie/parishes/dublin/meadowbrook.html) | [200 image/png](https://www.meadowbrookparish.ie/uploads/1/9/4/9/19493503/13-12-26_orig.png) | Review needed | [`e78cd2febb39bf45e3a7188e6a1d9cf1f74760da85cc8471c86075f3c378707e`](https://www.parishpress.ie/parishes/dublin/meadowbrook.pdf)
[dublin/rathdrum](https://www.parishpress.ie/parishes/dublin/rathdrum.html) | [200 image/jpeg](https://rathdrumparish.ie/wp-content/uploads/Newsletter-Sunday-13-December-2026-Page-2.jpg) | Review needed | [`f2470eb0ed068dc27491bbab3df9123ad07ddf4f234bb35579a5ab17b631deb6`](https://www.parishpress.ie/parishes/dublin/rathdrum.pdf)
[dublin/shankill](https://www.parishpress.ie/parishes/dublin/shankill.html) | [200 image/jpeg](https://www.stannesparishshankill.com/images/stories/december 13th 2026 newsletter p1.jpg) | Review needed | [`23a51377f5eeb1602c65dc7d8159c87f79a14ea583c5b7461dd361fde3ebcad2`](https://www.parishpress.ie/parishes/dublin/shankill.pdf)
[dublin/sutton](https://www.parishpress.ie/parishes/dublin/sutton.html) | — | Held | 404
[elphin/maugherow](https://www.parishpress.ie/parishes/elphin/maugherow.html) | [200 image/png](https://drumcliffmaugherow.ie/wp-content/uploads/2026/12/M-3rd-Sunday-of-Advent-13th-Dec-2026_1.png) | Review needed | [`e955b9007792d7e0d66c97ed0cbb79c076e7f781100f0db394c090263480c367`](https://www.parishpress.ie/parishes/elphin/maugherow.pdf)
[ferns/bree](https://www.parishpress.ie/parishes/ferns/bree.html) | [202 text/html](https://www.bree.ie/wp-content/uploads/2026/12/Newsletter-3750-Dec-12th-13th_page-0001.jpg) | Review needed | [`8e4df7eb94d71d3bf81a84e76efb167f428aee0dc36e5395ffb6994b043e5513`](https://www.parishpress.ie/parishes/ferns/bree.pdf)
[ferns/clonard](https://www.parishpress.ie/parishes/ferns/clonard.html) | [200 image/jpeg](https://clonardparish.ie/wp-content/uploads/2026/12/SKM_C550i26121112391-scaled.jpg) | Review needed | [`bbe602c82c12bca779cc3ab1899d3b5ebef3dbfc78c8724868dc85ab473f8907`](https://www.parishpress.ie/parishes/ferns/clonard.pdf)
[ferns/gorey](https://www.parishpress.ie/parishes/ferns/gorey.html) | [200 image/jpeg](https://www.stmichaelsgorey.ie/images/Newsletter_131226.jpg) | Review needed | [`55c23f31c59bdb40277422c1e3c35c26e7bffe6e1df69565e524a392a630c785`](https://www.parishpress.ie/parishes/ferns/gorey.pdf)
[ferns/horeswood](https://www.parishpress.ie/parishes/ferns/horeswood.html) | [202 text/html](http://horeswoodparish.ie/wp-content/uploads/2026/12/Third-Sunday-of-Advent-2026-page-001-scaled.jpg) | Review needed | [`d148fe99e86b57ba48afefc74d7306396cdf9337343525538c77c95b0e0f4485`](https://www.parishpress.ie/parishes/ferns/horeswood.pdf)
[ferns/newross](https://www.parishpress.ie/parishes/ferns/newross.html) | [200 application/pdf](https://newrossparish.ie/wp-content/uploads/2026/12/Newsletter-Sunday-13th-December-2026.pdf) receipt match | Review needed | [`dbfaee807954d93662b023c569a87f1cad9ec1e91e9573eeb3c6487c3b5fdefe`](https://www.parishpress.ie/parishes/ferns/newross.pdf)
[ferns/wexford](https://www.parishpress.ie/parishes/ferns/wexford.html) | [202 text/html](https://wexfordparish.com/wp-content/uploads/2026/12/Sunday-December-13th-2-scaled.jpg) | Review needed | [`b10a7cccbd98ffd9f25699fdca8dc03dda4e35ca21e0c7b2fb7fd3c143aa8820`](https://www.parishpress.ie/parishes/ferns/wexford.pdf)
[galway/claregalway](https://www.parishpress.ie/parishes/galway/claregalway.html) | [502 text/plain](https://claregalwayparish.ie/wp-content/uploads/2026/12/Newsletter-13th-December-26-page-001.jpg) | Review needed | [`3c564a78d04f8f15609731859e4991a7cb3ddb6e72a1eb476c18b4fe70a3107c`](https://www.parishpress.ie/parishes/galway/claregalway.pdf)
[galway/kinvara](https://www.parishpress.ie/parishes/galway/kinvara.html) | [200 image/jpeg](https://ballinderreenandkinvaraparishes.ie/wp/wp-content/uploads/2026/12/Newsletter-2026-12-13-page-1.jpg) | Review needed | [`7d84e78db45afaa444a125cd882524a1ac45d14d0687083b579e1118fb51097e`](https://www.parishpress.ie/parishes/galway/kinvara.pdf)
[galway/stjosephgalway](https://www.parishpress.ie/parishes/galway/stjosephgalway.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/342/NewsLetter/8646b4eb-49f3-48b3-921b-f7f08ae474a1.pdf) receipt match | Review needed | [`735be6e3e2600c53741b5c2d56045c9edaf64d827a6b932e2efc78662ed5e071`](https://www.parishpress.ie/parishes/galway/stjosephgalway.pdf)
[kildare_and_leighlin/edenderry](https://www.parishpress.ie/parishes/kildare_and_leighlin/edenderry.html) | — | Held | 404
[kildare_and_leighlin/graiguecullenkilleshin](https://www.parishpress.ie/parishes/kildare_and_leighlin/graiguecullenkilleshin.html) | [200 application/pdf](https://www.graiguecullenkilleshin.com/wp-content/uploads/2026/12/13th-December-Newsletter-2026.pdf) receipt match | Review needed | [`1252c67e8bfb966712ae801752142718cd9b35392592c5b3faeddfd976a8bd7a`](https://www.parishpress.ie/parishes/kildare_and_leighlin/graiguecullenkilleshin.pdf)
[kildare_and_leighlin/killardcloughjohnstown](https://www.parishpress.ie/parishes/kildare_and_leighlin/killardcloughjohnstown.html) | [200 text/html](https://parishnewsletter.killparish.ie/13-december-2026/) | Review needed | [`8c5af6ff3a34b86e7cd6db97e3f8d3d7270c1ef27dbc39d059727510e9c0187f`](https://www.parishpress.ie/parishes/kildare_and_leighlin/killardcloughjohnstown.pdf)
[kildare_and_leighlin/monasterevin](https://www.parishpress.ie/parishes/kildare_and_leighlin/monasterevin.html) | [200 application/pdf](https://www.monasterevinparish.ie/current-newsletter/) receipt match | Review needed | [`5489f5e559c86220eb5d46e6887a3626ca9c55c50382a3cfc7f4ce2a46109446`](https://www.parishpress.ie/parishes/kildare_and_leighlin/monasterevin.pdf)
[kildare_and_leighlin/portarlington](https://www.parishpress.ie/parishes/kildare_and_leighlin/portarlington.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/354/NewsLetter/e63775e0-96d2-4335-bdc2-aaa7aeda0dbc.pdf) receipt match | Review needed | [`f6ff39404aacd239d37a5abe91881606a1eab61b33689ebdd76318114903d53e`](https://www.parishpress.ie/parishes/kildare_and_leighlin/portarlington.pdf)
[kildare_and_leighlin/portlaoise](https://www.parishpress.ie/parishes/kildare_and_leighlin/portlaoise.html) | [200 application/pdf](https://www.portlaoiseparish.ie/wp-content/uploads/newsletters/2026/12/Dec-13th-online-.pdf) receipt match | Review needed | [`dfa7c650b4b2c874a75144c863ed95a34adecc4da1ae68a4efa14a1a1a2cdef0`](https://www.parishpress.ie/parishes/kildare_and_leighlin/portlaoise.pdf)
[killaloe/ennis](https://www.parishpress.ie/parishes/killaloe/ennis.html) | [200 application/pdf](https://www.ennisparish.com/wp-content/uploads/2026/12/13th-December.pdf) receipt match | Review needed | [`dec1068833e5973f077fcc03f42b666dfd4b868f026ab0f508dded1eb102eb1e`](https://www.parishpress.ie/parishes/killaloe/ennis.pdf)
[killaloe/roscrea](https://www.parishpress.ie/parishes/killaloe/roscrea.html) | [400 text/html](http://stcronanscluster.ie/files/E-Missalette-13th-December.jpg) | Review needed | [`a8930db730984f2696fd4c3423424e215da0f9607057a97a1b90062d55438a1b`](https://www.parishpress.ie/parishes/killaloe/roscrea.pdf)
[meath/killina](https://www.parishpress.ie/parishes/meath/killina.html) | [200 image/jpeg](https://rahanparish.ie/wp-content/uploads/2026/12/3rd-sunday-advent.jpeg) | Advent prayer card only | [`43acf02bac22ec4cffa143ff1a28adbac69a238f71d4cd66d7486d7b523f96aa`](https://www.parishpress.ie/parishes/meath/killina.pdf)
[ossory/durrow](https://www.parishpress.ie/parishes/ossory/durrow.html) | [200 image/jpeg](https://www.durrow.ie/wp-content/uploads/2026/12/newsletter-13-dec-2026.jpg) | Carol concert poster only | [`762834521d03e6bc03b6b5c4b85f757c657d8fa320f552a7c8025c770b5075b2`](https://www.parishpress.ie/parishes/ossory/durrow.pdf)
[ossory/mooncoin](https://www.parishpress.ie/parishes/ossory/mooncoin.html) | [200 application/pdf](https://www.mooncoinparish.ie/grapevine/Grapevine%20December%2013th%202026.pdf) receipt match | Review needed | [`b154f9f36484bbafd0d8b2624a8003df446126c5a7d94a8d1108612e0abe760c`](https://www.parishpress.ie/parishes/ossory/mooncoin.pdf)
[raphoe/annagryparish](https://www.parishpress.ie/parishes/raphoe/annagryparish.html) | [200 application/pdf](https://annagryparish.ie/wp-content/uploads/2026/12/131226.pdf) receipt match | Review needed | [`0222a048585f6fa47d6e8558e7b1e27f29144b9267259fc9707f528a5260c74a`](https://www.parishpress.ie/parishes/raphoe/annagryparish.pdf)
[raphoe/drumholm-parish](https://www.parishpress.ie/parishes/raphoe/drumholm-parish.html) | [200 application/pdf](https://www.parishpress.net/wp-content/uploads/parish-bulletins/donegal/raphoe/drumholm-parish/bulletin.pdf) receipt match | Review needed | [`8f2366d64483621ce058a3242e4c1549354a1df261a538cc0ac2e06fa2f2c840`](https://www.parishpress.ie/parishes/raphoe/drumholm-parish.pdf)
[raphoe/gort-a-choirce](https://www.parishpress.ie/parishes/raphoe/gort-a-choirce.html) | [200 application/pdf](https://www.parishpress.net/wp-content/uploads/parish-bulletins/donegal/raphoe/gort-a-choirce/bulletin.pdf?t=1771000171) receipt match | Review needed | [`043843860f690cf3416a02dcb46b6dc25d720f4ea032e894a9bf8d3ea9d6fdcd`](https://www.parishpress.ie/parishes/raphoe/gort-a-choirce.pdf)
[raphoe/holy-cross-church](https://www.parishpress.ie/parishes/raphoe/holy-cross-church.html) | — | Held | 404
[raphoe/kilbarron](https://www.parishpress.ie/parishes/raphoe/kilbarron.html) | [200 application/pdf](https://kilbarronparish.ie/bulletin/raphoe/kilbarron) receipt match | Review needed | [`df7e3bb2fd539ee5219752c7b20bcd1321b00087871c8fef5b431a27c7e9341f`](https://www.parishpress.ie/parishes/raphoe/kilbarron.pdf)
[raphoe/tawnawillyparish](https://www.parishpress.ie/parishes/raphoe/tawnawillyparish.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/171/NewsLetter/35cab4e6-6850-45e3-be04-de002caa9425.pdf) receipt match | Review needed | [`2826004a469b90576eefa97d06df7d0f09e08d816346bc7bf4d6f38f88ba9d02`](https://www.parishpress.ie/parishes/raphoe/tawnawillyparish.pdf)
[tuam/ancnocindreabhn](https://www.parishpress.ie/parishes/tuam/ancnocindreabhn.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/95/NewsLetter/af77b719-9e92-4298-8c03-36ad6c0e85df.pdf) receipt match | Review needed | [`66e79466a5a42af22e02ae1fda28b961eae43bb2b69f541895bfdbdc0514640f`](https://www.parishpress.ie/parishes/tuam/ancnocindreabhn.pdf)
[tuam/ballyhaunisannagh](https://www.parishpress.ie/parishes/tuam/ballyhaunisannagh.html) | [200 application/pdf](https://d3gxiup807zlof.cloudfront.net/live/Uploads/22/NewsLetter/93fdf853-567f-454b-9654-462e9291b7e5.pdf) receipt match | Review needed | [`0a1da1eec3d71c0bb3bbc987a8f226aba84c1a77ea7ffc90cf1d34be1b09125b`](https://www.parishpress.ie/parishes/tuam/ballyhaunisannagh.pdf)
[waterford_and_lismore/clonmelsspeterpaul](https://www.parishpress.ie/parishes/waterford_and_lismore/clonmelsspeterpaul.html) | [200 image/jpeg](https://sspeterandpaul.ie/resources/13122026%20Web.jpg) | Review needed | [`def0c92b609fc8da572a732f2a51ad22a981d4170befe10299efeb4e2be9792c`](https://www.parishpress.ie/parishes/waterford_and_lismore/clonmelsspeterpaul.pdf)
[waterford_and_lismore/tramore](https://www.parishpress.ie/parishes/waterford_and_lismore/tramore.html) | [200 image/jpeg](https://www.tramoreparish.ie/wp-content/uploads/2026/12/December-13-2026.jpg) | Review needed | [`2ec5fcda58c7d1b5149c8b9049326a71008e9bc49363389ccaaad3dedc8bb757`](https://www.parishpress.ie/parishes/waterford_and_lismore/tramore.pdf)

## 158 missing repository files

All neighbouring PDF addresses returned 404. None of these readers linked to the missing local file. 145 showed older notices and 13 showed holding pages. A separate safeguarding link within Saggart text does not count as a parish bulletin. These rows document a coverage gap, not 158 broken reader links. Links below point to the working readers.

Reader | Live state
---|---
[achonry/ballymote](https://www.parishpress.ie/parishes/achonry/ballymote.html) | older
[achonry/bohola](https://www.parishpress.ie/parishes/achonry/bohola.html) | older
[achonry/curry](https://www.parishpress.ie/parishes/achonry/curry.html) | holding
[ardagh/drumlish](https://www.parishpress.ie/parishes/ardagh/drumlish.html) | older
[ardagh/kilenummerykillery](https://www.parishpress.ie/parishes/ardagh/kilenummerykillery.html) | holding
[ardagh/mohill](https://www.parishpress.ie/parishes/ardagh/mohill.html) | older
[armagh/armaghparish](https://www.parishpress.ie/parishes/armagh/armaghparish.html) | older
[armagh/clogherhead](https://www.parishpress.ie/parishes/armagh/clogherhead.html) | older
[armagh/cullyhanna](https://www.parishpress.ie/parishes/armagh/cullyhanna.html) | older
[armagh/killeeshil](https://www.parishpress.ie/parishes/armagh/killeeshil.html) | older
[armagh/newbridge](https://www.parishpress.ie/parishes/armagh/newbridge.html) | older
[cashel_and_emly/emly](https://www.parishpress.ie/parishes/cashel_and_emly/emly.html) | older
[clogher/clontibret](https://www.parishpress.ie/parishes/clogher/clontibret.html) | older
[clogher/derrygonnelly](https://www.parishpress.ie/parishes/clogher/derrygonnelly.html) | older
[clogher/newtownbutler](https://www.parishpress.ie/parishes/clogher/newtownbutler.html) | older
[clonfert/ballymacwardgurteen](https://www.parishpress.ie/parishes/clonfert/ballymacwardgurteen.html) | older
[clonfert/cappatagle](https://www.parishpress.ie/parishes/clonfert/cappatagle.html) | older
[clonfert/clostoken](https://www.parishpress.ie/parishes/clonfert/clostoken.html) | older
[clonfert/eyrecourt](https://www.parishpress.ie/parishes/clonfert/eyrecourt.html) | older
[clonfert/kilnadeema](https://www.parishpress.ie/parishes/clonfert/kilnadeema.html) | older
[clonfert/leitrimclonfert](https://www.parishpress.ie/parishes/clonfert/leitrimclonfert.html) | older
[clonfert/portumna](https://www.parishpress.ie/parishes/clonfert/portumna.html) | older
[cloyne/ballyhea](https://www.parishpress.ie/parishes/cloyne/ballyhea.html) | older
[cloyne/carrigtwohill](https://www.parishpress.ie/parishes/cloyne/carrigtwohill.html) | older
[cloyne/newmarkettaur](https://www.parishpress.ie/parishes/cloyne/newmarkettaur.html) | older
[cloyne/youghal](https://www.parishpress.ie/parishes/cloyne/youghal.html) | older
[cork_and_ross/blackpooltheglenballyvolane](https://www.parishpress.ie/parishes/cork_and_ross/blackpooltheglenballyvolane.html) | older
[cork_and_ross/castlehavenmyross](https://www.parishpress.ie/parishes/cork_and_ross/castlehavenmyross.html) | older
[cork_and_ross/clogheenkerrypike](https://www.parishpress.ie/parishes/cork_and_ross/clogheenkerrypike.html) | older
[cork_and_ross/clontead](https://www.parishpress.ie/parishes/cork_and_ross/clontead.html) | older
[cork_and_ross/crosshaven](https://www.parishpress.ie/parishes/cork_and_ross/crosshaven.html) | older
[cork_and_ross/drimoleague](https://www.parishpress.ie/parishes/cork_and_ross/drimoleague.html) | older
[cork_and_ross/dunmanway](https://www.parishpress.ie/parishes/cork_and_ross/dunmanway.html) | older
[cork_and_ross/farranree](https://www.parishpress.ie/parishes/cork_and_ross/farranree.html) | older
[cork_and_ross/kinsale](https://www.parishpress.ie/parishes/cork_and_ross/kinsale.html) | older
[cork_and_ross/knocknaheenyhollyhill](https://www.parishpress.ie/parishes/cork_and_ross/knocknaheenyhollyhill.html) | older
[cork_and_ross/mahon](https://www.parishpress.ie/parishes/cork_and_ross/mahon.html) | older
[cork_and_ross/murraghtemplemartin](https://www.parishpress.ie/parishes/cork_and_ross/murraghtemplemartin.html) | older
[cork_and_ross/ovensfarran](https://www.parishpress.ie/parishes/cork_and_ross/ovensfarran.html) | older
[cork_and_ross/raththeislands](https://www.parishpress.ie/parishes/cork_and_ross/raththeislands.html) | older
[cork_and_ross/skibbereen](https://www.parishpress.ie/parishes/cork_and_ross/skibbereen.html) | older
[cork_and_ross/sspeterpauls](https://www.parishpress.ie/parishes/cork_and_ross/sspeterpauls.html) | older
[cork_and_ross/stjosephsmayfield](https://www.parishpress.ie/parishes/cork_and_ross/stjosephsmayfield.html) | older
[cork_and_ross/thecathedral](https://www.parishpress.ie/parishes/cork_and_ross/thecathedral.html) | older
[cork_and_ross/uibhlaoire](https://www.parishpress.ie/parishes/cork_and_ross/uibhlaoire.html) | older
[down_and_connor/derriaghycatholicparish](https://www.parishpress.ie/parishes/down_and_connor/derriaghycatholicparish.html) | older
[down_and_connor/dundrum-and-tyrella-parish-dundrum](https://www.parishpress.ie/parishes/down_and_connor/dundrum-and-tyrella-parish-dundrum.html) | older
[down_and_connor/sacredheartparishbelfast](https://www.parishpress.ie/parishes/down_and_connor/sacredheartparishbelfast.html) | older
[down_and_connor/saintanthony](https://www.parishpress.ie/parishes/down_and_connor/saintanthony.html) | older
[down_and_connor/st-colmcilles](https://www.parishpress.ie/parishes/down_and_connor/st-colmcilles.html) | holding
[down_and_connor/stmarysportglenone](https://www.parishpress.ie/parishes/down_and_connor/stmarysportglenone.html) | older
[down_and_connor/stpatricksbelfast](https://www.parishpress.ie/parishes/down_and_connor/stpatricksbelfast.html) | older
[dromore/donaghmore](https://www.parishpress.ie/parishes/dromore/donaghmore.html) | older
[dromore/tullylish](https://www.parishpress.ie/parishes/dromore/tullylish.html) | older
[dublin/baldoyle](https://www.parishpress.ie/parishes/dublin/baldoyle.html) | older
[dublin/ballygall](https://www.parishpress.ie/parishes/dublin/ballygall.html) | older
[dublin/ballymunroad](https://www.parishpress.ie/parishes/dublin/ballymunroad.html) | older
[dublin/beechwoodavenue](https://www.parishpress.ie/parishes/dublin/beechwoodavenue.html) | older
[dublin/bonnybrook](https://www.parishpress.ie/parishes/dublin/bonnybrook.html) | older
[dublin/booterstown](https://www.parishpress.ie/parishes/dublin/booterstown.html) | older
[dublin/brackenstown](https://www.parishpress.ie/parishes/dublin/brackenstown.html) | older
[dublin/brayholyredeemer](https://www.parishpress.ie/parishes/dublin/brayholyredeemer.html) | older
[dublin/brayqueenofpeace](https://www.parishpress.ie/parishes/dublin/brayqueenofpeace.html) | older
[dublin/braystfergalsballywaltrim](https://www.parishpress.ie/parishes/dublin/braystfergalsballywaltrim.html) | older
[dublin/cabra](https://www.parishpress.ie/parishes/dublin/cabra.html) | older
[dublin/clontarfstanthonys](https://www.parishpress.ie/parishes/dublin/clontarfstanthonys.html) | older
[dublin/dalkey](https://www.parishpress.ie/parishes/dublin/dalkey.html) | older
[dublin/dunlaoghaire](https://www.parishpress.ie/parishes/dublin/dunlaoghaire.html) | older
[dublin/eskerdodsboro](https://www.parishpress.ie/parishes/dublin/eskerdodsboro.html) | older
[dublin/fairview](https://www.parishpress.ie/parishes/dublin/fairview.html) | older
[dublin/francisstreet](https://www.parishpress.ie/parishes/dublin/francisstreet.html) | older
[dublin/glasnevin](https://www.parishpress.ie/parishes/dublin/glasnevin.html) | older
[dublin/haroldscross](https://www.parishpress.ie/parishes/dublin/haroldscross.html) | older
[dublin/jobstown](https://www.parishpress.ie/parishes/dublin/jobstown.html) | older
[dublin/kilnamanaghcastleview](https://www.parishpress.ie/parishes/dublin/kilnamanaghcastleview.html) | older
[dublin/kimmagemanor](https://www.parishpress.ie/parishes/dublin/kimmagemanor.html) | older
[dublin/loughlinstown](https://www.parishpress.ie/parishes/dublin/loughlinstown.html) | holding
[dublin/lusk](https://www.parishpress.ie/parishes/dublin/lusk.html) | older
[dublin/maynooth](https://www.parishpress.ie/parishes/dublin/maynooth.html) | older
[dublin/mourneroad](https://www.parishpress.ie/parishes/dublin/mourneroad.html) | older
[dublin/rivervalley](https://www.parishpress.ie/parishes/dublin/rivervalley.html) | older
[dublin/rush](https://www.parishpress.ie/parishes/dublin/rush.html) | older
[dublin/saggart](https://www.parishpress.ie/parishes/dublin/saggart.html) | older
[dublin/sandyford](https://www.parishpress.ie/parishes/dublin/sandyford.html) | older
[dublin/terenure](https://www.parishpress.ie/parishes/dublin/terenure.html) | older
[elphin/ballygar](https://www.parishpress.ie/parishes/elphin/ballygar.html) | older
[elphin/boyle](https://www.parishpress.ie/parishes/elphin/boyle.html) | older
[elphin/drumcliffe](https://www.parishpress.ie/parishes/elphin/drumcliffe.html) | older
[ferns/adamstown](https://www.parishpress.ie/parishes/ferns/adamstown.html) | older
[ferns/fernsparish](https://www.parishpress.ie/parishes/ferns/fernsparish.html) | older
[galway/ballybane](https://www.parishpress.ie/parishes/galway/ballybane.html) | older
[galway/oughterard](https://www.parishpress.ie/parishes/galway/oughterard.html) | older
[galway/shrule](https://www.parishpress.ie/parishes/galway/shrule.html) | older
[kerry/adrigole](https://www.parishpress.ie/parishes/kerry/adrigole.html) | holding
[kerry/allihies](https://www.parishpress.ie/parishes/kerry/allihies.html) | older
[kerry/ballinskelligs](https://www.parishpress.ie/parishes/kerry/ballinskelligs.html) | older
[kerry/ballybunion](https://www.parishpress.ie/parishes/kerry/ballybunion.html) | older
[kerry/ballylongford](https://www.parishpress.ie/parishes/kerry/ballylongford.html) | holding
[kerry/ballymacelligott](https://www.parishpress.ie/parishes/kerry/ballymacelligott.html) | holding
[kerry/boherbue](https://www.parishpress.ie/parishes/kerry/boherbue.html) | older
[kerry/brosna](https://www.parishpress.ie/parishes/kerry/brosna.html) | holding
[kerry/castlegregory](https://www.parishpress.ie/parishes/kerry/castlegregory.html) | older
[kerry/eyeries](https://www.parishpress.ie/parishes/kerry/eyeries.html) | older
[kerry/fossa](https://www.parishpress.ie/parishes/kerry/fossa.html) | older
[kerry/glengarriff](https://www.parishpress.ie/parishes/kerry/glengarriff.html) | holding
[kerry/killarney](https://www.parishpress.ie/parishes/kerry/killarney.html) | older
[kerry/killorglin](https://www.parishpress.ie/parishes/kerry/killorglin.html) | older
[kerry/knocknagoshel](https://www.parishpress.ie/parishes/kerry/knocknagoshel.html) | holding
[kerry/sneem](https://www.parishpress.ie/parishes/kerry/sneem.html) | holding
[kildare_and_leighlin/ballonrathoe](https://www.parishpress.ie/parishes/kildare_and_leighlin/ballonrathoe.html) | older
[kildare_and_leighlin/clonaslee](https://www.parishpress.ie/parishes/kildare_and_leighlin/clonaslee.html) | older
[kildare_and_leighlin/clonegal](https://www.parishpress.ie/parishes/kildare_and_leighlin/clonegal.html) | older
[kildare_and_leighlin/kildareparish](https://www.parishpress.ie/parishes/kildare_and_leighlin/kildareparish.html) | older
[killala/crossmolina](https://www.parishpress.ie/parishes/killala/crossmolina.html) | older
[killaloe/cloughjordan](https://www.parishpress.ie/parishes/killaloe/cloughjordan.html) | older
[killaloe/quin](https://www.parishpress.ie/parishes/killaloe/quin.html) | older
[kilmore/dromahair](https://www.parishpress.ie/parishes/kilmore/dromahair.html) | older
[kilmore/laraghkilmore](https://www.parishpress.ie/parishes/kilmore/laraghkilmore.html) | holding
[kilmore/urney](https://www.parishpress.ie/parishes/kilmore/urney.html) | older
[limerick/christtheking](https://www.parishpress.ie/parishes/limerick/christtheking.html) | older
[meath/ballinabrackey](https://www.parishpress.ie/parishes/meath/ballinabrackey.html) | older
[meath/ballymore](https://www.parishpress.ie/parishes/meath/ballymore.html) | older
[meath/ballynacargy](https://www.parishpress.ie/parishes/meath/ballynacargy.html) | older
[meath/carnaross](https://www.parishpress.ie/parishes/meath/carnaross.html) | older
[meath/castlepollard](https://www.parishpress.ie/parishes/meath/castlepollard.html) | older
[meath/castletownkilpatrick](https://www.parishpress.ie/parishes/meath/castletownkilpatrick.html) | older
[meath/collinstown](https://www.parishpress.ie/parishes/meath/collinstown.html) | older
[meath/coole](https://www.parishpress.ie/parishes/meath/coole.html) | older
[meath/dangan](https://www.parishpress.ie/parishes/meath/dangan.html) | older
[meath/drumraney](https://www.parishpress.ie/parishes/meath/drumraney.html) | older
[meath/dunderry](https://www.parishpress.ie/parishes/meath/dunderry.html) | older
[meath/dysart](https://www.parishpress.ie/parishes/meath/dysart.html) | older
[meath/kilbeg](https://www.parishpress.ie/parishes/meath/kilbeg.html) | older
[meath/kilcormac](https://www.parishpress.ie/parishes/meath/kilcormac.html) | older
[meath/killucan](https://www.parishpress.ie/parishes/meath/killucan.html) | older
[meath/kilskyre](https://www.parishpress.ie/parishes/meath/kilskyre.html) | older
[meath/lobinstown](https://www.parishpress.ie/parishes/meath/lobinstown.html) | older
[meath/longwood](https://www.parishpress.ie/parishes/meath/longwood.html) | older
[meath/milltown](https://www.parishpress.ie/parishes/meath/milltown.html) | older
[meath/mountnugent](https://www.parishpress.ie/parishes/meath/mountnugent.html) | older
[meath/moynalty](https://www.parishpress.ie/parishes/meath/moynalty.html) | older
[meath/multyfarnham](https://www.parishpress.ie/parishes/meath/multyfarnham.html) | older
[meath/nobber](https://www.parishpress.ie/parishes/meath/nobber.html) | older
[meath/oldcastle](https://www.parishpress.ie/parishes/meath/oldcastle.html) | older
[meath/oristown](https://www.parishpress.ie/parishes/meath/oristown.html) | older
[meath/rathkenny](https://www.parishpress.ie/parishes/meath/rathkenny.html) | older
[meath/rochfortbridge](https://www.parishpress.ie/parishes/meath/rochfortbridge.html) | older
[meath/skryne](https://www.parishpress.ie/parishes/meath/skryne.html) | older
[meath/stamullen](https://www.parishpress.ie/parishes/meath/stamullen.html) | holding
[meath/stmarysdrogheda](https://www.parishpress.ie/parishes/meath/stmarysdrogheda.html) | older
[meath/tubber](https://www.parishpress.ie/parishes/meath/tubber.html) | older
[ossory/stjohns](https://www.parishpress.ie/parishes/ossory/stjohns.html) | older
[ossory/stmaryscathedralossory](https://www.parishpress.ie/parishes/ossory/stmaryscathedralossory.html) | older
[raphoe/glenfin-parish](https://www.parishpress.ie/parishes/raphoe/glenfin-parish.html) | older
[raphoe/rathmullan](https://www.parishpress.ie/parishes/raphoe/rathmullan.html) | older
[tuam/congcrosstheneale](https://www.parishpress.ie/parishes/tuam/congcrosstheneale.html) | older
[waterford_and_lismore/dungarvan](https://www.parishpress.ie/parishes/waterford_and_lismore/dungarvan.html) | older
[waterford_and_lismore/stjosephstbenildusstmarys](https://www.parishpress.ie/parishes/waterford_and_lismore/stjosephstbenildusstmarys.html) | older
