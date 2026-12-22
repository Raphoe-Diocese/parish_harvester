/* Parish Press share button — bottom-left, small. Phone: the phone's own
 * share sheet. Computer: WhatsApp, Facebook, email, copy link. Counted in
 * GoatCounter as share/<how> when stats are on. */
(function () {
  "use strict";
  if (document.getElementById("pp-share")) return;

  function count(how) {
    try {
      if (typeof window.ppCount === "function") window.ppCount("share/" + how, "Share: " + how);
    } catch (e) { /* never break the page */ }
  }

  // Share the public page, never a confirmation token, search query or fragment.
  var url = location.origin + location.pathname;
  var title = document.title.replace(/\s*\|\s*Parish Press\s*$/, "");

  var css = document.createElement("style");
  css.textContent =
    "#pp-share{position:fixed;left:14px;bottom:14px;z-index:9999;font:600 14px/1 -apple-system,Segoe UI,Roboto,Arial,sans-serif}" +
    // Facebook-style blue with the usual share arrow, so it reads as "Share" at a glance (Frank 07/12/2026).
    "#pp-share>button{display:inline-flex;align-items:center;gap:7px;background:#1877f2;color:#fff;border:0;border-radius:999px;padding:10px 16px 10px 13px;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer;font:inherit}" +
    "#pp-share>button:hover{background:#166fe5}" +
    "#pp-share svg{width:17px;height:17px;flex:none}" +
    "#pp-share-menu .ic{display:inline-block;width:22px;height:22px;border-radius:50%;margin-right:10px;vertical-align:middle;color:#fff;font:700 12px/22px Arial,sans-serif;text-align:center}" +
    "#pp-share-menu{display:none;position:absolute;bottom:46px;left:0;background:#fff;border:1px solid #d5e6e3;border-radius:10px;box-shadow:0 4px 16px rgba(0,0,0,.18);min-width:190px;overflow:hidden}" +
    "#pp-share.open #pp-share-menu{display:block}" +
    "#pp-share-menu a,#pp-share-menu button{display:block;width:100%;text-align:left;padding:11px 14px;color:#16202a;text-decoration:none;background:none;border:0;font:inherit;font-weight:500;cursor:pointer}" +
    "#pp-share-menu a:hover,#pp-share-menu button:hover{background:#eef6f4}" +
    "@media print{#pp-share{display:none}}";
  document.head.appendChild(css);

  var box = document.createElement("div");
  box.id = "pp-share";
  var enc = encodeURIComponent;
  box.innerHTML =
    '<button type="button" aria-haspopup="true" aria-expanded="false">' +
    '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' +
    '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/>' +
    '<line x1="8.6" y1="13.5" x2="15.4" y2="17.5"/><line x1="15.4" y1="6.5" x2="8.6" y2="10.5"/></svg>Share</button>' +
    '<div id="pp-share-menu" role="menu">' +
    '<a role="menuitem" data-how="whatsapp" target="_blank" rel="noopener" href="https://wa.me/?text=' + enc(title + " " + url) + '"><span class="ic" style="background:#25d366">W</span>WhatsApp</a>' +
    '<a role="menuitem" data-how="facebook" target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u=' + enc(url) + '"><span class="ic" style="background:#1877f2">f</span>Facebook</a>' +
    '<a role="menuitem" data-how="email" href="mailto:?subject=' + enc(title) + "&body=" + enc(url) + '"><span class="ic" style="background:#5f6b7a">@</span>Email</a>' +
    '<button type="button" role="menuitem" data-how="copy"><span class="ic" style="background:#1a6b6b">⧉</span>Copy link</button>' +
    "</div>";
  var card = document.getElementById("pp-this-week"), here = document.querySelector("[data-pp-share-here]");
  if (here) {  // a place kept for it on the page: never on top of the words
    box.style.cssText = "position:relative;left:auto;bottom:auto;z-index:auto;width:fit-content";
    here.appendChild(box);
    box.querySelector("button").style.cssText = "box-shadow:none;min-height:44px";
  } else if (card) {
    box.style.cssText = "position:relative;left:auto;bottom:auto;z-index:auto;width:fit-content;margin:8px 0 0";
    card.appendChild(box);
    box.querySelector("button").style.cssText = "background:#eaf3f2;color:#12545d;box-shadow:none;padding:0 12px;min-height:44px";
  } else document.body.appendChild(box);

  var btn = box.querySelector("button");
  btn.addEventListener("click", function () {
    if (navigator.share && /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)) {
      var share = navigator.share;
      share.call(navigator, { title: title, url: url }).then(function () {
        if (!share.__pp) count("phone");
      }, function () {});
      return;
    }
    var open = box.classList.toggle("open");
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  box.addEventListener("click", function (ev) {
    var item = ev.target.closest("[data-how]");
    if (!item) return;
    var how = item.getAttribute("data-how");
    count(how === "copy" ? "copy-link" : how);
    if (how === "copy") {
      var done = function () { item.lastChild.textContent = "Link copied ✓"; };
      if (navigator.clipboard) { navigator.clipboard.writeText(url).then(done, done); } else { done(); }
    }
  });
  document.addEventListener("click", function (ev) {
    if (!box.contains(ev.target)) { box.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); }
  });
})();
