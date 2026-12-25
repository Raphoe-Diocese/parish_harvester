/* Find a parish on the Mass times pages. Works on what is already on the page; asks for the
   parish list only when nothing matches, so a reader is never left at a dead end. */
(function () {
  "use strict";
  var box = document.getElementById("px-find"), found = document.getElementById("px-found");
  var said = document.getElementById("px-said"), rest = document.getElementById("px-rest");
  var late = (location.pathname || "").indexOf("/new-year/") === 0;  // the days after Christmas have pages of their own
  // A link to one diocese (/christmas/#raphoe) opens that part of the list.
  function openPart() {
    var part = null;
    try { part = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { /* not a name */ }
    if (part && part.tagName === "DETAILS") { part.open = true; part.scrollIntoView(); }
  }
  if (location.hash) openPart();
  window.addEventListener("hashchange", openPart);
  if (!box || !found || !rest) return;
  function flat(s) {
    s = String(s || "").toLowerCase().replace(/['’]/g, "");
    try { s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, ""); } catch (e) { /* old phone */ }
    return s.replace(/[^a-z0-9]+/g, " ").trim();
  }
  var cards = [].map.call(rest.querySelectorAll(".px"), function (el) {
    return { el: el, n: el.getAttribute("data-n") || "", k: " " + (el.getAttribute("data-k") || ""), z: " " + (el.getAttribute("data-z") || "") };
  });
  var list = null, turn = 0;
  function score(c, q, words) {
    if (("|" + c.n).indexOf("|" + q) >= 0) return 0;
    if ((" " + c.n.replace(/\|/g, " ")).indexOf(" " + q) >= 0) return 1;
    if (c.k.indexOf(" " + q) >= 0) return 2;
    return words.every(function (w) { return c.k.indexOf(" " + w) >= 0; }) ? 3 : -1;
  }
  function say(text, links) {
    said.textContent = text;
    (links || []).forEach(function (p, i) {
      said.appendChild(document.createTextNode(i ? ", " : " "));
      var a = document.createElement("a"); a.href = p[2]; a.textContent = p[0]; said.appendChild(a);
    });
  }
  function lost() {
    if (rest.querySelector(".dios")) say("No parish found by that name. Try fewer letters, or choose a diocese below.");
    else say("No parish found by that name here. Try fewer letters, or", [["search all of Ireland", "", late ? "/new-year/" : "/christmas/"]]);
  }
  function others(q, mine, shown) {
    function use() {
      if (mine !== turn) return;
      var hits = (list || []).filter(function (p) { return (" " + flat(p[0] + " " + (p[3] || ""))).indexOf(" " + q) >= 0 && !shown[p[2]]; }).slice(0, 6);
      if (!Object.keys(shown).length) {
        if (hits.length) say("No " + (late ? "New Year" : "Christmas") + " times found yet. Open the parish page:", hits);
        else lost();
        rest.hidden = !!hits.length;
      }
    }
    if (list) return use();
    fetch("/assets/parish-find.json").then(function (r) { return r.json(); }).then(function (j) { list = j; use(); }, use);
  }
  function look() {
    var q = flat(box.value), mine = ++turn;
    found.textContent = "";
    if (q.length < 2) { found.hidden = true; rest.hidden = false; say(""); return; }
    var words = q.split(" "), hits = [];
    cards.forEach(function (c) {
      if (c.el.hidden || c.el.closest && c.el.closest("section[hidden]")) return;  // its days are over
      var s = score(c, q, words); if (s >= 0) hits.push([s, c]);
    });
    // A church that stands on no card of its own: the neighbour whose newsletter prints it.
    if (!hits.length) cards.forEach(function (c) { if (c.z.indexOf(" " + q) >= 0) hits.push([4, c]); });
    hits.sort(function (a, b) { return a[0] - b[0] || (a[1].n < b[1].n ? -1 : 1); });
    var shown = {};
    hits.slice(0, 24).forEach(function (h) {
      found.appendChild(h[1].el.cloneNode(true));
      [].forEach.call(h[1].el.querySelectorAll("h3 a"), function (a) { shown[a.getAttribute("href")] = 1; });
    });
    found.hidden = !hits.length; rest.hidden = !!hits.length;
    if (hits.length) say(hits.length === 1 ? "1 parish" : hits.length > 24 ? "First 24 of " + hits.length + " parishes. Keep typing to narrow it." : hits.length + " parishes");
    else others(q, mine, shown);
  }
  var wait;
  box.addEventListener("input", function () { clearTimeout(wait); wait = setTimeout(look, 90); });
  box.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); look(); box.blur(); } });
  if (box.value) look();
})();
