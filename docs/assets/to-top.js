/* Back-to-top arrow (Frank, 30/12/2026: on every page). The newsletter pages have their own, which also scrolls the
   newsletter box, so this one stays away where that is present. */
(function () {
  "use strict";
  function add() {
    if (!document.body || document.querySelector(".scroll-top-btn")) return;
    var style = document.createElement("style");
    style.textContent = ".pp-to-top{position:fixed;right:16px;bottom:20px;z-index:9999;width:46px;height:46px;padding:0;margin:0;border:0;" +
      "border-radius:999px;background:#1a6b6b;color:#fff;font:1.35rem/1 system-ui,sans-serif;cursor:pointer;" +
      "box-shadow:0 4px 14px rgba(17,75,75,.28);display:none}.pp-to-top.is-visible{display:block}" +
      "@media print{.pp-to-top{display:none!important}}";
    document.head.appendChild(style);
    var button = document.createElement("button");
    button.type = "button";
    button.className = "pp-to-top";
    button.setAttribute("aria-label", "Back to top");
    button.textContent = "\u2191";
    document.body.appendChild(button);
    function shown() { button.classList.toggle("is-visible", (window.scrollY || document.documentElement.scrollTop || 0) > 80); }
    window.addEventListener("scroll", shown, { passive: true });
    button.addEventListener("click", function () {
      var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });
    });
    shown();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", add);
  else add();
})();
