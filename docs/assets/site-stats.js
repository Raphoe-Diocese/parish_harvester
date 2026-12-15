/* Parish Press visitor stats — events for GoatCounter (cookie-free).
 * Page views are counted by GoatCounter's own count.js. This file adds, and
 * exposes window.ppCount(path, title): ONE queued counter that waits for
 * GoatCounter to load and never silently drops an event (share.js uses it).
 * Button clicks use one naming scheme (the weekly report's "Button clicks"):
 *   share/whatsapp|facebook|copy-link|email|phone   a share button
 *   signup/website                                 a sign-up the server accepted
 *   report/<kind>                                  a reader report (parish, week, pages, ...)
 *   pdf/open  pdf/download                         Open PDF / Download buttons
 * Other events (all cookie-free, no personal data, skipped on Do Not Track):
 *   out/<host>  search/<words>  text-version/<page>  find-parish  outreach-click
 *   engaged-30s|2min|5min  (and /<path>)  visible-tab time on a page
 *   scroll-50 | scroll-90  (and /<path>)  how far down a page was read
 * Older weeks used share/copy, share/native, signup-submit/<diocese>, pdf/<file>,
 * pdf-open/<parish>, pdf-download/<diocese>; scripts/weekly_stats.py still reads them.
 * Does nothing if count.js is missing or blocked.
 */
