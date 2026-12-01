/* Parish Press visitor stats — events for GoatCounter (cookie-free).
 * Page views are counted by GoatCounter's own count.js. This file adds:
 *   pdf/<path>      a PDF opened or downloaded (bulletin or mega PDF)
 *   out/<host>      a link out to a parish or diocese website
 *   search/<words>  an OCR text search or parish filter (on Enter / change)
 * Does nothing if count.js is missing or blocked.
 */
(function () {
  "use strict";

  function send(path, title) {
    try {
      if (window.goatcounter && typeof window.goatcounter.count === "function") {
        window.goatcounter.count({ path: path, title: title || path, event: true });
      }
    } catch (e) { /* stats must never break the page */ }
  }

  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a) return;
    var url;
    try { url = new URL(a.getAttribute("href"), location.href); } catch (e) { return; }
    if (/\.pdf$/i.test(url.pathname)) {
      send("pdf" + url.pathname, "PDF: " + (a.textContent || url.pathname).trim().slice(0, 80));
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
})();
