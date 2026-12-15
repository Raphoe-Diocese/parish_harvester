(() => {
  "use strict";
  const ctx = JSON.parse(document.getElementById("pp-feedback").dataset.context);
  const names = Object.entries(ctx.names).sort((a, b) => a[1].localeCompare(b[1]));
  const uk = /^\d{4}-\d\d-\d\d$/.test(ctx.week || "") ? ctx.week.split("-").reverse().join("/") : "";
  // Posted field names and the nine "kind" values are unchanged (the deployed Apps Script validates them).
  const KINDS = [
    ["parish", "This is the wrong parish"],
    ["week", "This is the wrong week"],
    ["pages", "Pages are missing"],
    ["broken", "It will not open"],
    ["event", "A Mass time or event is wrong"],
    ["text", "The text version has mistakes"],
    ["source", "I know where it is published"],
    ["other", "Something else"],
  ];
  const NOTE = {
    parish: "Which parish should it be?",
    week: "Which week is it for?",
    pages: "Which pages are missing?",
    broken: "What happened when you tried to open it?",
    event: "What should it say?",
    text: "What is wrong, and on which page?",
    source: "Anything else we should know?",
    other: "Please tell us more",
    correct: "Anything you would like to add?",
  };
  const radio = ([value, label]) =>
    `<label class="pp-opt"><input type="radio" name="kind" value="${value}" required> <span>${label}</span></label>`;
  const dialog = document.createElement("dialog");
  dialog.className = "pp-fb";
  dialog.innerHTML = `
    <form method="post" target="_blank" rel="noopener noreferrer">
      <div class="pp-fb-head"><strong data-title></strong><span data-sub></span></div>
      <small data-intro></small>
      <label class="pp-q" data-parish-row>Which parish is this about?
        <select name="parish" required></select></label>
      <fieldset data-kinds><legend>What is the problem?</legend>
        ${KINDS.map(radio).join("")}
        <p class="pp-sep">Or, if nothing is wrong:</p>
        ${radio(["correct", "This is the right newsletter"])}
      </fieldset>
      <fieldset data-for="source" hidden disabled><legend>Where is it published?</legend>
        <select name="source" required aria-label="Where is it published?">
          <option value="">Choose one</option>
          <option>Parish website</option><option>Facebook</option><option>PDF</option>
          <option>Photo</option><option>In church only</option><option>Other</option>
        </select>
        <label class="pp-q" style="margin-top:.6rem">How often is it published?
          <select name="frequency"><option>Unsure</option><option>Weekly</option>
          <option>Occasionally</option><option>Christmas or Easter</option></select>
        </label>
      </fieldset>
      <fieldset data-for="source event other" hidden disabled>
        <label class="pp-q">Link (optional)
          <input name="link" type="url" pattern="https?://.+" maxlength="500" placeholder="https://"></label>
      </fieldset>
      <label class="pp-q"><span data-note-label>Please tell us more</span> (optional)
        <textarea name="note" rows="3" maxlength="300"></textarea></label>
      <fieldset data-reply hidden disabled>
        <label class="pp-q">Your email, only if you would like a reply (optional)
          <input name="email" type="email" maxlength="120" autocomplete="email" placeholder="name@example.com"></label>
        <small>We use your email only to reply about this report. We delete it within a year.</small>
      </fieldset>
      <small>Only the Parish Press team sees your report. Please do not include personal details. A new tab will confirm that we have received it.</small>
      <div aria-hidden="true" style="position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden"><input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true"></div>
      <div class="pp-actions"><button type="submit" class="pp-send">Send report</button><button type="button" class="pp-cancel">Cancel</button></div>
    </form>`;
  document.body.append(dialog);
  const form = dialog.querySelector("form");
  const text = (selector, value) => { const node = dialog.querySelector(selector); if (node) node.textContent = value; };
  text("[data-title]", ctx.missing ? "Help us find this newsletter" : "Report a problem with this newsletter");
  const only = names.length === 1 && !ctx.mega ? names[0][1] : "";
  text("[data-sub]", [only, uk && "Week of " + uk].filter(Boolean).join(" · "));
  text("[data-intro]", ctx.missing
    ? "If you know where this newsletter is published, please tell us. We will check it before we use it." : "");
  form.action = ctx.endpoint;
  const fields = form.elements;
  const set = (selector, hidden) => { const node = form.querySelector(selector); if (node) node.hidden = hidden; };
  set("[data-parish-row]", !ctx.mega);
  set("[data-kinds]", !!ctx.missing);
  const reply = form.querySelector("[data-reply]");
  if (reply) reply.hidden = reply.disabled = !ctx.reply;
  function toggle() {
    const kind = fields.kind.value;
    for (const part of form.querySelectorAll("[data-for]")) {
      part.hidden = part.disabled = !part.dataset.for.split(" ").includes(kind);
    }
    const label = form.querySelector("[data-note-label]");
    if (label) label.textContent = NOTE[kind] || NOTE.other;
  }
  form.onchange = toggle;
  form.querySelector(".pp-cancel").onclick = () => dialog.close();
  fields.parish.add(new Option("Choose a parish", ""));
  for (const [key, name] of names) {
    const ambiguous = names.some(([k, n]) => k !== key && n === name);
    fields.parish.add(new Option(ambiguous ? name + " (" + key + ")" : name, key));
  }
  const metadata = {};
  for (const name of ["folder", "week", "edition", "view", "page", "token", "pageurl"]) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    form.append(input);
    metadata[name] = input;
  }
  let pageurl = "";
  try { pageurl = location.origin + location.pathname; } catch { /* Not in a browser. */ }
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
      field.value = ({view, page, token, pageurl})[name] ?? ctx[name];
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
    el.className = "pp-fb-open";
    el.textContent = ctx.missing ? "Help us find this newsletter" : "Report a problem";
    el.onclick = () => open(view, panel);
    if (top) {
      // Second trigger just above the PDF box (outside the viewer host, which the viewer script rebuilds).
      el.dataset.ppFeedbackTop = "1";
      const box = panel.querySelector(".pdf-frame-wrap");
      (box || panel).before(el);
    } else if (ctx.mega && panel.id === "ocr-text") {
      el.className += " pp-fb-fixed";
      document.body.append(el);
      document.body.style.paddingBottom = "70px";
    } else panel.after(el);
  }
  const pdf = document.querySelector("#panel-pdf, .pdf-standalone-shell");
  const ocr = document.querySelector("#ocr-panel, #ocr-text");
  if (pdf) button(pdf, "pdf");
  if (pdf && !ctx.mega) button(pdf, "pdf", true);
  if (ocr) button(ocr, "text");
  if (!pdf && !ocr) button(document.querySelector("main, h1") || dialog, "reader");
})();
