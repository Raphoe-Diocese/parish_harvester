(function () {
  "use strict";
  // Use only the published index. Keep A-Z as the fallback during load.
  const panel = document.getElementById("panel-pdf");
  const index = document.getElementById("parish-page-index");
  const row = panel && panel.querySelector(".az-row");
  if (!row || !index || !window.parishPressScrollPdfToPage || panel.querySelector(".pp-picker")) return;
  let pages;
  try { pages = JSON.parse(index.textContent); } catch (_) { return; }
  const numbers = new Map();
  for (const [key, page] of Object.entries(pages || {})) {
    if (Number.isInteger(page) && page > 0) numbers.set(key.replace(/&amp;/g, "&"), page);
  }
  const names = new Set();
  row.querySelectorAll("[data-az-names]").forEach(button => {
    button.dataset.azNames.split("|").forEach(name => {
      if (name.trim()) names.add(name.trim().replace(/&amp;/g, "&"));
    });
  });
  const picker = document.createElement("div");
  picker.className = "pp-picker";
  const label = document.createElement("label");
  label.htmlFor = "pp-pdf-parish";
  label.textContent = "Go to parish";
  const select = document.createElement("select");
  select.id = label.htmlFor;
  select.add(new Option("Choose a parish in this PDF", ""));
  for (const name of names) {
    if (numbers.has(name)) select.add(new Option(name + " · page " + numbers.get(name), numbers.get(name)));
  }
  if (select.length < 2) return;
  select.addEventListener("change", () => {
    if (!select.value) return;
    window.parishPressScrollPdfToPage(Number(select.value));
    picker.scrollIntoView({block: "start"});
  });
  picker.append(label, select);
  row.before(picker);
  if (select.length === names.size + 1) row.style.display = "none";
})();
