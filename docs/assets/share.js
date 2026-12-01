/* Parish Press share button — bottom-left, small. Phone: the phone's own
 * share sheet. Computer: WhatsApp, Facebook, email, copy link. Counted in
 * GoatCounter as share/<how> when stats are on. */
(function () {
  "use strict";
  if (document.getElementById("pp-share")) return;

  function count(how) {
    try {
      if (window.goatcounter && window.goatcounter.count) {
        window.goatcounter.count({ path: "share/" + how, title: "Share: " + how, event: true });
      }
    } catch (e) { /* never break the page */ }
  }

  var url = location.href.split("#")[0];
  var title = document.title.replace(/\s*\|\s*Parish Press\s*$/, "");

  var css = document.createElement("style");
  css.textContent =
    "#pp-share{position:fixed;left:14px;bottom:14px;z-index:9999;font:600 14px/1 -apple-system,Segoe UI,Roboto,Arial,sans-serif}" +
    "#pp-share>button{background:#1a6b6b;color:#fff;border:0;border-radius:999px;padding:10px 14px;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer}" +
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
    '<button type="button" aria-haspopup="true" aria-expanded="false">Share</button>' +
    '<div id="pp-share-menu" role="menu">' +
    '<a role="menuitem" data-how="whatsapp" target="_blank" rel="noopener" href="https://wa.me/?text=' + enc(title + " " + url) + '">WhatsApp</a>' +
    '<a role="menuitem" data-how="facebook" target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u=' + enc(url) + '">Facebook</a>' +
    '<a role="menuitem" data-how="email" href="mailto:?subject=' + enc(title) + "&body=" + enc(url) + '">Email</a>' +
    '<button type="button" role="menuitem" data-how="copy">Copy link</button>' +
    "</div>";
  document.body.appendChild(box);

  var btn = box.querySelector("button");
  btn.addEventListener("click", function () {
    if (navigator.share && /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)) {
      navigator.share({ title: title, url: url }).then(function () { count("phone"); }, function () {});
      return;
    }
    var open = box.classList.toggle("open");
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  box.addEventListener("click", function (ev) {
    var item = ev.target.closest("[data-how]");
    if (!item) return;
    var how = item.getAttribute("data-how");
    count(how);
    if (how === "copy") {
      var done = function () { item.textContent = "Link copied ✓"; };
      if (navigator.clipboard) { navigator.clipboard.writeText(url).then(done, done); } else { done(); }
    }
  });
  document.addEventListener("click", function (ev) {
    if (!box.contains(ev.target)) { box.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); }
  });
})();
