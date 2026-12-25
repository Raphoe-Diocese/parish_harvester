/* Parish Press — quiet seasonal touches that follow the Church calendar.
 *
 * Advent:    First Sunday of Advent → Christmas Eve 16:00 (vigil).
 *            Violet hairline on every page; on the home and Christmas pages a
 *            small Advent wreath with one candle lit per Sunday (third candle
 *            rose, Gaudete Sunday).
 * Christmas: Christmas Eve 16:00 → end of the Baptism of the Lord (the
 *            Sunday after 6 January, as kept in Ireland). Gold hairline; a
 *            small star and "Happy Christmas · Nollaig Shona Daoibh".
 * Otherwise nothing at all. Decided by the visitor's own clock, so it goes
 * on and comes off at the right time without a site rebuild.
 * No animation, no snow; respects print.
 */
(function (root) {
  "use strict";

  function day(y, m, d) { return new Date(y, m - 1, d); }
  function addDays(dt, n) { var x = new Date(dt.getTime()); x.setDate(x.getDate() + n); return x; }

  function adventSunday1(year) {
    var christmas = day(year, 12, 25);
    var back = christmas.getDay() === 0 ? 7 : christmas.getDay();
    return addDays(christmas, -back - 21);
  }

  function baptismOfTheLord(year) {
    var epiphany = day(year, 1, 6);
    var ahead = 7 - epiphany.getDay();
    return addDays(epiphany, ahead === 0 ? 7 : ahead);
  }

  var SUNDAYS = ["First", "Second", "Third", "Fourth"];

  /* -> {season:"advent", week:1..4, label} | {season:"christmas", label} | null */
  function seasonFor(now) {
    var y = now.getFullYear();
    var a1 = adventSunday1(y);
    var vigil = new Date(y, 11, 24, 16, 0, 0);
    if (now >= a1 && now < vigil) {
      var week = Math.min(4, Math.floor((now - a1) / (7 * 864e5)) + 1);
      var label = now.getDay() === 0
        ? SUNDAYS[week - 1] + " Sunday of Advent" + (week === 3 ? " · Gaudete" : "")
        : SUNDAYS[week - 1] + " Week of Advent";
      return { season: "advent", week: week, label: label };
    }
    var end = addDays(baptismOfTheLord(now.getMonth() === 11 ? y + 1 : y), 1);
    var start = now.getMonth() === 11 ? vigil : new Date(y - 1, 11, 24, 16, 0, 0);
    if (now >= start && now < end) {
      var m = now.getMonth(), d = now.getDate(), label = "Christmas Season";
      if (m === 11 && d <= 25) label = "Happy Christmas · Nollaig Shona Daoibh";
      else if (m === 11 && d === 26) label = "St Stephen's Day · Lá Fhéile Stiofáin";
      else if (m === 0 && d === 1) label = "Mary, Mother of God · Happy New Year";
      else if (m === 0 && d === 6) label = "The Epiphany of the Lord · Little Christmas";
      return { season: "christmas", label: label };
    }
    return null;
  }

  function wreath(week) {
    var colours = ["#6b3a87", "#6b3a87", "#d58aa8", "#6b3a87"];
    var xs = [14, 26, 38, 50];
    var out = '<svg width="64" height="30" viewBox="0 0 64 30" aria-hidden="true" focusable="false">' +
      '<ellipse cx="32" cy="25" rx="28" ry="4.5" fill="#2f5d3a"/>' +
      '<ellipse cx="32" cy="24" rx="24" ry="3" fill="#3f7a4c"/>';
    for (var i = 0; i < 4; i++) {
      out += '<rect x="' + (xs[i] - 2.5) + '" y="9" width="5" height="14" rx="1" fill="' + colours[i] + '"/>';
      if (i < week) {
        out += '<ellipse cx="' + xs[i] + '" cy="6" rx="1.8" ry="3" fill="#f2c14e"/>';
      }
    }
    return out + "</svg>";
  }

  var STAR = '<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' +
    '<path fill="#c9a227" d="M12 1.5l2.6 7.1h7.4l-6 4.5 2.3 7.2L12 15.9l-6.3 4.4L8 13.1 2 8.6h7.4z"/></svg>';

  /* A box marked data-until="2026-12-25" is gone the day after, and one marked data-from="2026-12-26" (and hidden) comes that
     day, without a site rebuild. A moment, data-until="2026-12-27T18:00Z", counts to the minute wherever the reader is. */
  function endOld(doc, now) {
    var two = function (n) { return (n < 10 ? "0" : "") + n; };
    var today = now.getFullYear() + "-" + two(now.getMonth() + 1) + "-" + two(now.getDate());
    var all = doc.querySelectorAll ? doc.querySelectorAll("[data-from],[data-until]") : [];
    for (var i = 0; i < all.length; i++) {
      var from = all[i].getAttribute("data-from"), until = all[i].getAttribute("data-until");
      if (until && (until.length > 10 ? now >= new Date(until) : today > until)) all[i].hidden = true;
      else if (from && (from.length > 10 ? now >= new Date(from) : today >= from)) all[i].hidden = false;
    }
  }

  function apply(doc, now) {
    endOld(doc, now || new Date());
    var s = seasonFor(now || new Date());
    if (!s || doc.getElementById("pp-season")) return s;
    var advent = s.season === "advent";
    var css = doc.createElement("style");
    css.id = "pp-season";
    css.textContent =
      "body{border-top:3px solid " + (advent ? "#6b3a87" : "#c9a227") + "}" +
      ".pp-season-ribbon{display:flex;align-items:center;justify-content:center;gap:10px;padding:6px 14px;" +
      "font:500 .92rem/1.3 Georgia,'Times New Roman',serif;letter-spacing:.02em;" +
      (advent ? "background:#f3eef7;color:#4b2a60;border-bottom:1px solid #e2d6ea}"
              : "background:#fbf7ea;color:#6b5410;border-bottom:1px solid #eadfb8}") +
      ".pp-season-ribbon a{color:inherit}" +
      "#christmas-banner{background:" + (advent ? "#4b2a60" : "#7a1f1f") + "!important}" +
      "@media print{body{border-top:0}.pp-season-ribbon{display:none}}";
    doc.head.appendChild(css);

    var path = (doc.location && doc.location.pathname) || "/";
    var showRibbon = path === "/" || /\/index\.html$/.test(path) && path.split("/").length <= 2 || /^\/(christmas|new-year)\//.test(path);
    if (!showRibbon) return s;
    var ribbon = doc.createElement("div");
    ribbon.className = "pp-season-ribbon";
    ribbon.setAttribute("role", "note");
    ribbon.innerHTML = (advent ? wreath(s.week) : STAR) + "<span>" + s.label + "</span>";
    var topbar = doc.getElementById("pp-site-header") || doc.querySelector(".topbar");
    if (topbar && topbar.parentNode) topbar.parentNode.insertBefore(ribbon, topbar.nextSibling);
    else doc.body.insertBefore(ribbon, doc.body.firstChild);
    return s;
  }

  root.ppSeason = { seasonFor: seasonFor, adventSunday1: adventSunday1, baptismOfTheLord: baptismOfTheLord, endOld: endOld };
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () { apply(document); });
    } else {
      apply(document);
    }
  }
})(typeof window !== "undefined" ? window : globalThis);
