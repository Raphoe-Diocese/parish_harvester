(function () {
  "use strict";
  const fold = document.getElementById("pp-no-newsletter");
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target) return;
    const container = target.closest("details.pp-fold");
    if (container && !container.open) {
      container.open = true;
      target.scrollIntoView();
    }
  }
  window.addEventListener("hashchange", reveal);
  reveal();
  const normal = value => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  let metadata;
  document.querySelectorAll("#pp-this-week details.pp-fold").forEach(group => {
    const items = Array.from(group.querySelectorAll(".pp-dl-list > li, .intro-names > li"));
    // Fetch only when the reader opens a list. A network failure leaves all links usable.
    group.addEventListener("toggle", () => {
      if (!group.open || group.dataset.enriched) return;
      group.dataset.enriched = "1";
      metadata ||= fetch("/assets/parish-find.json", {cache:"no-cache"}).then(r => r.json())
        .then(rows => new Map(rows.map(row => [row[2], row])));
      metadata.then(map => {
        items.forEach((item, i) => {
          const link = item.querySelector("a[href]");
          const row = link && map.get(link.pathname);
          if (!row) return;
          names[i] += " " + normal(row[3] || "");
          if (row[5]) {
            const hint = document.createElement("small");
            hint.textContent = row[5];
            hint.style.cssText = "display:block;flex-basis:100%;color:#45595b;padding-bottom:5px";
            item.appendChild(hint);
          }
        });
        if (input.value) input.dispatchEvent(new Event("input"));
      }).catch(() => {});
    });
    const names = items.map(item => normal(item.textContent + " " +
      (item.querySelector('a[href$="/naomhfionan.html"]') ? "An Fál Carrach" : "")));
    const input = document.createElement("input");
    input.type = "search";
    input.placeholder = "Search by parish name";
    input.setAttribute("aria-label", group === fold ? "Search unavailable parishes" : "Search this week’s newsletters");
    const result = document.createElement("div");
    result.setAttribute("role", "status");
    input.addEventListener("input", () => {
      const q = normal(input.value);
      let found = 0;
      items.forEach((item, i) => {
        item.hidden = !names[i].includes(q);
        if (!item.hidden) found++;
      });
      group.querySelectorAll(".intro-never, .intro-stale").forEach(section => {
        section.hidden = !!q && !section.querySelector("li:not([hidden])");
      });
      result.textContent = found ? "" : "No match in this list.";
      if (!found && fold && group !== fold) {
        const check = document.createElement("button");
        check.type = "button";
        check.textContent = "Check unavailable parishes";
        check.onclick = () => {
          fold.open = true;
          const other = fold.querySelector("input");
          if (other) {
            other.value = input.value;
            other.dispatchEvent(new Event("input"));
          }
          (other || fold.querySelector("summary")).focus();
        };
        result.append(" ", check);
      }
    });
    if (items.length >= 6) group.querySelector("summary").after(input, result);
  });
})();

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
