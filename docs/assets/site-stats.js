/* Parish Press visitor stats — events for GoatCounter (cookie-free).
 * Page views are counted by GoatCounter's own count.js. This file adds:
 *   pdf/<path>      a PDF opened or downloaded (bulletin or mega PDF)
 *   out/<host>      a link out to a parish or diocese website
 *   search/<words>  an OCR text search or parish filter (on Enter / change)
 * In-depth events (all cookie-free, no personal data, skipped on Do Not Track):
 *   pdf-open/<parish>  pdf-download/<diocese>  text-version/<page>
 *   share/<channel>  find-parish  signup-submit/<diocese>  outreach-click
 *   visitor         sent on the first page of a visit; GoatCounter counts it once per person per visit
 *   engaged-30s|2min|5min  visible-tab time on a page
 *   scroll-50 | scroll-90  how far down a page was read
 * Does nothing if count.js is missing or blocked.
 */
(function () {
  "use strict";

  var queue = [], waiting = null, tries = 0;
  function ready() { return window.goatcounter && typeof window.goatcounter.count === "function"; }
  function flush() {
    tries += 1;
    if (ready()) {
      clearInterval(waiting); waiting = null;
      queue.splice(0).forEach(function (e) {
        try { window.goatcounter.count({ path: e[0], title: e[1] || e[0], event: true }); } catch (x) { /* ignore */ }
      });
    } else if (tries > 20) { clearInterval(waiting); waiting = null; queue = []; }
  }
  function send(path, title) {
    try {
      if (ready()) { window.goatcounter.count({ path: path, title: title || path, event: true }); return; }
      if (queue.length < 20) queue.push([path, title]);  // count.js still loading
      if (!waiting) { tries = 0; waiting = setInterval(flush, 500); }
    } catch (e) { /* stats must never break the page */ }
  }

  var dnt = (navigator.doNotTrack === "1" || window.doNotTrack === "1");
  window.ppCount = dnt ? function () {} : send;
  if (dnt) return;

  // How many people: GoatCounter's own total counts a person again on every page.
  var from = "";
  try { from = document.referrer ? new URL(document.referrer).host : ""; } catch (e) { /* no referrer */ }
  if (from !== location.host) send("visitor", "Visitor");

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
  var fromOutreach = window.__ppOutreach || (/[?&]from=parish-email\b/.test(location.search) ? "1" : "");
  if (fromOutreach) send("outreach-click", "Parish opened the outreach email link");

  var found = false;
  document.addEventListener("focusin", function (ev) {
    if (found || !ev.target || !ev.target.closest || !ev.target.closest(".pp-find")) return;
    found = true; send("find-parish", "Find your parish used");
  }, true);

  document.addEventListener("submit", function (ev) {
    if (ev.target && ev.target.id === "pp-signup-form") send("signup-submit/" + dioceseOf(PATH), "Sign-up submitted " + dioceseOf(PATH));
  }, true);

  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a) return;
    var url;
    try { url = new URL(a.getAttribute("href"), location.href); } catch (e) { return; }
    var label = (a.textContent || "").trim();
    var cls = (a.className || "") + " " + (a.getAttribute("data-share") || "");
    var href = a.getAttribute("href") || "";
    var share = /wa\.me|api\.whatsapp\.com|web\.whatsapp\.com|whatsapp:\/\//i.test(url.href) ? "whatsapp"
      : /facebook\.com\/(?:sharer|share)/i.test(url.href) ? "facebook"
      : /(?:twitter|x)\.com\/(?:intent|share)/i.test(url.href) ? "x"
      : (/^mailto:/i.test(href) && /share/i.test(label + cls)) ? "email"
      : a.getAttribute("data-share") ? slug(a.getAttribute("data-share")) : "";
    // The Share widget owns its own clicks; capture runs before its listener.
    if (share && !a.closest("#pp-share")) {
      if (share === "copy") share = "copy-link";
      send("share/" + share, "Share: " + share);
    }
    if (/text version/i.test(label) || /#(?:pp-)?text/i.test(a.getAttribute("href") || "")) {
      send("text-version/" + (parishOf(PATH) === "other" ? slug(PATH) : parishOf(PATH)), "Text version: " + PATH);
    }
    if (/\.pdf$/i.test(url.pathname)) {
      send("pdf" + url.pathname, "PDF: " + (a.textContent || url.pathname).trim().slice(0, 80));
      var dio = dioceseOf(PATH) !== "other" ? dioceseOf(PATH) : dioceseOf(url.pathname);
      if (a.hasAttribute("download")) send("pdf-download/" + dio, "PDF download " + url.pathname);
      else send("pdf-open/" + (dioceseOf(PATH) !== "other" ? parishOf(PATH) : parishOf(url.pathname)), "PDF open " + url.pathname);
    } else if (url.host && url.host !== location.host && /^https?:$/.test(url.protocol)) {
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

  // Native share button (navigator.share) is wrapped so shares from the phone share sheet count too.
  try {
    if (navigator.share && !navigator.share.__pp) {
      var orig = navigator.share.bind(navigator);
      var wrapped = function (data) {
        var result = orig(data);
        result.then(function () { send("share/phone", "Share: phone share sheet"); }, function () {});
        return result;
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
      if (visible >= st[0] && !fired[st[1]]) { fired[st[1]] = true; send(st[1], "Engaged " + st[1].slice(8)); }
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
      if (!depth[d[1]] && seen / h >= d[0]) { depth[d[1]] = true; send(d[1], "Scrolled " + d[1].slice(7) + "%"); }
    });
    if (depth["scroll-50"] && depth["scroll-90"]) window.removeEventListener("scroll", onScroll);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
})();