(function () {
  "use strict";

  var queue = [], waiting = null, startedAt = 0;
  var MAX_QUEUE = 200, GIVE_UP_MS = 180000;
  function ready() { return window.goatcounter && typeof window.goatcounter.count === "function"; }
  function sendNow(e) {
    try { window.goatcounter.count({ path: e[0], title: e[1] || e[0], event: true }); } catch (x) { /* ignore */ }
  }
  function flush() {
    if (ready()) {
      clearInterval(waiting); waiting = null;
      queue.splice(0).forEach(sendNow);
    } else if (Date.now() - startedAt > GIVE_UP_MS) {
      clearInterval(waiting); waiting = null;   // blocked or offline: stop polling
      try { console.warn("Parish Press stats: counter never loaded; " + queue.length + " event(s) not sent"); } catch (x) { /* ignore */ }
    }
  }
  function send(path, title) {
    try {
      if (ready()) {
        if (queue.length) flush();   // keep the order: earlier queued events first
        sendNow([path, title]); return;
      }
      if (queue.length < MAX_QUEUE) queue.push([path, title]);  // count.js still loading
      if (!waiting) { startedAt = Date.now(); waiting = setInterval(flush, 250); }
    } catch (e) { /* stats must never break the page */ }
  }
  // Leaving the page with events still waiting: send them as plain pixel hits.
  function beacon() {
    try {
      if (!queue.length) return;
      var tag = document.querySelector("script[data-goatcounter]");
      var endpoint = tag && tag.getAttribute("data-goatcounter");
      if (!endpoint) return;
      queue.splice(0).forEach(function (e) {
        var img = new Image();
        img.src = endpoint + "?p=" + encodeURIComponent(e[0]) + "&e=true&t=" + encodeURIComponent(e[1] || e[0]) +
          "&r=" + encodeURIComponent(document.referrer || "") + "&rnd=" + Math.random().toString(36).slice(2, 8);
      });
    } catch (e) { /* ignore */ }
  }
  window.addEventListener("pagehide", beacon);
  window.addEventListener("load", function () { if (queue.length) flush(); });

  var dnt = (navigator.doNotTrack === "1" || window.doNotTrack === "1");
  window.ppCount = dnt ? function () {} : send;
  if (dnt) return;

  var PATH = location.pathname.replace(/\/index\.html$/, "/").slice(0, 80);
  function slug(s) { return String(s || "").toLowerCase().replace(/\.[a-z0-9]+$/, "").replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "other"; }
  function dioceseOf(pathname) {
    var m = /^\/(?:dioceses|parishes|christmas|events)\/([a-z0-9_-]+)/i.exec(pathname || "");
    return m ? m[1].toLowerCase() : "other";
  }
  function parishOf(pathname) {
    var m = /^\/parishes\/[a-z0-9_-]+\/([^/]+?)(?:\.html)?\/?$/i.exec(pathname || "");
    if (m && m[1] !== "index") return slug(m[1]);
    var parts = String(pathname || "").split("/").filter(Boolean);
    return slug(parts[parts.length - 1] || "other");
  }
  // Both the total and the per-page variant, so the report has exact totals
  // and the pages behind them.
  function sendBoth(name, title) { send(name, title); send(name + PATH, title + " " + PATH); }

  var fromOutreach = window.__ppOutreach || (/[?&]from=parish-email\b/.test(location.search) ? "1" : "");
  if (fromOutreach) send("outreach-click", "Parish opened the outreach email link");

  var found = false;
  document.addEventListener("focusin", function (ev) {
    if (found || !ev.target || !ev.target.closest || !ev.target.closest(".pp-find")) return;
    found = true; send("find-parish", "Find your parish used");
  }, true);

  // Sign-up: count it when the server accepts it (not on the click, not on an error),
  // by watching the page's own sign-up request. "already signed up" is not a new sign-up.
  try {
    if (window.fetch && !window.fetch.__pp) {
      var origFetch = window.fetch;
      var wrappedFetch = function (input, init) {
        var p = origFetch.apply(this, arguments);
        try {
          var body = init && init.body;
          if (typeof body === "string" && /"action"\s*:\s*"signup"/.test(body)) {
            p.then(function (r) { return r.clone().json(); }).then(function (res) {
              if (res && res.status === "success" && res.result !== "already") send("signup/website", "Sign-up: website");
            }).catch(function () { /* the page shows its own error */ });
          }
        } catch (e) { /* ignore */ }
        return p;
      };
      wrappedFetch.__pp = true;
      window.fetch = wrappedFetch;
    }
  } catch (e) { /* ignore */ }

  // Reader report: the dialog form is made at runtime by reader-feedback.js, so listen on
  // the document and recognise it by its fields. "submit" only fires once the browser's
  // own checks pass; the hidden "website" trap field must be empty (not a bot).
  document.addEventListener("submit", function (ev) {
    var f = ev.target;
    if (!f || !f.elements || !f.elements.kind || !f.elements.parish) return;
    if (f.elements.website && f.elements.website.value) return;
    var kind = slug(f.elements.kind.value || "sent");
    send("report/" + kind, "Reader report: " + kind);
  }, true);

  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a) return;
    var url;
    try { url = new URL(a.getAttribute("href"), location.href); } catch (e) { return; }
    var label = (a.textContent || "").trim();
    var cls = (a.className || "") + " " + (a.getAttribute("data-share") || "");
    var href = a.getAttribute("href") || "";
    var inShareBox = !!(a.closest && a.closest("#pp-share"));   // share.js counts its own menu
    var share = /wa\.me|api\.whatsapp\.com|web\.whatsapp\.com|whatsapp:\/\//i.test(url.href) ? "whatsapp"
      : /facebook\.com\/(?:sharer|share)/i.test(url.href) ? "facebook"
      : /(?:twitter|x)\.com\/(?:intent|share)/i.test(url.href) ? "x"
      : (/^mailto:/i.test(href) && /share/i.test(label + cls)) ? "email"
      : a.getAttribute("data-share") ? slug(a.getAttribute("data-share")) : "";
    if (share === "copy") share = "copy-link";
    if (share && !inShareBox) send("share/" + share, "Share: " + share);
    if (/text version/i.test(label) || /#(?:pp-)?text/i.test(a.getAttribute("href") || "")) {
      send("text-version/" + (parishOf(PATH) === "other" ? slug(PATH) : parishOf(PATH)), "Text version: " + PATH);
    }
    var isOpenBtn = a.classList && a.classList.contains("pdf-open-newtab");
    var isDownloadBtn = a.classList && a.classList.contains("pdf-force-download");
    if (isOpenBtn || isDownloadBtn || /\.pdf$/i.test(url.pathname)) {
      if (isDownloadBtn || (!isOpenBtn && a.hasAttribute("download"))) send("pdf/download", "PDF download");
      else send("pdf/open", "PDF open");
    } else if (!share && url.host && url.host !== location.host && /^https?:$/.test(url.protocol)) {
      send("out/" + url.host, "Link out: " + url.host);
    }
  }, true);

  var lastSearch = "";
  function searched(input) {
    var words = (input.value || "").trim().toLowerCase().replace(/\s+/g, " ").slice(0, 60);
    if (words.length < 2 || words === lastSearch) return;
    lastSearch = words;
    var kind = /filter parishes/i.test(input.getAttribute("placeholder") || "") ? "filter" : "search";
    send(kind + "/" + words, (kind === "filter" ? "Parish filter: " : "Text search: ") + words);
  }
  document.addEventListener("change", function (ev) {
    if (ev.target && ev.target.matches && ev.target.matches('input[type="search"]')) searched(ev.target);
  }, true);
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter" && ev.target && ev.target.matches && ev.target.matches('input[type="search"]')) searched(ev.target);
  }, true);

  // Native share (phone share sheet) is wrapped so a finished share counts as share/phone.
  try {
    if (navigator.share && !navigator.share.__pp) {
      var orig = navigator.share.bind(navigator);
      var wrapped = function (data) {
        var p = orig(data);
        if (p && p.then) p.then(function () { send("share/phone", "Share: phone"); }, function () { /* cancelled */ });
        return p;
      };
      wrapped.__pp = true;
      navigator.share = wrapped;
    }
  } catch (e) { /* ignore */ }

  // Engagement: one event per threshold, only counting seconds the tab is visible.
  var visible = 0, tick = null, fired = {};
  var STEPS = [[30, "engaged-30s"], [120, "engaged-2min"], [300, "engaged-5min"]];
  function onTick() {
    if (document.visibilityState !== "visible") return;
    visible += 1;
    STEPS.forEach(function (st) {
      if (visible >= st[0] && !fired[st[1]]) { fired[st[1]] = true; sendBoth(st[1], "Engaged " + st[1].slice(8)); }
    });
    if (visible >= 300 && tick) { clearInterval(tick); tick = null; }
  }
  tick = setInterval(onTick, 1000);

  // Scroll depth: 50% and 90% of the page, once each.
  var depth = {};
  function onScroll() {
    var h = Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0);
    var seen = (window.pageYOffset || document.documentElement.scrollTop || 0) + (window.innerHeight || 0);
    if (h < (window.innerHeight || 0) * 1.3) return; // short page: nothing to scroll
    [[0.5, "scroll-50"], [0.9, "scroll-90"]].forEach(function (d) {
      if (!depth[d[1]] && seen / h >= d[0]) { depth[d[1]] = true; sendBoth(d[1], "Scrolled " + d[1].slice(7) + "%"); }
    });
    if (depth["scroll-50"] && depth["scroll-90"]) window.removeEventListener("scroll", onScroll);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
})();
