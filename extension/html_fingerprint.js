/**
 * Full-page HTML/DOM fingerprint scanner — no AI keys.
 * Reads live page source (same data as view-source, plus post-JS DOM)
 * to detect CMS plugins and the easiest capture path.
 *
 * DOM validators prevent false positives from og:image meta tags and logos.
 */
(() => {
  const CONTENT_SELECTOR =
    ".entry-content, .post-content, article .entry-content, article.post, [role='main'] article";
  const BULLETIN_IMG_ALT_RE = /bulletin|newsletter|notice|weekly/i;
  const DECORATIVE_IMG_RE = /logo|icon|avatar|gravatar|emoji|spinner|badge|social|wp-smiley/i;

  const _imageWidth = (img) => {
    const widthAttr = Number(img.getAttribute("width") || 0);
    if (Number.isFinite(widthAttr) && widthAttr > 0) return widthAttr;
    const renderWidth = Number(img.width || 0);
    if (Number.isFinite(renderWidth) && renderWidth > 0) return renderWidth;
    const naturalWidth = Number(img.naturalWidth || 0);
    if (Number.isFinite(naturalWidth) && naturalWidth > 0) return naturalWidth;
    return 0;
  };

  const _entryContentRoot = (doc) => {
    try {
      return (
        doc.querySelector(".entry-content") ||
        doc.querySelector(".post-content") ||
        doc.querySelector("article.post") ||
        doc.querySelector("article") ||
        null
      );
    } catch (_e) {
      return null;
    }
  };

  const _plainTextLen = (el) => {
    if (!el) return 0;
    return String(el.innerText || el.textContent || "")
      .replace(/\s+/g, " ")
      .trim().length;
  };

  /** WordPress (or similar) HTML text newsletter — not a JPEG bulletin. */
  const isWordPressHtmlBulletinPage = (doc = document) => {
    const pdfArchiveLinks = Array.from(
      doc.querySelectorAll('a[href*="/wp-content/uploads/"]')
    ).filter((a) => /\.pdf(\?|#|$)/i.test(a.getAttribute("href") || ""));
    // Newsletter archive pages (Clonmany-style) list many PDFs — not HTML bulletins.
    if (pdfArchiveLinks.length >= 2) return false;

    const root = _entryContentRoot(doc);
    if (!root) return false;
    const textLen = _plainTextLen(root);
    if (textLen < 400) return false;

    const paragraphCount = root.querySelectorAll(
      "p, .wp-block-paragraph, li"
    ).length;
    if (paragraphCount < 4 && textLen < 800) return false;

    const html = doc.documentElement?.innerHTML || "";
    const path = doc.location?.pathname || "";
    const title = doc.title || "";
    const hasWpSignals =
      /wp-block-paragraph|wp-content|wordpress|wp-json/i.test(html) ||
      /wp-content/i.test(path);
    const hasNewsletterSignals =
      /newsletter|bulletin|pastoral area/i.test(`${title} ${path}`) ||
      /category-newsletter|tag-newsletter/i.test(html);

    if (!hasWpSignals && !hasNewsletterSignals) return false;

    const largeContentImages = Array.from(root.querySelectorAll("img")).filter(
      (img) => _imageWidth(img) >= 500 && !DECORATIVE_IMG_RE.test(
        `${img.className} ${img.alt || ""} ${img.src || ""}`
      )
    );
    if (largeContentImages.length === 1 && textLen < 600) return false;

    return true;
  };

  /** True only when a large bulletin-like image is in the article body (not og:meta). */
  const hasBulletinImageInContent = (doc = document, minWidth = 400) => {
    const root = _entryContentRoot(doc);
    if (!root) return false;

    const candidates = Array.from(root.querySelectorAll("img")).filter((img) => {
      const blob = `${img.className} ${img.alt || ""} ${img.src || ""} ${img.id || ""}`;
      if (DECORATIVE_IMG_RE.test(blob)) return false;
      if (_imageWidth(img) < minWidth) return false;
      if (BULLETIN_IMG_ALT_RE.test(blob)) return true;
      if (/\/wp-content\/uploads\//i.test(img.src || "")) return true;
      return false;
    });

    return candidates.length > 0;
  };

  const CORK_FAMILY_HOSTS = [
    "onefaith.ie",
    "westcorkparishes.ie",
    "theparishioner.ie",
    "ourparish.ie",
    "bantryfamilyofparishes.ie",
    "corkcathedralfop.ie",
    "parishestogether.ie",
    "kilbrittainparish.ie",
  ];

  const _hostBare = (host) =>
    String(host || "")
      .toLowerCase()
      .replace(/^www\./, "");

  const _isCorkFamilyHost = (host) => CORK_FAMILY_HOSTS.includes(_hostBare(host));

  const FINGERPRINTS = [
    {
      id: "faithful_ie_family_newsletters",
      label: "faithful.ie family newsletter list (Cork)",
      pageType: "pdf_link_list",
      captureMethod: "click_then_pdf",
      playbookType: "pdf_links",
      minScore: 28,
      markers: [
        { re: /faithful\.ie/i, weight: 14, label: "faithful.ie credit" },
        {
          re: /onefaith\.ie|westcorkparishes\.ie|theparishioner\.ie|ourparish\.ie|bantryfamilyofparishes\.ie|corkcathedralfop\.ie|parishestogether\.ie/i,
          weight: 18,
          label: "Cork family hub host in page",
        },
        { re: /\/newsletter|\/newsletters|\/notices\/newsletter/i, weight: 10, label: "family listing path" },
        { re: /\.pdf/i, weight: 8, label: "PDF links" },
      ],
      pickDownloadUrl: () => "",
      advice:
        "Cork family listing. Point at this week's PDF on this page. Harvest this list once — do not make a second recipe for each parish name. Do not pin a dated filename. Official /parishes/Name may 404; stay on /newsletter, /newsletters or /notices.",
      doNot: [
        "Do not pin a dated PDF filename.",
        "Do not harvest the same family file twice.",
        "Do not treat familyofparishes.ie/news as a weekly newsletter — notices only.",
      ],
    },
    {
      id: "joomla_dropfiles_weekly",
      label: "Joomla Dropfiles — weekly bulletin list",
      pageType: "weekly_bulletin_download",
      captureMethod: "direct_download",
      playbookType: "weekly_bulletin_download",
      minScore: 35,
      markers: [
        { re: /mod_dropfiles_latest|mod_dropfiles_list/i, weight: 20, label: "Dropfiles widget" },
        { re: /com_dropfiles/i, weight: 12, label: "com_dropfiles plugin" },
        { re: /mod_downloadlink|zmdi-cloud-download/i, weight: 18, label: "cloud download link" },
        { re: /weekly-bulletins/i, weight: 15, label: "Weekly-Bulletins path" },
      ],
      pickDownloadUrl: (doc) => {
        const links = Array.from(doc.querySelectorAll("a.mod_downloadlink[href]"));
        for (const a of links) {
          const href = a.getAttribute("href") || "";
          if (/weekly-bulletins|\/files\/\d+\//i.test(href)) {
            try {
              return new URL(href, doc.location?.href || "").href;
            } catch (_e) {
              continue;
            }
          }
        }
        return "";
      },
      advice:
        "Joomla Dropfiles — click the cloud ↓ on this Sunday's row on the page, then tap 📥 2. Click cloud download in the toolbar to save that URL to the recipe.",
      doNot: ["Do not use Pick bulletin image — PDF downloads from mod_downloadlink."],
    },
    {
      id: "oneweb_newsletter_docx",
      label: "One.com Word newsletter (onewebmedia)",
      pageType: "oneweb_docx",
      captureMethod: "direct_docx",
      playbookType: "oneweb_docx",
      minScore: 30,
      markers: [
        { re: /onewebmedia\/.*newsletter.*\.docx/i, weight: 25, label: "onewebmedia newsletter docx" },
        { re: /onewebstatic|one\.com/i, weight: 10, label: "One.com host" },
        { re: /docs\.google\.com\/viewer/i, weight: 8, label: "Google preview iframes" },
      ],
      pickDownloadUrl: (doc) => {
        const iframes = Array.from(doc.querySelectorAll("iframe[src]"));
        for (const frame of iframes) {
          let src = frame.getAttribute("src") || "";
          if (/docs\.google\.com\/viewer/i.test(src)) {
            try {
              const p = new URL(src, doc.location?.href || "").searchParams.get("url");
              if (p) src = decodeURIComponent(p);
            } catch (_e) {}
          }
          if (/onewebmedia/i.test(src) && /newsletter/i.test(src) && /\.docx/i.test(src)) {
            try {
              return new URL(src, doc.location?.href || "").href;
            } catch (_e2) {
              return src;
            }
          }
        }
        const html = doc.documentElement?.innerHTML?.slice(0, 120000) || "";
        const m = html.match(/https?:\/\/[^\s"'<>]+onewebmedia\/[^\s"'<>]*newsletter[^\s"'<>]*\.docx/i);
        return m ? m[0] : "";
      },
      advice: "One.com — newsletter is a .docx at onewebmedia/. Tap 📄 2. Save newsletter (auto) — do not wait for slow Google preview iframes. Never pick GDPR/Privacy PDFs.",
      doNot: ["Do not pick the first iframe PDF — often GDPR. Do not use image capture."],
    },
    {
      id: "onewebmedia_pdf_list",
      label: "One.com weekly PDF list (onewebmedia)",
      pageType: "pdf_link_list",
      captureMethod: "click_then_pdf",
      playbookType: "pdf_download_list",
      minScore: 28,
      markers: [
        { re: /onewebmedia\/[^"' ]+\.pdf/i, weight: 22, label: "onewebmedia PDF" },
        { re: /bulletin\.html|bulletin-1\.html/i, weight: 10, label: "bulletin.html listing" },
      ],
      advice:
        "One.com PDF list — click the newest dated row (link text). If the HTTPS cert is expired, harvest must ignore TLS errors. Do not pin hashed S25C names.",
      doNot: [
        "Do not pin a dated or hashed onewebmedia filename.",
        "Do not use plain HTTP scrape when the certificate is expired.",
      ],
    },
    {
      id: "wix_ugd_dated_pdf",
      label: "Wix hashed /_files/ugd/ PDF with dated link text",
      pageType: "pdf_link_list",
      captureMethod: "click_then_pdf",
      playbookType: "wix_html",
      minScore: 26,
      markers: [
        { re: /_files\/ugd\/[a-f0-9]+_[a-f0-9]+\.pdf/i, weight: 20, label: "Wix ugd hashed PDF" },
        { re: /wixstatic|wix\.com|parastorage/i, weight: 8, label: "Wix host" },
      ],
      advice:
        "Wix hashed PDFs — the date is in the link text (23rd August 2026), not the URL. Follow a link → newest dated → Get a PDF. Never pin the hash.",
      doNot: [
        "Do not pin a hashed /_files/ugd/ URL.",
        "Do not use http_scrape_newest_pdf — hashes have no date.",
        "Do not download rota / vocations PDFs.",
      ],
    },
    {
      id: "office_rtf_newsletter",
      label: "Weekly RTF newsletter",
      pageType: "pdf_link_list",
      captureMethod: "click_then_pdf",
      playbookType: "pdf_download_list",
      minScore: 24,
      markers: [
        { re: /parish newsletter[^<]{0,40}\.rtf|\.rtf/i, weight: 16, label: "RTF newsletter" },
        { re: /app\/uploads\/.*\.rtf|wp-content\/uploads\/.*\.rtf/i, weight: 14, label: "uploads RTF" },
      ],
      advice:
        "Weekly file is Word RTF, not PDF. Save the newest dated .rtf — harvester converts it with LibreOffice.",
      doNot: ["Do not invent a PDF filename. Do not pin a dated .rtf."],
    },
    {
      id: "js_dated_pdf_list",
      label: "JS-rendered /pdf/DDMMYY.pdf list",
      pageType: "direct_pdf",
      captureMethod: "direct_download",
      playbookType: "dated_pdf_bulletin",
      minScore: 26,
      markers: [
        { re: /\/pdf\/\d{6}\.pdf/i, weight: 22, label: "dated /pdf/DDMMYY.pdf" },
        { re: /sunday,\s+\d{1,2}(?:st|nd|rd|th)\s+\w+\s+20\d{2}/i, weight: 8, label: "Sunday dated row" },
      ],
      pickDownloadUrl: (doc) => {
        const hrefs = Array.from(doc.querySelectorAll("a[href]"))
          .map((a) => {
            try {
              return new URL(a.getAttribute("href") || "", doc.location?.href || "").href;
            } catch (_e) {
              return "";
            }
          })
          .filter((href) => /\/pdf\/\d{6}\.pdf/i.test(href));
        const ranked = hrefs.sort().reverse();
        return ranked[0] || "";
      },
      advice:
        "news.html often looks empty in view-source. The weekly file is /pdf/DDMMYY.pdf in the live page. Save this PDF — harvester rewrites the date.",
      doNot: [
        "Do not skip because HTTP scrape of news.html is blank.",
        "Do not pin one week's DDMMYY filename.",
      ],
    },
    {
      id: "js_overwritten_html_newsletter",
      label: "JS-injected HTML newsletter (overwritten weekly)",
      pageType: "html_text_bulletin",
      captureMethod: "html_capture",
      playbookType: "html_text_bulletin",
      minScore: 24,
      markers: [
        { re: /109\.228\.27\.39\/templates\/\?a=/i, weight: 18, label: "legacy newsletter IP embed" },
        { re: /parish newsletter/i, weight: 8, label: "parish newsletter heading" },
      ],
      advice:
        "View-source looks empty. The live page already has this week's newsletter. Save page as PDF. Do not pin a 109.228 article id.",
      doNot: [
        "Do not skip because HTTP scrape is blank.",
        "Do not harvest the 109.228.27.39 archive host as the start URL.",
      ],
    },
    {
      id: "wordpress_pdfemb",
      label: "WordPress PDF Embedder list",
      pageType: "wp_pdfemb_list",
      captureMethod: "click_then_pdf",
      playbookType: "pdfemb",
      minScore: 28,
      markers: [
        { re: /pdfemb-viewer|pdf-embedder|pdfemb-embed/i, weight: 22, label: "PDF Embedder plugin" },
        { re: /wp-content\/plugins\/pdf-embedder/i, weight: 15, label: "pdf-embedder plugin path" },
      ],
      pickDownloadUrl: (doc) => {
        const push = (href, label = "") => {
          if (!href || !/\.pdf/i.test(href)) return "";
          if (/giftaid|privacy|gdpr|volunteer|dataentry/i.test(`${href} ${label}`)) return "";
          try {
            return new URL(href, doc.location?.href || "").href;
          } catch (_e) {
            return "";
          }
        };
        const scored = [];
        const add = (href, label = "") => {
          const hit = push(href, label);
          if (hit) scored.push(hit);
        };
        doc.querySelectorAll(
          'a.pdfemb-viewer[href], a[class*="pdfemb"][href], a[href$=".pdf"]'
        ).forEach((a) => {
          add(a.getAttribute("href") || "", (a.textContent || "").trim());
        });
        const embeds = doc.querySelectorAll(
          'iframe[src*=".pdf"], embed[src*=".pdf"], object[data*=".pdf"], [class*="pdfemb"] iframe[src]'
        );
        for (const el of embeds) {
          add(el.getAttribute("src") || el.getAttribute("data") || "", "");
        }
        if (!scored.length) return "";
        if (scored.length === 1) return scored[0];
        const rank = (url) => {
          const path = url.toLowerCase();
          const ym = path.match(/\/(20\d{2})\/(0[1-9]|1[0-2])\//);
          if (ym) return parseInt(ym[1], 10) * 100 + parseInt(ym[2], 10);
          const named = path.match(
            /(\d{1,2})(?:st|nd|rd|th)?[-_ ]?(january|february|march|april|may|june|july|august|september|october|november|december)[-_ ]?(20\d{2})/i
          );
          if (named) {
            const months = {
              january: 1, february: 2, march: 3, april: 4, may: 5, june: 6,
              july: 7, august: 8, september: 9, october: 10, november: 11, december: 12,
            };
            const mo = months[String(named[2]).toLowerCase()] || 0;
            return parseInt(named[3], 10) * 100 + mo + parseInt(named[1], 10) / 100;
          }
          return 0;
        };
        scored.sort((a, b) => rank(b) - rank(a) || b.localeCompare(a));
        return scored[0];
      },
      advice: "WordPress PDF Embedder — pick the newest dated bulletin card, then Save PDF.",
      doNot: [],
    },
    {
      // Templeogue St Pius X / Mullagh (04/12/2026): each weekly post is a
      // DearFlip flipbook. The PDF is only behind the ⋯ menu ("Download PDF
      // File"); in the HTML it is source="…pdf" or "source":"…pdf" in an
      // option_df_* script — never an <a href>. Blessington too (13/11/2026).
      id: "wordpress_dearflip",
      label: "WordPress DearFlip flipbook",
      pageType: "wp_dearflip_post",
      captureMethod: "direct_download",
      playbookType: "dearflip",
      minScore: 28,
      markers: [
        { re: /_df_book|_df_thumb|_df_button|df-container|dflip/i, weight: 22, label: "DearFlip flipbook" },
        { re: /wp-content\/plugins\/(?:3d-flipbook-dflip-lite|dflip|dearflip)/i, weight: 15, label: "DearFlip plugin path" },
        { re: /option_df_\d+|"source"\s*:\s*"[^"]+\.pdf/i, weight: 10, label: "flipbook PDF source" },
      ],
      pickDownloadUrl: (doc) => {
        const found = [];
        const add = (raw) => {
          const v = String(raw || "").replace(/\\\//g, "/").trim();
          if (!/\.pdf(\?|$)/i.test(v)) return;
          try {
            const abs = new URL(v, doc.location?.href || "").href;
            if (!found.includes(abs)) found.push(abs);
          } catch (_e) {}
        };
        doc.querySelectorAll("[source], [data-source], [data-df-source]").forEach((el) => {
          add(el.getAttribute("source") || el.getAttribute("data-source") || el.getAttribute("data-df-source"));
        });
        doc.querySelectorAll("script").forEach((sc) => {
          const re = /"source"\s*:\s*"([^"]+?\.pdf[^"]*)"/gi;
          let m;
          while ((m = re.exec(sc.textContent || ""))) add(m[1]);
        });
        return found[0] || "";
      },
      advice:
        "DearFlip flipbook — the PDF is behind the ⋯ menu (Download PDF File). On the newsletter listing use http_scrape_newest_pdf with post_slug_patterns for the weekly post (e.g. parish-newsletter-) and href_patterns /wp-content/uploads/; the harvester reads the flipbook source.",
      doNot: ["Do not print the flipbook page — it prints blank.", "Do not pin this week's PDF."],
    },
    {
      id: "parish_messenger_widget",
      label: "Parish Messenger (theparishmessenger.com)",
      pageType: "parish_messenger_embed",
      captureMethod: "click_then_pdf",
      playbookType: "parish_messenger",
      minScore: 25,
      markers: [
        { re: /theparishmessenger\.com/i, weight: 25, label: "Parish Messenger script" },
        { re: /parishservices\.co/i, weight: 10, label: "Parish Services host" },
      ],
      pickDownloadUrl: (doc) => {
        const links = Array.from(doc.querySelectorAll('a[href*=".pdf"]'));
        for (const a of links) {
          const text = (a.innerText || a.textContent || "").toLowerCase();
          if (/gift aid|data entry|financial/i.test(text)) continue;
          if (/newsletter|bulletin|view/i.test(text + (a.getAttribute("href") || ""))) {
            try {
              return new URL(a.getAttribute("href") || "", doc.location?.href || "").href;
            } catch (_e) {
              continue;
            }
          }
        }
        return "";
      },
      advice: "Parish Messenger — pick newest View Newsletter row. Ignore Gift Aid / admin PDFs.",
      doNot: ["Do not pick Gift Aid or Data Entry PDFs from the widget menu."],
    },
    {
      id: "mdocs_bulletin_table",
      label: "mDocs PDF bulletin table (WordPress plugin)",
      pageType: "mdocs_bulletin_list",
      captureMethod: "click_then_pdf",
      playbookType: "mdocs_download_list",
      minScore: 32,
      markers: [
        { re: /table\.mdocs|class="mdocs-table|mdocs-list/i, weight: 22, label: "mDocs table" },
        { re: /mdocs-file|mdocs-download|wp-content\/mdocs/i, weight: 20, label: "mDocs download link" },
        { re: /weekly.?bulletin|parish.?bulletin/i, weight: 8, label: "bulletin page" },
      ],
      pickDownloadUrl: (doc) => {
        const links = Array.from(
          doc.querySelectorAll(
            "table.mdocs a[href*='.pdf'], a.mdocs-download[href], .mdocs a[href*='.pdf']"
          )
        );
        for (const a of links) {
          const href = a.getAttribute("href") || "";
          const text = `${a.textContent || ""} ${href}`.toLowerCase();
          if (/privacy|gdpr|gift.?aid/i.test(text)) continue;
          try {
            return new URL(href, doc.location?.href || "").href;
          } catch (_e) {
            continue;
          }
        }
        return "";
      },
      advice:
        "mDocs table — click Download on the newest row (usually top). Harvester downloads the real PDF. Do NOT use Save page as PDF.",
      doNot: [
        "Do not use Save page as PDF — bulletins are downloadable PDF files in the mDocs table.",
        "Do not use https:// if the site certificate is expired — use http:// for portstewartparish.website.",
      ],
    },
    {
      id: "wp_block_file_bulletin",
      label: "WordPress block file bulletin embed",
      pageType: "wp_block_file_bulletin",
      captureMethod: "direct_download",
      playbookType: "permanent_bulletin_page",
      minScore: 30,
      domRequired: true,
      domValidate: (doc) =>
        Boolean(
          doc.querySelector(
            ".wp-block-file, object.wp-block-file__embed, embed.wp-block-file__embed[src], a.wp-block-file__button[href]"
          )
        ),
      markers: [
        { re: /wp-block-file/i, weight: 24, label: "wp-block-file block" },
        { re: /wp-block-file__embed|wp-block-file__button/i, weight: 18, label: "file embed/button" },
        { re: /parish-bulletin|weekly.?bulletin/i, weight: 10, label: "bulletin page" },
      ],
      pickDownloadUrl: (doc) => {
        const embed = doc.querySelector("object.wp-block-file__embed[data], embed.wp-block-file__embed[src]");
        const raw = embed?.getAttribute("data") || embed?.getAttribute("src") || "";
        if (raw && /\.pdf/i.test(raw)) {
          try {
            return new URL(raw, doc.location?.href || "").href;
          } catch (_e) {
            return raw;
          }
        }
        const dl = doc.querySelector('a.wp-block-file__button[href$=".pdf"], a[download][href*=".pdf"]');
        if (dl) {
          try {
            return new URL(dl.getAttribute("href") || "", doc.location?.href || "").href;
          } catch (_e2) {
            return "";
          }
        }
        return "";
      },
      advice:
        "You are already on the bulletin page. Tap the big green button: Save bulletin PDF (from embed). Then scroll down to Send & test.",
      doNot: ["Do not train on the old domain if the parish moved (e.g. saintanthonys.uk)."],
    },
    {
      id: "stacked_image_bulletin",
      label: "Stacked JPEG bulletin images (top N each week)",
      pageType: "stacked_image_bulletin",
      captureMethod: "image_stack",
      playbookType: "stacked_image_bulletin",
      minScore: 28,
      domRequired: true,
      domValidate: (doc) => {
        const root = _entryContentRoot(doc) || doc.body;
        if (!root) return false;
        const imgs = Array.from(root.querySelectorAll("img")).filter(
          (img) => _imageWidth(img) >= 400 && !DECORATIVE_IMG_RE.test(`${img.className} ${img.alt || ""}`)
        );
        return imgs.length >= 2;
      },
      markers: [
        { re: /wp-content\/uploads\/.*\.(jpg|jpeg|png)/i, weight: 14, label: "WP uploaded images" },
        { re: /bulletin|newsletter|ordinary.?time/i, weight: 10, label: "bulletin keywords" },
      ],
      pickDownloadUrl: () => "",
      advice:
        "Stacked image bulletin — use Pick another image twice (top images). Harvester stacks top N images each Sunday — never hardcode image URLs.",
      doNot: [
        "Do not hardcode one image URL in the recipe — it goes stale every week.",
        "Do not Save page as PDF — that captures every old bulletin on the page.",
      ],
    },
    {
      id: "wix_html_bulletin",
      label: "Wix HTML bulletin page",
      pageType: "wix_html",
      captureMethod: "html_capture",
      playbookType: "wix_html",
      minScore: 28,
      markers: [
        { re: /static\.wixstatic\.com|wix\.com/i, weight: 15, label: "Wix static assets" },
        { re: /#SITE_CONTAINER|wixBiSession/i, weight: 18, label: "Wix site container" },
        { re: /(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[_-]\d{4}/i, weight: 8, label: "dated slug in URL" },
      ],
      pickDownloadUrl: () => "",
      advice: "Wix HTML bulletin — Save page as PDF. Harvester prints this page each Sunday.",
      doNot: [],
    },
    {
      id: "wix_pdf_viewer",
      label: "Wix PDF viewer iframe",
      pageType: "wix_pdf_viewer",
      captureMethod: "click_then_pdf",
      playbookType: "wix_viewer",
      minScore: 30,
      markers: [
        { re: /wixlabs-pdf/i, weight: 28, label: "Wix PDF viewer iframe" },
      ],
      pickDownloadUrl: (doc) => {
        const frames = doc.querySelectorAll('iframe[src*="wixlabs-pdf"]');
        for (const f of frames) {
          const src = f.getAttribute("src") || "";
          const m = src.match(/fileUrl=([^&]+)/i);
          if (m) {
            try {
              return decodeURIComponent(m[1]);
            } catch (_e) {
              return m[1];
            }
          }
        }
        return "";
      },
      advice: "Wix PDF viewer — use Find bulletin; real PDF URL is often hidden in the viewer iframe.",
      doNot: [],
    },
    {
      id: "google_drive_file",
      label: "Google Drive permanent bulletin file",
      pageType: "google_drive_static",
      captureMethod: "direct_download",
      playbookType: "direct_download",
      minScore: 28,
      domValidate: (doc) =>
        /drive\.google\.com\/file\/d\//i.test(doc.location?.href || "") ||
        /drive\.usercontent\.google\.com\/download/i.test(doc.location?.href || ""),
      domRequired: true,
      markers: [
        { re: /drive\.google\.com\/file\/d\//i, weight: 30, label: "Drive file preview URL" },
        { re: /drive\.usercontent\.google\.com\/download/i, weight: 30, label: "Drive direct download URL" },
      ],
      pickDownloadUrl: (doc) => {
        const href = doc.location?.href || "";
        const idMatch = href.match(/drive\.google\.com\/file\/d\/([^/?#]+)/i);
        const fileId =
          (idMatch && idMatch[1]) ||
          (() => {
            try {
              return new URL(href).searchParams.get("id") || "";
            } catch (_e) {
              return "";
            }
          })();
        if (!fileId) return "";
        return `https://drive.usercontent.google.com/download?id=${encodeURIComponent(fileId)}&export=download`;
      },
      advice:
        "Google Drive static file — tap the green Save Drive bulletin button (one step). Train on the /view page, not the download link.",
      doNot: ["Do not train on drive.usercontent.google.com/download — it closes instantly."],
    },
    {
      id: "google_drive_folder",
      label: "Google Drive dated folder",
      pageType: "cloud_folder",
      captureMethod: "click_then_pdf",
      playbookType: "cloud_folder",
      minScore: 30,
      markers: [
        { re: /drive\.google\.com\/drive\/folders/i, weight: 30, label: "Drive folder URL" },
        { re: /\d{2}\.\d{2}\.\d{2}/, weight: 10, label: "YY.MM.DD dated rows" },
      ],
      pickDownloadUrl: () => "",
      advice:
        "Google Drive folder — start on the parent Parish Newsletters folder (year folder ids change every January). Open the folder named this year, pick YY.MM.DD.pdf (26.10.25 = 25/10/2026), then Save PDF on preview.",
      doNot: [
        "Do not pin a year-folder Drive id — 2027/2028 get new ids.",
        "Do not pin a /file/d/ id — it dies next upload.",
      ],
    },
    {
      id: "canva_bulletin_image",
      label: "Canva parish site — photo of printed bulletin",
      pageType: "canva_bulletin_image",
      captureMethod: "image_stack",
      playbookType: "canva_site",
      minScore: 28,
      markers: [
        { re: /canva\.site/i, weight: 20, label: "Canva site host" },
        { re: /_assets\/media\//i, weight: 12, label: "Canva media asset" },
      ],
      pickDownloadUrl: () => "",
      advice:
        "Canva hosts a photo of the printed bulletin (no PDF). image_stack prefer=largest on _assets/media. Never pin the media hash or blob: URLs.",
      doNot: [
        "Do not pin /_assets/media/<hash>.png.",
        "Do not pin blob: currentSrc.",
      ],
    },
    {
      id: "iframe_google_viewer",
      label: "PDF inside Google Docs viewer iframe",
      pageType: "iframe_viewer",
      captureMethod: "click_then_pdf",
      playbookType: "iframe",
      minScore: 22,
      markers: [
        { re: /docs\.google\.com\/viewer|docs\.google\.com\/gview/i, weight: 22, label: "Google Docs viewer iframe" },
      ],
      pickDownloadUrl: (doc) => {
        const frames = doc.querySelectorAll('iframe[src*="docs.google.com"]');
        for (const f of frames) {
          let src = f.getAttribute("src") || "";
          try {
            const inner = new URL(src, doc.location?.href || "").searchParams.get("url");
            if (inner) return decodeURIComponent(inner);
          } catch (_e) {}
          if (/\.pdf|\.docx/i.test(src)) return src;
        }
        return "";
      },
      advice: "PDF is inside a Google viewer iframe — tap 📐 2. Bulletin in frame (under Extra) and pick the bulletin frame.",
      doNot: [],
    },
    {
      id: "wp_uploads_pdf_list",
      label: "WordPress media library PDF links",
      pageType: "pdf_link_list",
      captureMethod: "click_then_pdf",
      playbookType: "pdf_links",
      minScore: 22,
      markers: [
        { re: /wp-content\/uploads\/.*\.pdf/i, weight: 18, label: "wp-content PDF uploads" },
        { re: /wordpress|wp-json/i, weight: 8, label: "WordPress signals" },
      ],
      pickDownloadUrl: (doc) => {
        const links = Array.from(doc.querySelectorAll('a[href*="/wp-content/uploads/"][href$=".pdf"]'));
        for (const a of links) {
          const t = (a.innerText || a.textContent || a.getAttribute("href") || "").toLowerCase();
          if (/bulletin|newsletter|notice|\d{4}/i.test(t)) {
            try {
              return new URL(a.getAttribute("href") || "", doc.location?.href || "").href;
            } catch (_e) {
              continue;
            }
          }
        }
        return links[0] ? new URL(links[0].getAttribute("href") || "", doc.location?.href || "").href : "";
      },
      advice: "WordPress PDF links in uploads — pick the newest dated bulletin PDF.",
      doNot: [],
    },
    {
      id: "sequential_weekly_bulletins",
      label: "Sequential weekly bulletin URLs",
      pageType: "weekly_bulletin_download",
      captureMethod: "direct_download",
      playbookType: "weekly_bulletin_download",
      minScore: 20,
      markers: [
        { re: /weekly-bulletins\/\d+\//i, weight: 22, label: "Weekly-Bulletins/NNN path" },
        { re: /sunday\s+\d/i, weight: 8, label: "Sunday dated rows" },
      ],
      pickDownloadUrl: (doc) => {
        const links = Array.from(
          doc.querySelectorAll('a[href*="Weekly-Bulletins"], a[href*="weekly-bulletins"]')
        );
        for (const a of links) {
          const href = a.getAttribute("href") || "";
          if (!/preview|\.pdf\?/i.test(href)) {
            try {
              return new URL(href, doc.location?.href || "").href;
            } catch (_e) {
              continue;
            }
          }
        }
        return "";
      },
      advice: "Weekly bulletin list — click cloud download on this Sunday's row.",
      doNot: ["Do not stop at click-only — need a download capture step."],
    },
    {
      id: "wordpress_html_post",
      label: "WordPress HTML newsletter (text on page)",
      pageType: "wix_html",
      captureMethod: "html_capture",
      playbookType: "wix_html",
      minScore: 30,
      domRequired: true,
      domValidate: isWordPressHtmlBulletinPage,
      markers: [
        { re: /wp-block-paragraph|class="entry-content/i, weight: 14, label: "WP entry content blocks" },
        { re: /wordpress|wp-json|wp-content\/themes/i, weight: 10, label: "WordPress signals" },
        { re: /newsletter|bulletin|pastoral area/i, weight: 12, label: "newsletter in title/slug" },
        { re: /category-newsletter|tag-newsletter/i, weight: 8, label: "newsletter taxonomy" },
      ],
      pickDownloadUrl: () => "",
      advice:
        "WordPress HTML newsletter — Save page as PDF. Harvester prints this page each Sunday (not an image bulletin).",
      doNot: ["Do not use Pick bulletin image — the bulletin is text on this page."],
    },
    {
      id: "image_bulletin_wp",
      label: "Image bulletin (WordPress uploads)",
      pageType: "image_bulletin",
      captureMethod: "image_capture",
      playbookType: "image",
      minScore: 24,
      domRequired: true,
      domValidate: (doc) => hasBulletinImageInContent(doc, 400),
      markers: [
        {
          re: /wp-content\/uploads\/.*\.(jpg|jpeg|png|webp)/i,
          weight: 14,
          label: "WP uploaded images in body",
          scope: "body",
        },
        { re: /bulletin|newsletter|notice/i, weight: 10, label: "bulletin keywords" },
      ],
      pickDownloadUrl: () => "",
      advice: "Bulletin is a large image — use Pick an image on this page.",
      doNot: ["Do not use Save page as PDF when the bulletin is a single JPEG/PNG."],
    },
  ];

  const _collectHtmlBlob = (doc) => {
    const head = doc.head?.innerHTML?.slice(0, 40000) || "";
    const body = doc.body?.innerHTML?.slice(0, 120000) || "";
    const generator =
      doc.querySelector('meta[name="generator"]')?.getAttribute("content") || "";
    return { head, body, combined: `${head}\n${body}`, generator };
  };

  const _markerHaystack = (blob, marker) => {
    if (marker.scope === "body") return blob.body;
    if (marker.scope === "head") return blob.head;
    return blob.combined;
  };

  const _scoreFingerprint = (fp, blob) => {
    const markersFound = [];
    let score = 0;
    for (const m of fp.markers || []) {
      const haystack = _markerHaystack(blob, m);
      if (m.re.test(haystack) || m.re.test(blob.generator)) {
        score += Number(m.weight) || 10;
        markersFound.push(m.label || m.re.source);
      }
    }
    return { score, markersFound };
  };

  const scanPage = (doc = document) => {
    const blob = _collectHtmlBlob(doc);
    const matches = [];

    for (const fp of FINGERPRINTS) {
      let { score, markersFound } = _scoreFingerprint(fp, blob);
      if (fp.id === "faithful_ie_family_newsletters" && _isCorkFamilyHost(doc.location?.hostname)) {
        score += 22;
        markersFound.push("Cork family hub host");
      }
      if (fp.domValidate) {
        let domOk = false;
        try {
          domOk = Boolean(fp.domValidate(doc));
        } catch (_e) {
          domOk = false;
        }
        if (!domOk) {
          if (fp.domRequired) continue;
          score = Math.floor(score * 0.35);
        }
      }
      if (score < (fp.minScore || 20)) continue;
      let bestDownloadUrl = "";
      try {
        bestDownloadUrl = String(fp.pickDownloadUrl?.(doc) || "").trim();
      } catch (_e) {
        bestDownloadUrl = "";
      }
      matches.push({
        id: fp.id,
        label: fp.label,
        score,
        pageType: fp.pageType,
        captureMethod: fp.captureMethod,
        playbookType: fp.playbookType,
        markersFound,
        bestDownloadUrl,
        advice: fp.advice,
        doNot: fp.doNot || [],
        autoDirect: Boolean(bestDownloadUrl && /direct_/.test(fp.captureMethod)),
      });
    }

    matches.sort((a, b) => b.score - a.score);
    let best = matches[0] || null;

    const allDownloadUrls = [];
    try {
      doc.querySelectorAll('a[href]').forEach((a) => {
        const href = a.getAttribute("href") || "";
        if (
          /\.pdf|weekly-bulletins|\/files\/\d+\/|onewebmedia.*newsletter|drive\.google\.com\/file/i.test(
            href
          )
        ) {
          try {
            allDownloadUrls.push(new URL(href, doc.location?.href || "").href);
          } catch (_e) {}
        }
      });
    } catch (_e2) {}

    const familyList = matches.find((m) => m.id === "faithful_ie_family_newsletters");
    if (familyList && _isCorkFamilyHost(doc.location?.hostname)) {
      best = familyList;
    }
    const wpUploadPdfCount = allDownloadUrls.filter((u) =>
      /wp-content\/uploads\/.*\.pdf/i.test(u)
    ).length;
    const wpPdfList = matches.find((m) => m.id === "wp_uploads_pdf_list");
    if (
      best?.id === "wordpress_html_post" &&
      wpPdfList &&
      wpUploadPdfCount >= 2
    ) {
      best = wpPdfList;
    }
    // Global WP block CSS can false-match wp-block-file; prefer PDF Embedder when viewer links exist.
    try {
      const pdfembAnchors = doc.querySelectorAll(
        'a.pdfemb-viewer[href], a[class*="pdfemb"][href*=".pdf"]'
      );
      if (pdfembAnchors.length > 0 && best?.id === "wp_block_file_bulletin") {
        const pdfembMatch = matches.find((m) => m.id === "wordpress_pdfemb");
        if (pdfembMatch) best = pdfembMatch;
      }
    } catch (_pdfembPick) {
      // ignore
    }

    return {
      scannedAt: new Date().toISOString(),
      generator: blob.generator,
      best,
      matches: matches.slice(0, 6),
      allDownloadUrls: Array.from(new Set(allDownloadUrls)).slice(0, 12),
    };
  };

  const formatScanSummary = (scan) => {
    if (!scan?.best) {
      return "HTML scan: no strong CMS/plugin fingerprint — use Find bulletin or record steps manually.";
    }
    const b = scan.best;
    const lines = [
      `HTML scan: ${b.label} (score ${b.score})`,
      `Markers: ${b.markersFound.slice(0, 4).join(", ")}`,
      b.advice,
    ];
    if (b.bestDownloadUrl) {
      lines.push(`Detected download URL: ${b.bestDownloadUrl.split("/").slice(-2).join("/")}`);
    }
    if (scan.generator) {
      lines.push(`Generator: ${scan.generator.slice(0, 60)}`);
    }
    return lines.join("\n");
  };

  const toPatternPayload = (scan) => {
    const b = scan?.best;
    if (!b) return null;
    return {
      fingerprint_id: b.id,
      html_markers: b.markersFound,
      capture_method: b.captureMethod,
      generator: scan.generator || "",
      best_download_url: b.bestDownloadUrl || "",
    };
  };

  const globalApi = {
    FINGERPRINTS,
    scanPage,
    formatScanSummary,
    toPatternPayload,
    isWordPressHtmlBulletinPage,
    hasBulletinImageInContent,
    imageWidth: _imageWidth,
  };

  if (typeof globalThis !== "undefined") {
    globalThis.PhHtmlFingerprint = globalApi;
  }
})();
