(() => {
  "use strict";
  const ctx = JSON.parse(document.getElementById("pp-feedback").dataset.context);
  const names = Object.entries(ctx.names).sort((a, b) => a[1].localeCompare(b[1]));
  const dialog = document.createElement("dialog");
  dialog.style.cssText = "width:min(24rem,90vw);padding:1rem;border:1px solid #166678;border-radius:12px;box-sizing:border-box;color:#153837;background:white";
  dialog.innerHTML = `
    <form method="post" target="_blank" rel="noopener noreferrer" style="display:grid;gap:.7rem">
      <strong data-title></strong>
      <label>Parish <select name="parish" required></select></label>
      <label>What would you like to tell us?
        <select required name="kind">
          <option value="">Choose an option</option>
          <option value="correct">✓ Right parish and week</option>
          <option value="parish">Wrong parish</option>
          <option value="week">Wrong week</option>
          <option value="broken">Won’t open</option>
          <option value="pages">Missing pages</option>
          <option value="text">Text is wrong</option>
          <option value="event">Mass time or event is wrong</option>
          <option value="source">I know where to find it</option>
          <option value="other">Something else</option>
        </select>
      </label>
      <fieldset hidden disabled><legend>Where is it published?</legend>
        <select name="source" required aria-label="Source">
          <option value="">Choose a source</option>
          <option>Parish website</option><option>Facebook</option><option>PDF</option>
          <option>Photo</option><option>In church only</option><option>Other</option>
        </select>
        <label>How often?
          <select name="frequency"><option>Unsure</option><option>Weekly</option>
          <option>Occasionally</option><option>Christmas or Easter</option></select>
        </label>
      </fieldset>
      <label>Public link (optional)<input name="link" type="url" pattern="https?://.+" maxlength="500" placeholder="https://"></label>
      <label>Details (optional)<textarea name="note" rows="2" maxlength="300"></textarea></label>
      <small>Private review by Parish Press via Google. Please leave out personal details. A new tab will confirm receipt.</small>
      <div aria-hidden="true" style="position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden"><input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true"></div>
      <button type="submit">Send feedback</button><button type="button">Cancel</button>
    </form>`;
  document.body.append(dialog);
  const form = dialog.querySelector("form");
  const title = dialog.querySelector("[data-title]");
  if (title) title.textContent = ctx.missing ? "Help us find this newsletter" : "Report a problem with this newsletter";
  form.action = ctx.endpoint;
  const fields = form.elements;
  const source = form.querySelector("fieldset");
  const toggle = () => { source.disabled = source.hidden = fields.kind.value !== "source"; };
  fields.kind.onchange = toggle;
  form.querySelector('button[type="button"]').onclick = () => dialog.close();
  fields.parish.add(new Option("Choose a parish", ""));
  for (const [key, name] of names) {
    const ambiguous = names.some(([k, n]) => k !== key && n === name);
    fields.parish.add(new Option(ambiguous ? name + " (" + key + ")" : name, key));
  }
  for (const control of form.querySelectorAll("select, input:not([name=website]), textarea, button")) {
    control.style.cssText = "display:block;width:100%;min-height:44px;font:inherit;box-sizing:border-box";
  }
  const metadata = {};
  for (const name of ["folder", "week", "edition", "view", "page", "token"]) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    form.append(input);
    metadata[name] = input;
  }
  let token;
  try { token = crypto.randomUUID(); } catch { /* Older browsers. */ }
  if (!token) {
    const hex = n => Array.from({length: n}, () => Math.floor(Math.random() * 16).toString(16)).join("");
    token = [hex(8), hex(4), "4" + hex(3), "8" + hex(3), hex(12)].join("-");
  }
  try {
    token = sessionStorage.getItem("pp-feedback-token") || token;
    sessionStorage.setItem("pp-feedback-token", token);
  } catch { /* Storage is optional. */ }
  function open(view, panel) {
    form.reset();
    let page = "", key = ctx.mega ? "" : names[0][0];
    if (ctx.mega && view === "pdf") {
      const box = panel.querySelector(".pdf-inpage-pages");
      if (box && box.clientHeight) {
        const centre = box.getBoundingClientRect().top + box.clientHeight / 2;
        const slot = [...box.querySelectorAll("[data-page]")].find(el => {
          const rect = el.getBoundingClientRect();
          return rect.top <= centre && rect.bottom >= centre;
        });
        if (slot) page = slot.dataset.page;
        const hits = Object.keys(ctx.ranges).filter(k => {
          const [a, b] = ctx.ranges[k];
          return page && a <= Number(page) && Number(page) <= b;
        });
        if (hits.length === 1) key = hits[0];
      }
    } else if (ctx.mega && view === "text") {
      const top = Math.max(0, panel.getBoundingClientRect().top);
      const current = [...panel.querySelectorAll("[data-parish-name]")].filter(
        el => el.getBoundingClientRect().top <= top + 50).pop();
      const hits = names.filter(([, n]) => current && n === current.dataset.parishName);
      if (hits.length === 1) key = hits[0][0];
    }
    for (const [name, field] of Object.entries(metadata)) {
      field.value = ({view, page, token})[name] ?? ctx[name];
    }

    fields.parish.value = key;
    fields.kind.value = ctx.missing ? "source" : "";
    toggle();
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  function button(panel, view, top) {
    const el = document.createElement("button");
    el.type = "button";
    el.textContent = ctx.missing ? "Help us find this newsletter" : "Report a problem";
    el.style.cssText = "min-height:44px;margin:.4rem;padding:.5rem .9rem;background:white;color:#14606b;border:1px solid;border-radius:8px;font:inherit;cursor:pointer";
    el.onclick = () => open(view, panel);
    if (top) {
      // Second trigger just above the PDF box (outside the viewer host, which the viewer script rebuilds).
      el.dataset.ppFeedbackTop = "1";
      el.style.display = "block";
      const box = panel.querySelector(".pdf-frame-wrap");
      (box || panel).before(el);
    } else if (ctx.mega && panel.id === "ocr-text") {
      el.style.cssText += ";position:fixed;bottom:6px;left:8px;z-index:5;display:block;font:15px sans-serif";
      document.body.append(el);
      document.body.style.paddingBottom = "70px";
    } else panel.after(el);
  }
  // The page of a parish whose newsletter we never had asks for help in its own words: the button stands there.
  const spot = document.getElementById("pp-tell-us");
  if (spot) {
    button(spot, "reader");
    const here = spot.nextElementSibling;
    here.textContent = "Tell us where it is";
    here.style.margin = "0 0 14px";
    spot.remove();
    return;
  }
  const pdf = document.querySelector("#panel-pdf, .pdf-standalone-shell");
  const ocr = document.querySelector("#ocr-panel, #ocr-text");
  if (pdf) button(pdf, "pdf");
  if (pdf && !ctx.mega) button(pdf, "pdf", true);
  if (ocr) button(ocr, "text");
  if (!pdf && !ocr) button(document.querySelector("main") || document.querySelector("h1") || dialog, "reader");
})();
