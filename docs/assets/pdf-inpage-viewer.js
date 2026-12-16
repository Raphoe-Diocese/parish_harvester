/**
 * Parish Press — in-page PDF viewer (desktop + mobile)
 *
 * Phone and desktop both run PDF.js so Jump-to can find
 * `.pdf-inpage-pages` / `[data-page]` slots and call
 * window.parishPressScrollPdfToPage. Self-hosted
 * /assets/pdf.min.js. Megas ≤ 24 MB (Raphoe ~7 MB, Down &
 * Connor ~16.5 MB at 150 dpi) use one streamed GET into
 * getDocument({ data }) with a live "Loading PDF… X of Y MB"
 * status, then "PDF fully loaded". Range-walking this
 * Ghostscript file was 12–20s. Only bigger files keep Range.
 * Never pass url to getDocument (that still full-GETs).
 * Never put the mega on iframe src.
 * Pages fit the PDF box width (no 720px minimum).
 * Boxes are A4-shaped (as tall as a printed page) on every screen since 11/12/2026. Keep fixMobilePdfLinks.
 * Do not restore a tap-to-load button, enlarge control,
 * a same-tab native-link replacement, or a raw iPhone iframe.
 */
(function () {
  if (window.__parishPressPdfInpage) return;
  window.__parishPressPdfInpage = true;

  var PDFJS_SCRIPTS = [
    "/assets/pdf.min.js",
  ];
  var PDFJS_WORKERS = [
    "/assets/pdf.worker.min.js",
  ];

  var paintPdfPage = null;
  var refitPaintedPages = null;
  var refitTimer = null;

  function schedulePdfRefit() {
    if (refitTimer) window.clearTimeout(refitTimer);
    refitTimer = window.setTimeout(function () {
      refitTimer = null;
      if (typeof refitPaintedPages === "function") refitPaintedPages();
    }, 150);
  }

  function bindPdfRefit() {
    if (window.__parishPressPdfRefitBound) return;
    window.__parishPressPdfRefitBound = true;
    window.addEventListener("resize", schedulePdfRefit);
    window.addEventListener("orientationchange", schedulePdfRefit);
  }

  function isPhone() {
    var ua = navigator.userAgent || "";
    if (/Android/i.test(ua)) return true;
    if (/iPhone|iPod/i.test(ua)) return true;
    if (/iPad/i.test(ua)) return true;
    if (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1) return true;
    return false;
  }

  function isMobileView() {
    return isPhone() || (window.matchMedia && window.matchMedia("(max-width: 1024px)").matches);
  }

  function fixMobilePdfLinks() {
    if (!isPhone()) return;
    var nodes = document.querySelectorAll(
      'a[href*="mega_bulletin.pdf"], a.download-link, a.download-link-top, .pdf-inpage-backup a'
    );
    Array.prototype.forEach.call(nodes, function (a) {
      if (!a || (a.className && String(a.className).indexOf("pdf-annot-link") !== -1)) return;
      if (a.hasAttribute("download")) return;
      if (a.classList && a.classList.contains("pdf-open-newtab")) return;
      a.removeAttribute("target");
      a.removeAttribute("rel");
    });
  }

  function ensureStyles() {
    var style = document.getElementById("pdf-inpage-viewer-style");
    if (!style) {
      style = document.createElement("style");
      style.id = "pdf-inpage-viewer-style";
      document.head.appendChild(style);
    }
    /* Desktop PDF is a locked 850px window (wrap overflow hidden). OCR stays locked. */
    style.textContent =
      ".az-expand{display:none!important}" +
      ".pdf-inpage-viewer{display:flex!important;flex-direction:column;height:850px!important;min-height:850px!important;max-height:850px!important;overflow:hidden!important;flex:1 1 auto;background:#3a3f42;color:#e8eeed;border:1px solid #c9d4d3;box-sizing:border-box}" +
      ".pdf-inpage-toolbar{display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;gap:8px;padding:8px 10px;background:#166678;color:#fff;flex:0 0 auto}" +
      ".pdf-frame-wrap .fullscreen-btn{display:none!important}" +
      ".pdf-inpage-backup{display:flex;gap:8px;flex-wrap:wrap}" +
      ".pdf-inpage-backup a{color:#fff;font-weight:700;font-size:.85rem}" +
      ".pdf-inpage-status{padding:10px 12px;background:#166678;color:#fff;font-size:.9rem}" +
      ".pdf-inpage-pages{box-sizing:border-box;flex:0 0 auto;height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important;overflow-y:auto!important;overflow-x:hidden!important;scrollbar-gutter:stable;background:#525659;padding:8px 0 16px;touch-action:pan-x pan-y pinch-zoom}" +
      "#panel-pdf.az-expanded .pdf-inpage-pages{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important;overflow-y:auto!important}" +
      "#ocr-panel{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important;overflow-y:auto!important;scrollbar-gutter:stable}" +
      "a.ocr-open-text{display:inline-flex!important;align-items:center;justify-content:center;flex:0 0 auto;margin:4px 0 4px 8px;padding:8px 14px!important;background:#166678!important;color:#fff!important;font-weight:700!important;font-size:0.95rem!important;line-height:1.2;text-decoration:none!important;border-radius:6px;white-space:nowrap}" +
      ".pdf-inpage-page-slot{margin:0 auto 10px;background:#3a3f42;min-height:180px;max-width:100%;position:relative}" +
      ".pdf-inpage-page-slot canvas{display:block;width:100%;height:auto;background:#fff}" +
      ".pdf-first-preview{display:block;width:100%;height:auto;background:#fff}" +
      ".pdf-link-layer{position:absolute;left:0;top:0;width:100%;height:100%;overflow:hidden;pointer-events:none}" +
      ".pdf-annot-link{position:absolute;z-index:2;pointer-events:auto;background:rgba(26,107,107,0.08);border-radius:2px}" +
      ".pdf-annot-link:focus{outline:2px solid #1a6b6b;outline-offset:1px}" +
      ".pdf-frame-wrap,.pdf-standalone-shell{display:flex;flex-direction:column;height:850px!important;min-height:850px!important;max-height:850px!important;overflow:hidden!important;border:1px solid #c9d4d3;box-sizing:border-box}" +
      ".pdf-frame-wrap iframe,.pdf-standalone-shell iframe.pdf-frame," +
      "body.is-native-pdf iframe.pdf-frame{display:none!important;height:850px!important;min-height:850px!important;max-height:850px!important}" +
      ".pdf-frame-wrap.is-iframe-fallback iframe," +
      ".pdf-standalone-shell.is-iframe-fallback iframe.pdf-frame," +
      "body.is-iframe-fallback iframe.pdf-frame{display:block!important}" +
      ".pdf-frame-wrap.is-native-pdf,.pdf-standalone-shell.is-native-pdf," +
      "body.is-native-pdf .pdf-standalone-shell{" +
      "display:flex;flex-direction:column;height:850px!important;min-height:850px!important;max-height:850px!important;overflow:hidden!important;background:#3a3f42}" +
      ".ocr-sticky-chrome{position:relative!important;top:auto;z-index:8;background:#fff;padding:8px 0 10px;margin:0 0 8px}" +
      ".ocr-sticky-chrome.is-searching{position:sticky!important;top:0!important}" +
      "html.is-ocr-searching{scroll-padding-top:10rem}" +
      "mark.search-active{scroll-margin-top:10rem}" +
      ".scroll-top-btn{position:fixed;right:16px;bottom:20px;z-index:9999;width:46px;height:46px;border:0;border-radius:999px;background:#1a6b6b;color:#fff;font-size:1.35rem;line-height:1;cursor:pointer;box-shadow:0 4px 14px rgba(17,75,75,0.28);opacity:0;pointer-events:none;transform:translateY(8px)}" +
      ".scroll-top-btn.is-visible{opacity:1;pointer-events:auto;transform:none}" +
      "@media (max-width:1024px){" +
      ".pdf-frame-wrap,.pdf-standalone-shell," +
      ".pdf-frame-wrap.is-native-pdf,.pdf-standalone-shell.is-native-pdf," +
      "body.is-native-pdf .pdf-standalone-shell,.pdf-inpage-viewer{" +
      "height:450px!important;min-height:450px!important;max-height:450px!important;overflow:hidden!important}" +
      ".pdf-inpage-pages{height:450px!important;min-height:450px!important;max-height:450px!important;overflow:auto!important;overflow-y:auto!important}" +
      "#panel-pdf.az-expanded .pdf-inpage-pages{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important;overflow-y:auto!important}" +
      "#ocr-panel,.pdf-frame-wrap iframe," +
      ".pdf-standalone-shell iframe.pdf-frame{height:450px!important;min-height:450px!important;max-height:450px!important;overflow:auto!important;overflow-y:auto!important}" +
      ".pdf-inpage-pages{overflow-x:hidden!important}" +
      ".pdf-inpage-page-slot{max-width:100%}" +
      "#panel-pdf.az-expanded .pdf-frame-wrap,#panel-pdf.az-expanded .pdf-inpage-viewer{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:hidden!important}" +
      "#panel-ocr.az-expanded #ocr-panel{height:850px!important;min-height:850px!important;max-height:850px!important}" +
      "}" +
      "@media (min-width:701px) and (min-height:501px){" +
      ".pdf-frame-wrap,.pdf-standalone-shell," +
      ".pdf-frame-wrap.is-native-pdf,.pdf-standalone-shell.is-native-pdf," +
      "body.is-native-pdf .pdf-standalone-shell,.pdf-inpage-viewer," +
      ".pdf-mobile-fallback{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:hidden!important}" +
      ".pdf-inpage-pages{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important;overflow-y:auto!important}" +
      "#panel-pdf.az-expanded .pdf-inpage-pages{height:850px!important;min-height:850px!important;max-height:850px!important;overflow:auto!important;overflow-y:auto!important}" +
      "#ocr-panel,.pdf-frame-wrap iframe," +
      ".pdf-standalone-shell iframe.pdf-frame{height:850px!important;min-height:850px!important;" +
      "max-height:850px!important;overflow:auto!important;overflow-y:auto!important}" +
      ".pdf-inpage-pages{overflow-x:hidden!important}" +
      ".az-expand{display:none}" +
      "}" +
      /* 11/12/2026 (Frank): boxes are as tall as a printed page (A4 shape) on every
         screen, so one bulletin page reads without a tiny scroll window. */
      "html body .pdf-frame-wrap,html body .pdf-standalone-shell,html body .pdf-frame-wrap.is-native-pdf,html body .pdf-standalone-shell.is-native-pdf,html body.is-native-pdf .pdf-standalone-shell,html body .pdf-inpage-viewer,html body .pdf-mobile-fallback,html body #panel-pdf.az-expanded .pdf-inpage-viewer{height:auto!important;min-height:0!important;max-height:none!important}html body .pdf-inpage-pages,html body #panel-pdf.az-expanded .pdf-inpage-pages{height:auto!important;min-height:450px!important;max-height:none!important;aspect-ratio:210/305}html body #ocr-panel,html body #panel-ocr.az-expanded #ocr-panel{height:auto!important;min-height:450px!important;max-height:none!important;aspect-ratio:210/297}html body .az-expand{display:none!important}";
  }

  function syncOcrSearchSticky() {
    var chrome = document.querySelector(".ocr-sticky-chrome");
    var input = document.getElementById("ocr-search");
    if (!chrome || !input) return;
    var active = Boolean((input.value || "").trim());
    chrome.classList.toggle("is-searching", active);
    document.documentElement.classList.toggle("is-ocr-searching", active);
  }

  function ensureOcrStickyChrome() {
    var chrome = document.querySelector(".ocr-sticky-chrome");
    var zoom = document.querySelector(".ocr-zoom-bar");
    var bar = document.querySelector(".ocr-search-bar");
    var tools = document.querySelector(".ocr-search-tools");
    if (!chrome) {
      var first = bar || tools || zoom;
      if (first && first.parentNode) {
        chrome = document.createElement("div");
        chrome.className = "ocr-sticky-chrome";
        first.parentNode.insertBefore(chrome, first);
      }
    }
    if (chrome) {
      if (bar) chrome.insertBefore(bar, chrome.firstChild);
      if (tools) {
        if (bar) chrome.insertBefore(tools, bar.nextSibling);
        else chrome.appendChild(tools);
      }
      if (zoom && zoom.parentNode === chrome) {
        var row = document.querySelector(".ocr-controls-row");
        if (row) row.appendChild(zoom);
        else if (chrome.parentNode) chrome.parentNode.insertBefore(zoom, chrome.nextSibling);
      }
    }
    syncOcrSearchSticky();
  }

  function ensureStickySearch() {
    ensureOcrStickyChrome();
  }

  document.addEventListener(
    "input",
    function (event) {
      if (event.target && event.target.id === "ocr-search") syncOcrSearchSticky();
    },
    true
  );
  document.addEventListener(
    "click",
    function (event) {
      if (event.target && event.target.id === "clear-search") {
        window.setTimeout(syncOcrSearchSticky, 0);
      }
    },
    true
  );

  function ensureScrollTop() {
    var btn = document.getElementById("scroll-top-btn");
    if (!btn) {
      if (!document.body) return;
      btn = document.createElement("button");
      btn.type = "button";
      btn.className = "scroll-top-btn";
      btn.id = "scroll-top-btn";
      btn.setAttribute("aria-label", "Back to top");
      btn.textContent = "↑";
      document.body.appendChild(btn);
    }
    function innerBoxes() {
      return Array.prototype.slice.call(
        document.querySelectorAll(".pdf-inpage-pages, #ocr-panel")
      );
    }
    function maxInnerScroll() {
      return innerBoxes().reduce(function (max, el) {
        return Math.max(max, el.scrollTop || 0);
      }, 0);
    }
    function shown() {
      var y = window.scrollY || document.documentElement.scrollTop || 0;
      btn.classList.toggle("is-visible", y > 80 || maxInnerScroll() > 16);
    }
    function shownSoon() {
      shown();
      if (window.requestAnimationFrame) window.requestAnimationFrame(shown);
      else window.setTimeout(shown, 16);
    }
    function bindBox(el) {
      if (!el || el.getAttribute("data-pp-scroll-top") === "1") return;
      el.setAttribute("data-pp-scroll-top", "1");
      el.addEventListener("scroll", shownSoon, { passive: true });
    }
    function bindBoxes() {
      innerBoxes().forEach(bindBox);
      shown();
    }
    window.parishPressBindScrollTopBoxes = bindBoxes;
    if (btn.getAttribute("data-pp-bound") !== "inner-2") {
      btn.setAttribute("data-pp-bound", "inner-2");
      var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.addEventListener("scroll", shownSoon, { passive: true });
      document.addEventListener("scroll", shownSoon, { capture: true, passive: true });
      document.addEventListener("wheel", shownSoon, { capture: true, passive: true });
      document.addEventListener("touchmove", shownSoon, { capture: true, passive: true });
      if (window.MutationObserver && document.body) {
        new MutationObserver(bindBoxes).observe(document.body, { childList: true, subtree: true });
      }
      btn.addEventListener("click", function () {
        var behavior = reduce ? "auto" : "smooth";
        window.scrollTo({ top: 0, behavior: behavior });
        innerBoxes().forEach(function (el) {
          el.scrollTop = 0;
          if (el.scrollTo) el.scrollTo({ top: 0, behavior: behavior });
        });
        window.setTimeout(shown, reduce ? 0 : 400);
      });
    }
    bindBoxes();
  }

  var startMegaNow = null;
  var pendingJumpPage = 0;

  window.parishPressScrollPdfToPage = function (pageNum) {
    pendingJumpPage = parseInt(pageNum, 10) || 0;
    function tryScroll() {
      var pagesEl = document.querySelector(".pdf-inpage-pages");
      if (!pagesEl || !pendingJumpPage) return false;
      if (typeof paintPdfPage === "function") paintPdfPage(pendingJumpPage);
      var slot = pagesEl.querySelector('[data-page="' + pendingJumpPage + '"]');
      if (!slot) return false;
      pagesEl.scrollTop = slot.offsetTop;
      return true;
    }
    if (typeof startMegaNow === "function") startMegaNow();
    if (tryScroll()) return;
    var tries = 0;
    function again() {
      if (tryScroll()) return;
      if (tries++ < 80) window.setTimeout(again, 250);
    }
    again();
  };

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = src;
      s.async = true;
      s.onload = function () {
        resolve(src);
      };
      s.onerror = function () {
        reject(new Error("Failed to load " + src));
      };
      document.head.appendChild(s);
    });
  }

  var pdfJsLoading = null;
  function loadPdfJs() {
    if (window.pdfjsLib) {
      window.pdfjsLib.GlobalWorkerOptions.workerSrc = "/assets/pdf.worker.min.js";
      return Promise.resolve(window.pdfjsLib);
    }
    if (pdfJsLoading) return pdfJsLoading;
    var i = 0;
    function next() {
      if (i >= PDFJS_SCRIPTS.length) {
        return Promise.reject(new Error("Could not load PDF.js"));
      }
      var src = PDFJS_SCRIPTS[i++];
      return loadScript(src).catch(next);
    }
    pdfJsLoading = next().then(function () {
      if (!window.pdfjsLib) throw new Error("pdfjsLib missing after load");
      window.pdfjsLib.GlobalWorkerOptions.workerSrc = "/assets/pdf.worker.min.js";
      return window.pdfjsLib;
    });
    return pdfJsLoading;
  }

  function resolvePdfUrl(wrap) {
    if (!wrap) return "";
    var host = wrap.querySelector("[data-pdf-src], #pdf-inpage-viewer, #pdf-mobile-fallback, .pdf-inpage-viewer, .pdf-mobile-fallback");
    var fromData = host && host.getAttribute("data-pdf-src");
    if (fromData) return fromData;
    var iframe = wrap.querySelector("iframe");
    var fromIframe = iframe && iframe.getAttribute("data-pdf-url");
    if (fromIframe) return fromIframe;
    var pdfUrl = (iframe && (iframe.getAttribute("src") || iframe.src)) || "";
    if (pdfUrl && pdfUrl.indexOf("about:blank") !== 0) return pdfUrl;
    var openBtn = document.querySelector(
      '#panel-pdf a[href*=".pdf"], .quiet-links a[href*=".pdf"], .download-link[href], .download-link-top[href], a.pdf-mobile-fallback-btn[href]'
    );
    return (openBtn && (openBtn.getAttribute("href") || openBtn.href)) || "";
  }

  function setStatus(host, text, isError) {
    var el = host.querySelector(".pdf-inpage-status");
    if (!el) return;
    if (!text) {
      el.hidden = true;
      el.textContent = "";
      return;
    }
    el.hidden = false;
    el.textContent = text;
    /* Colour comes from CSS (pp-pdf-toolbar-style / generated pages) so the
       strip matches the teal header; errors get .is-error (amber). */
    el.style.background = "";
    el.classList.toggle("is-error", !!isError);
  }

  function pdfFilename(url) {
    var path = String(url || "").split("?")[0].split("#")[0];
    var name = path.split("/").pop() || "bulletin.pdf";
    try {
      name = decodeURIComponent(name);
    } catch (e) {}
    if (!/\.pdf$/i.test(name)) name = "bulletin.pdf";
    return name;
  }

  var pdfBytesPromises = Object.create(null);
  var pdfBlobCache = Object.create(null);

  function savePdfBlob(blob, filename) {
    var typed = new Blob([blob], {
      type: isPhone() ? "application/octet-stream" : "application/pdf",
    });
    var obj = URL.createObjectURL(typed);
    var tmp = document.createElement("a");
    tmp.href = obj;
    tmp.setAttribute("download", filename);
    tmp.style.display = "none";
    document.body.appendChild(tmp);
    tmp.click();
    document.body.removeChild(tmp);
    window.setTimeout(function () {
      URL.revokeObjectURL(obj);
    }, 60000);
  }

  function bindForceDownload(root) {
    /* Same-origin download="file.pdf" is the save. Do not preventDefault —
       that killed the browser download when the blob was not ready yet. */
    var nodes = (root || document).querySelectorAll("a.pdf-force-download");
    Array.prototype.forEach.call(nodes, function (a) {
      if (!a) return;
      var href = a.getAttribute("href") || "";
      if (!a.getAttribute("download")) a.setAttribute("download", pdfFilename(href));
    });
  }

  function previewMarkup(previewUrl) {
    if (!previewUrl) return "";
    return (
      '<div class="pdf-inpage-page-slot" data-page="1">' +
      '<img class="pdf-first-preview" src="' +
      previewUrl.replace(/"/g, "&quot;") +
      '" alt="" style="display:block;width:100%;height:auto">' +
      "</div>"
    );
  }

  /* Open PDF (left) and Download (right) as proper 44px buttons in the PDF box
     header. Injected once per page from here (not from the generated pages'
     inline CSS) so a deploy alone restyles every existing page. Same teal as
     the site's menu bar; the bar itself is left as it is. */
  function ensureToolbarButtonStyles() {
    if (document.getElementById("pp-pdf-toolbar-style")) return;
    var style = document.createElement("style");
    style.id = "pp-pdf-toolbar-style";
    style.textContent =
      ".pdf-inpage-toolbar .pdf-inpage-backup{display:flex;flex-wrap:nowrap;align-items:center;justify-content:space-between;gap:8px;width:100%}" +
      "html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-open-newtab,html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-force-download{display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-width:44px;min-height:44px;padding:8px 18px;background:#166678;color:#fff;border:2px solid #fff;border-radius:8px;font-weight:700;font-size:1rem;line-height:1.2;text-decoration:none;white-space:nowrap;cursor:pointer}" +
      "html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-open-newtab:hover,html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-force-download:hover{background:#fff;color:#166678}" +
      "html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-open-newtab:focus-visible,html body .pdf-inpage-toolbar .pdf-inpage-backup a.pdf-force-download:focus-visible{outline:3px solid #ffd89a;outline-offset:2px}" +
      "html body .pdf-inpage-viewer .pdf-inpage-status{background:#166678;color:#fff;border-top:1px solid rgba(255,255,255,.2)}" +
      "html body .pdf-inpage-viewer .pdf-inpage-status.is-error{background:#ffd89a;color:#3b1f00;border-top-color:#8a5a00}";
    document.head.appendChild(style);
  }

  function buildViewer(host, pdfUrl) {
    var previewUrl = host.getAttribute("data-pdf-preview") || "";
    ensureToolbarButtonStyles();
    host.classList.add("pdf-inpage-viewer");
    host.setAttribute("data-pdf-src", pdfUrl);
    if (previewUrl) host.setAttribute("data-pdf-preview", previewUrl);
    host.innerHTML =
      '<div class="pdf-inpage-toolbar">' +
      '<div class="pdf-inpage-backup">' +
      '<a class="pdf-open-newtab" href="' +
      pdfUrl.replace(/"/g, "&quot;") +
      '" target="_blank" rel="noopener noreferrer">Open PDF</a>' +
      '<a class="pdf-force-download" href="' +
      pdfUrl.replace(/"/g, "&quot;") +
      '" download="' +
      pdfFilename(pdfUrl).replace(/"/g, "") +
      '">Download</a>' +
      "</div></div>" +
      '<div class="pdf-inpage-status">This file can take a few moments to open.</div>' +
      '<div class="pdf-inpage-pages" role="document" aria-label="Bulletin PDF pages">' +
      previewMarkup(previewUrl) +
      "</div>";
    if (typeof window.parishPressBindScrollTopBoxes === "function") {
      window.parishPressBindScrollTopBoxes();
    }
    fixMobilePdfLinks();
    bindForceDownload(host);
    return host;
  }

  function unloadIframe(wrap) {
    if (!wrap) return;
    wrap.classList.add("is-native-pdf");
    wrap.classList.remove("is-iframe-fallback");
    var iframe = wrap.querySelector("iframe");
    if (iframe) {
      iframe.setAttribute("hidden", "");
      try {
        iframe.removeAttribute("src");
      } catch (e) {}
    }
  }

  function restoreNativeIframe() {
    /* Never put the PDF URL on iframe src. That starts a full download. */
  }

  function overlayPageLinks(page, slot, cssWidth) {
    var unscaled = page.getViewport({ scale: 1 });
    var cssScale = cssWidth / unscaled.width;
    var cssViewport = page.getViewport({ scale: cssScale });
    var layer = slot.querySelector(".pdf-link-layer");
    if (!layer) {
      layer = document.createElement("div");
      layer.className = "pdf-link-layer";
      slot.appendChild(layer);
    }
    layer.innerHTML = "";
    var Util = (window.pdfjsLib && window.pdfjsLib.Util) || null;
    return page.getAnnotations({ intent: "display" }).then(function (annots) {
      (annots || []).forEach(function (annot) {
        if (!annot || String(annot.subtype || annot.annotationType || "") === "") return;
        var isLink = annot.subtype === "Link" || annot.annotationType === 2;
        if (!isLink) return;
        var url = annot.url || annot.unsafeUrl || "";
        if (!url && annot.dest) return;
        if (!url) return;
        if (!/^https?:\/\//i.test(url) && /^www\./i.test(url)) url = "https://" + url;
        if (!/^https?:\/\//i.test(url)) return;
        var rect = annot.rect || [0, 0, 0, 0];
        var viewed = cssViewport.convertToViewportRectangle(rect);
        if (Util && Util.normalizeRect) viewed = Util.normalizeRect(viewed);
        else {
          var x1 = Math.min(viewed[0], viewed[2]);
          var y1 = Math.min(viewed[1], viewed[3]);
          var x2 = Math.max(viewed[0], viewed[2]);
          var y2 = Math.max(viewed[1], viewed[3]);
          viewed = [x1, y1, x2, y2];
        }
        var a = document.createElement("a");
        a.className = "pdf-annot-link";
        a.href = url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        var destination = a.hostname.replace(/^www[.]/i, "");
        if (!destination) return;
        a.title = "Visit " + destination + " (new tab)";
        a.setAttribute("aria-label", a.title);
        a.style.left = Math.max(0, viewed[0]) + "px";
        a.style.top = Math.max(0, viewed[1]) + "px";
        a.style.width = Math.max(18, viewed[2] - viewed[0]) + "px";
        a.style.height = Math.max(18, viewed[3] - viewed[1]) + "px";
        layer.appendChild(a);
      });
    }).catch(function (err) {
      console.warn("PDF link overlay failed", err);
    });
  }

  /* ---- Drawing a page: sizes, retry, tap-to-open fallback -------------
     Kerry (49 pages, 14/12/2026): an Android phone showed an error line
     for page 2 while the status said "PDF fully loaded".
     Every painted page keeps its own canvas, and nothing limited how many
     pages were drawing at once, so a phone's canvas memory could run out
     part-way through the book. A failed page is now released, retried once
     at about 1x, and if that also fails the reader gets a "Tap to open
     this page" button instead of an error. */
  var DESKTOP_MAX_PIXELS = 16000000;
  var PHONE_MAX_PIXELS = 6000000;
  var RETRY_MAX_PIXELS = 1500000;
  /* Phones keep only this many drawn canvases; the rest are freed and
     redrawn when scrolled back into view. */
  var PHONE_KEEP_CANVASES = 10;
  var PHONE_MAX_CONCURRENT = 2;

  function releaseCanvas(slot) {
    var canvases = slot.querySelectorAll("canvas");
    Array.prototype.forEach.call(canvases, function (c) {
      /* Zero size frees the bitmap now, not whenever GC gets round to it. */
      try {
        c.width = 0;
        c.height = 0;
      } catch (e) {}
      if (c.parentNode) c.parentNode.removeChild(c);
    });
  }

  function renderPageToSlot(page, slot, width, opts) {
    var lowRes = !!(opts && opts.lowRes);
    var unscaled = page.getViewport({ scale: 1 });
    var cssWidth = Math.max(240, width || slot.clientWidth || 320);
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    /* Draw at least 2x (max 3x) the box width so text stays sharp on
       ordinary screens and when someone zooms in. At 1x a born-digital
       bulletin (Beragh, 29/11/2026) looked hazy. Cap the canvas so a big
       page cannot exhaust phone memory. The retry draws at about 1x with
       a much smaller cap. */
    var sharp = lowRes ? 1 : Math.min(Math.max(dpr, 2), 3);
    var maxPixels = lowRes ? RETRY_MAX_PIXELS : isMobileView() ? PHONE_MAX_PIXELS : DESKTOP_MAX_PIXELS;
    var area = (cssWidth * sharp) * (cssWidth * sharp * unscaled.height / unscaled.width);
    if (area > maxPixels) sharp = Math.max(0.5, sharp * Math.sqrt(maxPixels / area));
    var scale = (cssWidth / unscaled.width) * sharp;
    var viewport = page.getViewport({ scale: scale });
    /* A retry starts from a released slot (see drawPageWithRetry), so this
       only reuses a canvas on a normal redraw such as a window resize. */
    var canvas = slot.querySelector("canvas") || document.createElement("canvas");
    canvas.width = Math.floor(viewport.width);
    canvas.height = Math.floor(viewport.height);
    canvas.style.width = "100%";
    canvas.style.height = "auto";
    var ctx2d = canvas.getContext("2d", { alpha: false });
    if (!ctx2d) {
      return Promise.reject(new Error("canvas 2d context unavailable"));
    }
    if (!canvas.parentNode) slot.appendChild(canvas);
    slot.style.position = "relative";
    slot.style.width = cssWidth + "px";
    slot.style.maxWidth = "100%";
    slot.style.minHeight = Math.floor(unscaled.height * (cssWidth / unscaled.width)) + "px";
    return page
      .render({ canvasContext: ctx2d, viewport: viewport })
      .promise.then(function () {
        var preview = slot.querySelector(".pdf-first-preview");
        if (preview) preview.remove();
        return overlayPageLinks(page, slot, cssWidth);
      });
  }

  function pdfPageHref(pdfUrl, num) {
    return String(pdfUrl || "").split("#")[0] + "#page=" + num;
  }

  function showTapToOpen(slot, pdfUrl, num) {
    releaseCanvas(slot);
    var layer = slot.querySelector(".pdf-link-layer");
    if (layer && layer.parentNode) layer.parentNode.removeChild(layer);
    var old = slot.querySelector(".pdf-tap-open");
    if (old && old.parentNode) old.parentNode.removeChild(old);
    var a = document.createElement("a");
    a.className = "pdf-tap-open";
    a.href = pdfPageHref(pdfUrl, num);
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = "Tap to open this page";
    a.setAttribute("aria-label", "Tap to open page " + num + " of the PDF in a new tab");
    a.style.cssText =
      "display:flex;align-items:center;justify-content:center;box-sizing:border-box;" +
      "min-height:48px;margin:16px auto;padding:12px 20px;max-width:90%;" +
      "background:#1a6b6b;color:#fff;font:600 16px/1.2 system-ui,sans-serif;" +
      "text-decoration:none;border-radius:8px;text-align:center";
    slot.textContent = "";
    slot.appendChild(a);
    return a;
  }

  /* Draw one page. On failure: free the canvas, retry once at about 1x,
     and if that fails too show a "Tap to open this page" link. Never
     rejects and never leaves an error message in the slot. */
  function drawPageWithRetry(page, slot, width, pdfUrl, num) {
    return renderPageToSlot(page, slot, width)
      .catch(function (err) {
        console.warn("PDF page render failed, retrying at lower resolution", num, err);
        releaseCanvas(slot);
        return renderPageToSlot(page, slot, width, { lowRes: true });
      })
      .then(function () {
        return true;
      })
      .catch(function (err) {
        console.warn("PDF page retry failed, showing tap-to-open link", num, err);
        showTapToOpen(slot, pdfUrl, num);
        return false;
      });
  }

  window.__parishPressPdfDraw = {
    renderPageToSlot: renderPageToSlot,
    drawPageWithRetry: drawPageWithRetry,
    showTapToOpen: showTapToOpen,
    releaseCanvas: releaseCanvas,
  };

  function pdfByteLength(pdfUrl) {
    return fetch(pdfUrl, { method: "HEAD", credentials: "same-origin" }).then(function (res) {
      var len = parseInt(res.headers.get("content-length") || "0", 10);
      if (len > 0) return len;
      return fetch(pdfUrl, {
        credentials: "same-origin",
        headers: { Range: "bytes=0-0" },
      }).then(function (r) {
        var cr = r.headers.get("content-range") || "";
        var m = /\/(\d+)\s*$/.exec(cr);
        if (m) return parseInt(m[1], 10);
        throw new Error("PDF size unknown");
      });
    });
  }

  /* 150 dpi megas: Raphoe ~7 MB, Down & Connor ~16.5 MB. One GET with a
     progress line beats Range-walking (12–20s). Only very large files
     fall back to Range. */
  var WHOLE_FILE_MAX = 24 * 1024 * 1024;

  var pdfProgressListeners = Object.create(null);

  function onPdfProgress(pdfUrl, fn) {
    if (!pdfUrl || typeof fn !== "function") return;
    (pdfProgressListeners[pdfUrl] = pdfProgressListeners[pdfUrl] || []).push(fn);
  }

  function emitPdfProgress(pdfUrl, loaded, total) {
    (pdfProgressListeners[pdfUrl] || []).forEach(function (fn) {
      try { fn(loaded, total); } catch (e) {}
    });
  }

  function formatMb(bytes) {
    var mb = (bytes || 0) / (1024 * 1024);
    return (mb >= 10 ? Math.round(mb) : Math.round(mb * 10) / 10) + " MB";
  }

  function readWithProgress(res, pdfUrl, total) {
    if (!res.body || typeof res.body.getReader !== "function") {
      return res.arrayBuffer().then(function (buf) {
        emitPdfProgress(pdfUrl, buf.byteLength, total || buf.byteLength);
        return buf;
      });
    }
    var reader = res.body.getReader();
    var chunks = [];
    var loaded = 0;
    var lastTick = 0;
    function pump() {
      return reader.read().then(function (step) {
        if (step.done) {
          var out = new Uint8Array(loaded);
          var offset = 0;
          chunks.forEach(function (c) {
            out.set(c, offset);
            offset += c.byteLength;
          });
          emitPdfProgress(pdfUrl, loaded, total || loaded);
          return out.buffer;
        }
        chunks.push(step.value);
        loaded += step.value.byteLength;
        var now = Date.now();
        if (now - lastTick > 150) {
          lastTick = now;
          emitPdfProgress(pdfUrl, loaded, total);
        }
        return pump();
      });
    }
    return pump();
  }

  function prefetchPdfBytes(pdfUrl) {
    if (!pdfUrl) return Promise.reject(new Error("no pdf url"));
    if (pdfBytesPromises[pdfUrl]) return pdfBytesPromises[pdfUrl];
    pdfBytesPromises[pdfUrl] = fetch(pdfUrl, {
      credentials: "same-origin",
      cache: "force-cache",
    }).then(function (res) {
      if (!res.ok) throw new Error("PDF fetch " + res.status);
      var len = parseInt(res.headers.get("content-length") || "0", 10);
      if (len > WHOLE_FILE_MAX) {
        if (res.body && typeof res.body.cancel === "function") {
          try { res.body.cancel(); } catch (e) {}
        }
        throw new Error("PDF too large for whole-file");
      }
      return readWithProgress(res, pdfUrl, len);
    }).then(function (buf) {
      pdfBlobCache[pdfUrl] = new Blob([buf], { type: "application/pdf" });
      return buf;
    });
    return pdfBytesPromises[pdfUrl];
  }

  function fetchWholePdf(pdfjsLib, pdfUrl) {
    return prefetchPdfBytes(pdfUrl).then(function (buf) {
      /* One arrayBuffer — never pass url to getDocument. */
      return pdfjsLib.getDocument({
        data: new Uint8Array(buf),
        disableAutoFetch: true,
        disableStream: true,
      }).promise;
    });
  }

  function openRangePdf(pdfjsLib, pdfUrl, knownLength) {
    /* Custom Range transport — never pass url to getDocument.
       A url+disableStream still starts one un-ranged full GET. */
    var Transport = pdfjsLib.PDFDataRangeTransport;
    if (!Transport) throw new Error("PDFDataRangeTransport missing");
    var start = knownLength > 0 ? Promise.resolve(knownLength) : pdfByteLength(pdfUrl);
    return start.then(function (length) {
      var transport = new Transport(length, new Uint8Array(0));
      transport.requestDataRange = function (begin, end) {
        var self = this;
        fetch(pdfUrl, {
          credentials: "same-origin",
          headers: { Range: "bytes=" + begin + "-" + (end - 1) },
        })
          .then(function (res) {
            if (!res.ok && res.status !== 206) throw new Error("PDF range " + res.status);
            return res.arrayBuffer();
          })
          .then(function (buf) {
            self.onDataRange(begin, new Uint8Array(buf));
          })
          .catch(function (err) {
            console.warn("PDF range chunk failed", begin, end, err);
            throw err;
          });
      };
      return pdfjsLib.getDocument({
        range: transport,
        length: length,
        disableAutoFetch: true,
        disableStream: true,
        disableRange: false,
        rangeChunkSize: 262144,
      }).promise;
    });
  }

  function openPdfDocument(pdfjsLib, pdfUrl) {
    /* Raphoe is ~5 MB. One GET is seconds on normal 4G.
       Range-walking this Ghostscript file was 12–20s. */
    return fetchWholePdf(pdfjsLib, pdfUrl).catch(function (err) {
      console.warn("Whole-file PDF failed, trying Range", err);
      return openRangePdf(pdfjsLib, pdfUrl, 0);
    });
  }

  function startViewer(host, pdfUrl) {
    if (host.getAttribute("data-pdf-started") === "1") return;
    host.setAttribute("data-pdf-started", "1");
    var pagesEl = host.querySelector(".pdf-inpage-pages");
    if (pagesEl && !pagesEl.querySelector(".pdf-first-preview")) pagesEl.innerHTML = "";
    var pdfDoc = null;
    var rendering = Object.create(null);

    function pageWidth() {
      return Math.max(240, Math.floor((pagesEl.clientWidth || host.clientWidth || 320) - 4));
    }

    function ensureSlot(num) {
      var slot = pagesEl.querySelector('[data-page="' + num + '"]');
      if (slot) return slot;
      slot = document.createElement("div");
      slot.className = "pdf-inpage-page-slot";
      slot.dataset.page = String(num);
      pagesEl.appendChild(slot);
      return slot;
    }

    /* On phones at most a couple of pages draw at once. */
    var activeDraws = 0;
    var drawQueue = [];
    function limitedDraw(fn) {
      if (!isMobileView()) return fn();
      return new Promise(function (resolve, reject) {
        function go() {
          activeDraws++;
          var p;
          try {
            p = fn();
          } catch (e) {
            p = Promise.reject(e);
          }
          p.then(resolve, reject).then(function () {
            activeDraws--;
            var next = drawQueue.shift();
            if (next) next();
          });
        }
        if (activeDraws < PHONE_MAX_CONCURRENT) go();
        else drawQueue.push(go);
      });
    }

    /* Phones: free the canvases of pages far from the reader's view so
       memory stays bounded however long the book is. A freed page is
       redrawn when it scrolls back in (the slot keeps its height). */
    function trimFarCanvases() {
      if (!isMobileView() || !pagesEl) return;
      var drawn = Array.prototype.filter.call(
        pagesEl.querySelectorAll("[data-page]"),
        function (s) {
          return s.querySelector("canvas");
        }
      );
      if (drawn.length <= PHONE_KEEP_CANVASES) return;
      var mid = pagesEl.scrollTop + (pagesEl.clientHeight || 0) / 2;
      var keepTop = pagesEl.scrollTop - 200;
      var keepBottom = pagesEl.scrollTop + (pagesEl.clientHeight || 0) + 200;
      drawn.sort(function (x, y) {
        return (
          Math.abs(y.offsetTop + (y.offsetHeight || 0) / 2 - mid) -
          Math.abs(x.offsetTop + (x.offsetHeight || 0) / 2 - mid)
        );
      });
      var excess = drawn.length - PHONE_KEEP_CANVASES;
      for (var i = 0; i < drawn.length && excess > 0; i++) {
        var s = drawn[i];
        var top = s.offsetTop;
        var bottom = top + (s.offsetHeight || 0);
        if (bottom >= keepTop && top <= keepBottom) continue;
        var n = parseInt(s.getAttribute("data-page"), 10);
        if (!n || n === 1 && s.querySelector(".pdf-first-preview")) continue;
        releaseCanvas(s);
        var layer = s.querySelector(".pdf-link-layer");
        if (layer && layer.parentNode) layer.parentNode.removeChild(layer);
        delete rendering[n];
        excess--;
      }
    }
    if (pagesEl && pagesEl.addEventListener) {
      pagesEl.addEventListener(
        "scroll",
        function () {
          if (trimTimer) return;
          trimTimer = window.setTimeout(function () {
            trimTimer = null;
            trimFarCanvases();
          }, 300);
        },
        { passive: true }
      );
    }
    var trimTimer = null;

    function paint(num) {
      if (!pdfDoc || rendering[num]) return rendering[num];
      var slot = ensureSlot(num);
      rendering[num] = pdfDoc
        .getPage(num)
        .then(function (page) {
          return limitedDraw(function () {
            return drawPageWithRetry(page, slot, pageWidth(), pdfUrl, num);
          });
        })
        .catch(function (err) {
          /* getPage itself failed: nothing to retry, so offer the link. */
          console.warn("PDF page load failed", num, err);
          showTapToOpen(slot, pdfUrl, num);
        });
      return rendering[num];
    }

    paintPdfPage = paint;

    refitPaintedPages = function () {
      if (!pdfDoc || !pagesEl) return;
      Object.keys(rendering).forEach(function (k) {
        delete rendering[k];
      });
      var top = pagesEl.scrollTop - 200;
      var bottom = pagesEl.scrollTop + pagesEl.clientHeight + 200;
      var any = false;
      var slots = pagesEl.querySelectorAll("[data-page]");
      Array.prototype.forEach.call(slots, function (slot) {
        var num = parseInt(slot.getAttribute("data-page"), 10);
        if (!num) return;
        var slotTop = slot.offsetTop;
        var slotBottom = slotTop + (slot.offsetHeight || 0);
        if (slotBottom >= top && slotTop <= bottom) {
          any = true;
          paint(num);
        }
      });
      if (!any) paint(1);
    };
    bindPdfRefit();

    function stackAllPages() {
      if (!pdfDoc) return;
      var n;
      for (n = 1; n <= pdfDoc.numPages; n++) ensureSlot(n);
      var boxBefore = pagesEl.clientWidth;
      var hasPreview = pagesEl.querySelector(".pdf-first-preview");
      /* The preview JPEG is only a fast first paint. Always replace it with
         the real page once the PDF is in — it used to stay forever, so page 1
         of every diocese PDF was a 640px blurry picture. */
      var firstPaint = paint(1);
      firstPaint.then(function () {
        setStatus(
          host,
          pdfDoc.numPages + (pdfDoc.numPages === 1 ? " page" : " pages") + " · PDF ready"
        );
        if (!hasPreview && pagesEl.clientWidth && pagesEl.clientWidth !== boxBefore) {
          delete rendering[1];
          return paint(1);
        }
      }).then(function () {
        if (!window.IntersectionObserver) {
          var next = 2;
          function paintNext() {
            if (next > pdfDoc.numPages) return;
            var num = next++;
            paint(num).then(paintNext);
          }
          paintNext();
          return;
        }
        var io = new IntersectionObserver(
          function (entries) {
            entries.forEach(function (entry) {
              if (!entry.isIntersecting) return;
              var num = parseInt(entry.target.getAttribute("data-page"), 10);
              if (num) paint(num);
            });
          },
          { root: pagesEl, rootMargin: "200px 0px", threshold: 0.01 }
        );
        for (n = 2; n <= pdfDoc.numPages; n++) io.observe(ensureSlot(n));
      });
    }

    setStatus(host, "Loading PDF\u2026 This file can take a few moments to open.");
    var loadedAll = false;
    onPdfProgress(pdfUrl, function (loaded, total) {
      if (loadedAll) return;
      if (total > 0) {
        var pct = Math.min(100, Math.floor((loaded / total) * 100));
        setStatus(
          host,
          "Loading PDF\u2026 " + formatMb(loaded) + " of " + formatMb(total) + " (" + pct + "%)"
        );
      } else {
        setStatus(host, "Loading PDF\u2026 " + formatMb(loaded) + " so far");
      }
    });
    var megaPromise = null;
    function beginMega() {
      if (megaPromise) return megaPromise;
      megaPromise = loadPdfJs()
        .then(function (pdfjsLib) {
          return openPdfDocument(pdfjsLib, pdfUrl);
        })
        .then(function (pdf) {
          pdfDoc = pdf;
          loadedAll = true;
          rendering = Object.create(null);
          stackAllPages();
          if (pendingJumpPage) {
            paint(pendingJumpPage);
            var jumpSlot = pagesEl.querySelector('[data-page="' + pendingJumpPage + '"]');
            if (jumpSlot) pagesEl.scrollTop = jumpSlot.offsetTop;
          }
        })
        .catch(function (err) {
          console.warn("PDF.js failed", err);
          setStatus(host, "Could not show the PDF here. Use Open PDF or Download.", true);
          host.setAttribute("data-pdf-started", "0");
          restoreNativeIframe();
          megaPromise = null;
        });
      return megaPromise;
    }
    startMegaNow = beginMega;
    // Parish-only citation hook; reuse the already loaded PDF and its page canvas.
    if (host.closest("#panel-pdf") && document.getElementById("pp-original-pdf-link")) {
      window.parishPressLocatePdfSource = async function (locate) {
        await beginMega();
        if (!pdfDoc) return false;
        return locate(pdfDoc, async function (number) {
          await paint(number);
          var slot = ensureSlot(number);
          return slot.querySelector("canvas") ? slot : null;
        });
      };
    }
    function waitPreview() {
      /* Page 1 is a tiny JPEG. Keep the Loading line up until the whole
         PDF is in — Frank 12/09: people need to know it is still coming. */
      var img = pagesEl && pagesEl.querySelector(".pdf-first-preview");
      if (!img) return Promise.resolve();
      if (img.complete && img.naturalWidth > 0) {
        return Promise.resolve();
      }
      return new Promise(function (resolve) {
        var done = function () {
          resolve();
        };
        img.addEventListener("load", done, { once: true });
        img.addEventListener("error", done, { once: true });
        window.setTimeout(done, 4000);
      });
    }
    /* Start the mega GET immediately (prefetch + one arrayBuffer).
       Page 1 stays the tiny JPEG. Jump-to is ready when the 4–5 MB
       file is in. Drive / 365 hosting is not used. */
    waitPreview();
    beginMega();
  }

  function activateWrap(wrap, pdfUrl) {
    if (!wrap || !pdfUrl) return;
    prefetchPdfBytes(pdfUrl);
    unloadIframe(wrap);
    var host =
      wrap.querySelector(".pdf-inpage-viewer") ||
      wrap.querySelector(".pdf-mobile-fallback") ||
      wrap.querySelector("#pdf-inpage-viewer") ||
      wrap.querySelector("#pdf-mobile-fallback");
    if (!host) {
      host = document.createElement("div");
      wrap.appendChild(host);
    }
    host = buildViewer(host, pdfUrl);
    startViewer(host, pdfUrl);
  }

  function promoteOpenTextLink() {
    var links = document.querySelectorAll(".quiet-links a, a.ocr-open-text");
    Array.prototype.forEach.call(links, function (a) {
      var href = a.getAttribute("href") || "";
      var at = href.indexOf("/bulletins/");
      if (at >= 0 && href.indexOf("github.io") !== -1) {
        a.setAttribute("href", href.slice(at));
        href = a.getAttribute("href") || "";
      }
      if (/\/bulletins\/index\.html(?:$|\?)/.test(href)) {
        var part = (location.pathname.split("/dioceses/")[1] || "").split("/")[0];
        var shortName = part.split("-")[0];
        var dated = (document.title || "").match(/(\d{2})\/(\d{2})\/(\d{4})/);
        if (shortName && dated) {
          a.setAttribute(
            "href",
            "/bulletins/" + shortName + "-" + dated[3] + "-" + dated[2] + "-" + dated[1] + "-ocr.html"
          );
        }
      }
      a.classList.add("ocr-open-text");
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener noreferrer");
      var row = document.querySelector("#panel-ocr .ocr-controls-row");
      if (row && a.parentNode !== row) row.appendChild(a);
    });
  }

  function run() {
    document.querySelectorAll(".az-expand").forEach(function (btn) { btn.remove(); });
    ensureStyles();
    promoteOpenTextLink();
    ensureOcrStickyChrome();
    ensureScrollTop();
    fixMobilePdfLinks();
    document.querySelectorAll("a.download-link-top[href*='.pdf']").forEach(function (a) {
      a.classList.add("pdf-force-download");
      if (!a.getAttribute("download")) {
        a.setAttribute("download", pdfFilename(a.getAttribute("href")));
      }
    });
    bindForceDownload(document);

    document.querySelectorAll(".pdf-frame-wrap").forEach(function (wrap) {
      activateWrap(wrap, resolvePdfUrl(wrap));
    });

    var standalone = document.querySelector("iframe.pdf-frame");
    if (standalone && !standalone.closest(".pdf-frame-wrap")) {
      var pdfUrl =
        standalone.getAttribute("data-pdf-url") ||
        standalone.getAttribute("src") ||
        standalone.src ||
        (document.querySelector(".download-link") || {}).href ||
        "";
      if (!pdfUrl || pdfUrl.indexOf("about:blank") === 0) return;
      document.body.classList.add("is-native-pdf");
      var shell = standalone.parentElement;
      if (shell) shell.classList.add("is-native-pdf");
      try {
        standalone.setAttribute("hidden", "");
        standalone.removeAttribute("src");
      } catch (e) {}
      var host =
        document.getElementById("pdf-inpage-viewer") ||
        document.getElementById("pdf-mobile-fallback") ||
        document.querySelector(".pdf-inpage-viewer") ||
        document.querySelector(".pdf-mobile-fallback");
      if (!host) {
        host = document.createElement("div");
        if (shell) shell.appendChild(host);
        else document.body.appendChild(host);
      }
      prefetchPdfBytes(pdfUrl);
      host = buildViewer(host, pdfUrl);
      startViewer(host, pdfUrl);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
