/* Parish Press weekly-email sign-up (diocese and parish pages). The box itself and the
 * settings in window.PP_SIGNUP come from scripts/inject_signup_box.py. This file adds:
 *  - a "Did you mean ...?" check for common address typos (never changes anything without a tap)
 *  - the "Nearly done" panel after sending, with "Wrong address?" and "Send it again"
 *  - one small slide-in bar after the reader has scrolled half the page, once per visitor
 *  - funnel counts for GoatCounter, same scheme as share.js / site-stats.js (no personal data):
 *      signup/box-seen  signup/submit  signup/resend  signup/typo-fixed
 */
(function () {
  "use strict";

  // ── Typos ────────────────────────────────────────────────────────────
  var KNOWN = ["gmail.com", "googlemail.com", "hotmail.com", "hotmail.co.uk", "hotmail.ie", "outlook.com", "outlook.ie",
    "yahoo.co.uk", "yahoo.ie", "yahoo.com", "icloud.com", "eircom.net", "live.ie", "live.com", "live.co.uk",
    "msn.com", "me.com", "sky.com", "btinternet.com", "protonmail.com", "proton.me", "gmx.com", "aol.com"];
  // Only these are suggested: the ones Frank named, plus their usual typos.
  var TARGETS = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.co.uk", "yahoo.ie", "icloud.com", "eircom.net", "live.ie"];

  // Edit distance where swapping two neighbouring letters (gmial) counts as one slip.
  function distance(a, b) {
    var d = [], i, j;
    for (i = 0; i <= a.length; i++) { d[i] = [i]; }
    for (j = 0; j <= b.length; j++) { d[0][j] = j; }
    for (i = 1; i <= a.length; i++) {
      for (j = 1; j <= b.length; j++) {
        var cost = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1;
        d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost);
        if (i > 1 && j > 1 && a.charAt(i - 1) === b.charAt(j - 2) && a.charAt(i - 2) === b.charAt(j - 1)) {
          d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
        }
      }
    }
    return d[a.length][b.length];
  }

  /** The address with a likely-mistyped domain fixed, or "" when it looks fine (or we are not sure). */
  function suggestEmail(email) {
    var e = String(email || "").trim();
    var at = e.lastIndexOf("@");
    if (at < 1 || at === e.length - 1) return "";
    var domain = e.slice(at + 1).toLowerCase();
    if (KNOWN.indexOf(domain) >= 0) return "";
    var best = "", bestD = 99;
    TARGETS.forEach(function (t) {
      var d = distance(domain, t);
      // One slip only, so real different domains (hotmail.fr, gmail.ie) are left alone.
      if (d <= 1 && d < bestD) { best = t; bestD = d; }
    });
    return best ? e.slice(0, at + 1) + best : "";
  }

  // ── Storage (private browsing and blocked storage must never break the page) ──
  function getItem(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  function setItem(k, v) { try { window.localStorage.setItem(k, v); return true; } catch (e) { return false; } }

  /** Slide-in rule: scrolled at least half way, not seen before, not signed up, not the /email/ page. */
  function barDue(o) {
    return !!o.scrollable && o.fraction >= 0.5 && !o.seenBefore && !o.signedUp && !o.onEmailPage && !o.boxInView;
  }

  var api = { suggestEmail: suggestEmail, barDue: barDue, distance: distance };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;
  window.ppSignup = api;

  var box = document.getElementById("pp-signup");
  var cfg = window.PP_SIGNUP;
  if (!box || !cfg) return;

  // ── Counting: ppCount (site-stats.js) queues until GoatCounter loads; same fallback as share.js ──
  function count(name, title) {
    try {
      if (window.ppCount) window.ppCount("signup/" + name, title);
      else if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: "signup/" + name, title: title, event: true });
    } catch (e) { /* never break the page */ }
  }
  function $(id) { return document.getElementById(id); }

  var form = $("pp-signup-form"), input = $("pp-signup-email"), msg = $("pp-signup-msg");
  var typo = $("pp-signup-typo"), done = $("pp-signup-done"), note = $("pp-signup-done-note");
  var sending = false, lastEmail = "";
  if (!form || !input) return;
  box.className += (box.className ? " " : "") + "pp-su-js";   // reveals the form (hidden by default for no-JS readers)

  // Seasonal line: only until Epiphany has passed (07/01/2027).
  if (Date.now() < Date.UTC(2027, 0, 7)) { var season = $("pp-signup-season"); if (season) season.hidden = false; }

  // ── Funnel: the box has been on screen ──
  var seen = false;
  function boxSeen() { if (!seen) { seen = true; count("box-seen", "Sign-up: box seen"); } }
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      if (entries.some(function (en) { return en.isIntersecting; })) { boxSeen(); io.disconnect(); }
    }, { threshold: 0.5 });
    io.observe(box);
  } else { boxSeen(); }

  function endpoint() { return window.PP_UPLOAD_ENDPOINT || ""; }
  function failText() { return "Sign-up is not available just now. Please try again later."; }

  function send(email, isResend) {
    var url = endpoint();
    if (!url) { msg.textContent = failText(); return; }
    if (sending) return;
    sending = true;
    lastEmail = email;
    var body = { action: cfg.action || "signup", diocese: cfg.chooser ? $("pp-signup-diocese").value : cfg.diocese, email: email, hp: $("pp-signup-hp").value };
    if (cfg.parish) { body.parish = cfg.parish; body.parish_name = cfg.parish_name; }
    count(isResend ? "resend" : "submit", isResend ? "Sign-up: send again" : "Sign-up: submitted");
    (isResend ? note : msg).textContent = "Sending…";
    fetch(url, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        sending = false;
        if (res.status !== "success") {
          (isResend ? note : msg).textContent = res.message || "Please check the email address.";
          return;
        }
        setItem("pp-signup-done", "1");
        if (res.result === "already") {
          form.hidden = true; done.hidden = true; msg.textContent = "You are already signed up. Thank you!";
          return;
        }
        msg.textContent = "";
        showDone(email);
        if (res.result === "pending") {
          // The server sends one confirm email per address every 10 minutes.
          note.textContent = isResend
            ? "We sent one a few minutes ago. Please look in your junk or spam folder, and if it has not come within 10 minutes tap Send it again."
            : "We sent you a link a few minutes ago, so we have not sent another.";
        } else {
          note.textContent = isResend ? "Sent again. It can take a few minutes to arrive." : "";
        }
      })
      .catch(function () { sending = false; (isResend ? note : msg).textContent = failText(); });
  }

  function showDone(email) {
    form.hidden = true; typo.hidden = true; done.hidden = false;
    $("pp-signup-done-addr").textContent = email;
  }

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var email = input.value.trim();
    msg.textContent = "";
    if (cfg.chooser && !$("pp-signup-diocese").value) { msg.textContent = "Please choose your diocese."; $("pp-signup-diocese").focus(); return; }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) { msg.textContent = "Please check the email address."; input.focus(); return; }
    var fix = suggestEmail(email);
    if (fix) {                              // ask first; nothing is sent or changed yet
      $("pp-signup-typo-addr").textContent = fix;
      $("pp-signup-typo-yes").textContent = "Yes, use " + fix;
      $("pp-signup-typo-yes").onclick = function () {
        count("typo-fixed", "Sign-up: typo fixed");
        input.value = fix; typo.hidden = true; send(fix, false);
      };
      $("pp-signup-typo-no").onclick = function () { typo.hidden = true; send(email, false); };
      typo.hidden = false;
      $("pp-signup-typo-yes").focus();
      return;
    }
    typo.hidden = true;
    send(email, false);
  });
  input.addEventListener("input", function () { typo.hidden = true; });

  $("pp-signup-resend").addEventListener("click", function () { send(lastEmail, true); });
  $("pp-signup-edit").addEventListener("click", function () {
    done.hidden = true; form.hidden = false; msg.textContent = ""; note.textContent = "";
    input.value = lastEmail; input.focus(); if (input.select) input.select();
  });

  // Reading pages already offer an inline form. Never cover the newsletter.
  if (box.hasAttribute && box.hasAttribute("data-inline-only")) return;
  // ── Gentle slide-in: one small bar, once per visitor, no form of its own ──
  if (/^\/email(\/|$)/.test(location.pathname)) return;
  var bar = null;
  var storageOk = setItem("pp-signup-probe", "1");   // no usable storage: never show the bar (we could not keep "once")
  function inView(el) {
    var r = el.getBoundingClientRect();
    return r.bottom > 0 && r.top < (window.innerHeight || 0);
  }
  function onScroll() {
    var doc = document.documentElement;
    var room = Math.max(doc.scrollHeight, document.body ? document.body.scrollHeight : 0) - (window.innerHeight || 0);
    var y = window.pageYOffset || doc.scrollTop || 0;
    var due = barDue({
      scrollable: room > 200, fraction: room > 0 ? y / room : 0,
      seenBefore: getItem("pp-signup-bar") !== null || !storageOk,
      signedUp: getItem("pp-signup-done") !== null, onEmailPage: false, boxInView: inView(box)
    });
    if (due) { window.removeEventListener("scroll", onScroll); showBar(); }
  }
  function showBar() {
    if (!setItem("pp-signup-bar", "1")) return;
    var name = box.getAttribute("data-diocese-name") || "";
    var css = document.createElement("style");
    css.textContent = "#pp-signup-bar{position:fixed;left:50%;bottom:64px;transform:translateX(-50%);width:calc(100% - 24px);max-width:520px;z-index:9998;" +
      "display:flex;align-items:center;gap:8px;background:#fff;border:2px solid #166678;border-radius:10px;padding:8px 8px 8px 14px;" +
      "box-shadow:0 4px 16px rgba(0,0,0,.22);font:600 15px/1.3 -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#16202a;animation:pp-bar-in .3s ease-out}" +
      "#pp-signup-bar span{flex:1}" +
      "#pp-signup-bar button{min-height:44px;min-width:44px;border-radius:6px;font:inherit;cursor:pointer}" +
      "#pp-signup-bar .go{background:#166678;color:#fff;border:0;padding:8px 16px}" +
      "#pp-signup-bar .x{background:none;border:0;color:#166678;font-size:24px;line-height:1}" +
      "@keyframes pp-bar-in{from{transform:translate(-50%,20px);opacity:0}to{transform:translate(-50%,0);opacity:1}}" +
      "@media (prefers-reduced-motion:reduce){#pp-signup-bar{animation:none}}@media print{#pp-signup-bar{display:none}}";
    document.head.appendChild(css);
    bar = document.createElement("div");
    bar.id = "pp-signup-bar";
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Weekly email");
    var text = document.createElement("span");
    var parishName = box.getAttribute("data-parish-name");
    text.textContent = parishName ? "Get " + parishName + "'s newsletter by email every Sunday" : "Get the " + name + " parish newsletters by email every Sunday";
    var go = document.createElement("button");
    go.type = "button"; go.className = "go"; go.textContent = "Sign up";
    var x = document.createElement("button");
    x.type = "button"; x.className = "x"; x.setAttribute("aria-label", "Dismiss"); x.textContent = "×";
    bar.appendChild(text); bar.appendChild(go); bar.appendChild(x);
    document.body.appendChild(bar);
    function close() { if (bar && bar.parentNode) bar.parentNode.removeChild(bar); bar = null; }
    x.addEventListener("click", close);
    go.addEventListener("click", function () {
      close();
      try { box.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (e) { box.scrollIntoView(); }
      if (!form.hidden) input.focus({ preventScroll: true });
    });
  }
  window.addEventListener("scroll", onScroll, { passive: true });
})();
