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
  // A directory label can change without changing the parish key in the
  // PDF, e.g. Milford, Rathmullan & Kerrykeel. Match exact file keys only.
  document.querySelectorAll("#pp-this-week a.pp-dl-n").forEach(link => {
    const key = link.pathname.split("/").pop().replace(/[.]html$/, "");
    const name = link.textContent.trim();
    const page = numbers.get(key);
    if (!name || !page || (numbers.has(name) && numbers.get(name) !== page)) return;
    if (![...names].some(existing => numbers.get(existing) === page)) {
      names.add(name);
      numbers.set(name, page);
    }
  });
  const picker = document.createElement("div");
  picker.className = "pp-picker";
  const label = document.createElement("label");
  label.htmlFor = "pp-pdf-parish";
  label.textContent = "Go to parish";
  const select = document.createElement("select");
  select.id = label.htmlFor;
  select.add(new Option("Choose a parish in this PDF", ""));
  for (const name of [...names].sort((a, b) => a.localeCompare(b, "en-IE"))) {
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

// A static issue may stay online for a week. Keep yesterday's notices
// available with their sources, below upcoming events, in Irish local time.
(function () {
  "use strict";
  if (!/^\/events\/[^/]+\/(?:index\.html)?$/.test(location.pathname)) return;
  const clock = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Dublin", year: "numeric", month: "2-digit", day: "2-digit"
  });
  const today = clock.format(new Date()).split("/").reverse().join("");
  if (!/^\d{8}$/.test(today)) return;
  const groups = [];
  for (const heading of document.querySelectorAll("h2")) {
    const date = heading.textContent.match(/(\d{2})\/(\d{2})\/(\d{4})$/);
    const list = heading.nextElementSibling;
    if (date && list && list.classList.contains("parish")) {
      groups.push({ heading, list, past: date[3] + date[2] + date[1] < today });
    }
  }
  if (!groups.some(group => group.past)) return;
  const past = document.createElement("details");
  const title = document.createElement("summary");
  title.textContent = "Past events";
  past.className = "pp-past";
  past.append(title);
  groups[groups.length - 1].list.after(past);
  for (const group of groups) {
    if (group.past) past.append(group.heading, group.list);
  }
  if (groups.every(group => group.past)) {
    const message = document.createElement("p");
    message.textContent = "There are no upcoming events in this list.";
    past.before(message);
  }
})();
