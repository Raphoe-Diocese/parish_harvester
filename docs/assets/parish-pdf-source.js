/* A citation cue above the original PDF canvas, never an annotation in the file. */
(() => {
  const panel = document.getElementById("panel-pdf");
  const original = document.querySelector("#pp-original-pdf-link a");
  if (!panel || !original) return;

  const word = /[\p{L}\p{M}]+|[\p{N}]+/gu;
  const token = (s) => s.normalize("NFC").toLowerCase();
  const tokens = (s) => [...s.matchAll(word)];
  const status = document.createElement("p");
  status.className = "pp-pdf-source-status";
  status.setAttribute("role", "status");
  status.hidden = true;
  panel.prepend(status);

  let generation = 0;
  function clearCue() {
    generation++;
    panel.querySelectorAll(".pp-pdf-source-box").forEach((box) => box.remove());
    status.hidden = true;
    status.textContent = "";
  }
  function message(text) {
    status.textContent = text;
    status.hidden = !text;
  }

  async function find(pdf, wanted, context, active) {
    // Limit work on unusual parish files; don't claim uniqueness if not all pages were checked.
    if (pdf.numPages > 24) return null;
    const needle = context.length ? context : wanted;
    const offset = context.length ? context.findIndex((_, i) => wanted.every((w, j) => w === context[i + j])) : 0;
    if (offset < 0 || (context.length &&
        context.some((_, i) => i !== offset && wanted.every((w, j) => w === context[i + j])))) return null;
    let found;
    for (let number = 1; number <= pdf.numPages; number++) {
      if (!active()) return null;
      const page = await pdf.getPage(number);
      const content = await page.getTextContent();
      const indexed = content.items.flatMap((item, index) =>
        tokens(item.str || "").map((w) => ({
          index, start: w.index, end: w.index + w[0].length, key: token(w[0]),
        })));
      for (let i = 0; i + needle.length <= indexed.length; i++) {
        if (!needle.every((w, j) => w === indexed[i + j].key)) continue;
        if (found) return null;
        found = { page, content, hit: indexed.slice(i + offset, i + offset + wanted.length) };
      }
    }
    return found || null;
  }

  async function geometry(slot, page, content, hit) {
    const canvas = slot.querySelector("canvas");
    const viewport = page.getViewport({ scale: canvas.clientWidth / page.getViewport({ scale: 1 }).width });
    const layer = document.createElement("div");
    layer.className = "pp-pdf-source-text";
    layer.setAttribute("aria-hidden", "true");
    layer.style.setProperty("--scale-factor", viewport.scale);
    slot.append(layer);
    const divs = [];
    try {
      await window.pdfjsLib.renderTextLayer({
        textContentSource: content, container: layer, viewport, textDivs: divs,
      }).promise;
      const ranges = [];
      for (const { index, start, end } of hit) {
        const last = ranges[ranges.length - 1];
        if (last?.index === index) last.end = end;
        else ranges.push({ index, start, end });
      }
      const origin = canvas.getBoundingClientRect();
      const result = [];
      if (!(origin.width > 0 && origin.height > 0)) return [];
      for (const { index, start, end } of ranges) {
        const node = divs[index]?.firstChild;
        if (!node || node.nodeType !== Node.TEXT_NODE || end > node.length) return [];
        const range = document.createRange();
        range.setStart(node, start);
        range.setEnd(node, end);
        const box = range.getBoundingClientRect();
        if (!box.width || !box.height || box.left < origin.left - 2 || box.right > origin.right + 2 ||
            box.top < origin.top - 2 || box.bottom > origin.bottom + 2) return [];
        const last = result[result.length - 1];
        if (last) {
          const line = Math.max(last.height, box.height);
          const down = box.top - last.top;
          // Reject matches accidentally formed across unrelated columns/blocks.
          if (down < -line || down > line * 3 ||
              (Math.abs(down) < line / 2 && Math.abs(box.left - last.right) > line * 4)) return [];
        }
        result.push(box);
      }
      return result.map((box) => ({
        left: (box.left - origin.left) / origin.width * 100,
        top: (box.top - origin.top) / origin.height * 100,
        width: box.width / origin.width * 100,
        height: box.height / origin.height * 100,
      }));
    } finally {
      layer.remove();
    }
  }

  let stopWatching = () => {};
  const seen = new Set();
  let currentCitation;
  const pdfBox = () => panel.querySelector(".pdf-inpage-pages");

  function visiblePdfArea(box) {
    if (!box) return null;
    const rect = box.getBoundingClientRect();
    const wrap = box.closest(".pdf-frame-wrap")?.getBoundingClientRect();
    const top = Math.max(0, rect.top, wrap?.top ?? 0);
    const bottom = Math.min(innerHeight, rect.bottom, wrap?.bottom ?? innerHeight);
    return bottom - top >= 80 ? (top + bottom) / 2 : null;
  }

  async function showQuote(hash, snippet, automatic) {
    clearCue();
    currentCitation = location.search + hash;
    const id = generation;
    const wanted = snippet.length <= 700 ? tokens(snippet).map((w) => token(w[0])) : [];
    const sourceBlock = new URLSearchParams(location.search).get("pdf_context") || "";
    if (sourceBlock.length > 700) return;
    const context = tokens(sourceBlock).map((w) => token(w[0]));
    if ((sourceBlock && !context.length) || !wanted.length || typeof window.parishPressLocatePdfSource !== "function") return;
    if (!automatic) {
      history.pushState(null, "", "#panel-pdf");
      panel.scrollIntoView({ block: "start" });
    }
    const active = () => generation === id && location.hash === (automatic ? hash : "#panel-pdf");
    if (!automatic) message("Looking for the cited wording in the original PDF…");
    let success;
    try {
      success = await window.parishPressLocatePdfSource(async (pdf, paint) => {
        const match = await find(pdf, wanted, context, active);
        if (!match || !active()) return false;
        const slot = await paint(match.page.pageNumber);
        if (!slot || !active()) return false;
        const boxes = await geometry(slot, match.page, match.content, match.hit);
        if (!boxes.length || !active()) return false;
        const scroller = pdfBox();
        const desiredY = visiblePdfArea(scroller);
        if (automatic && desiredY === null) return false;
        let first;
        for (const bounds of boxes) {
          const box = document.createElement("span");
          box.className = "pp-pdf-source-box";
          box.setAttribute("aria-hidden", "true");
          for (const [k, v] of Object.entries(bounds)) box.style[k] = v + "%";
          slot.append(box);
          first ||= box;
        }
        // On scroll-up, move the PDF inside its viewer, never move the whole web page.
        if (desiredY !== null) {
          const rect = first.getBoundingClientRect();
          scroller.scrollTop += rect.top + rect.height / 2 - desiredY;
        } else if (!automatic) {
          first.scrollIntoView({ block: "center", behavior: "instant" });
        }
        return true;
      });
    } catch (e) {
      // The unmarked original stays usable if the text layer is unavailable.
    }
    if (active() && !automatic) message(success ? "" : "No exact match could be highlighted in this PDF. You can still check the original below.");
  }

  function openQuote(event) {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const excerpt = new URLSearchParams(location.search).get("find") || "";
    const hash = location.hash;
    if (!excerpt || !/^#pp-source-\d+$/.test(hash) ||
        typeof window.parishPressLocatePdfSource !== "function") return;
    event.preventDefault();
    stopWatching();
    seen.add(location.search + hash);
    showQuote(hash, excerpt, false);
  }

  function armOnScroll(block) {
    const hash = location.hash;
    const key = location.search + hash;
    const excerpt = new URLSearchParams(location.search).get("find") || "";
    if (!excerpt || seen.has(key)) return;
    let atSource = false;
    let deepest = window.scrollY;
    let frame = 0;
    function inspect() {
      frame = 0;
      const rect = block.getBoundingClientRect();
      if (rect.bottom > 0 && rect.top < innerHeight) atSource = true;
      deepest = Math.max(deepest, window.scrollY);
      // Wait until the reader actually scrolls back up after reaching the source.
      if (!atSource || deepest - window.scrollY < 96 ||
          visiblePdfArea(pdfBox()) === null || location.hash !== hash) return;
      stopWatching();
      seen.add(key);
      showQuote(hash, excerpt, true);
    }
    function onScroll() {
      if (!frame) frame = requestAnimationFrame(inspect);
    }
    stopWatching = () => {
      window.removeEventListener("scroll", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  function bindCitation() {
    stopWatching();
    document.querySelector(".pp-pdf-source-jump")?.remove();
    const id = /^#(pp-source-\d+)$/.exec(location.hash)?.[1];
    const block = id && document.getElementById(id);
    if (!block?.closest("#ocr-panel") || !block.querySelector("mark.pp-source-quote")) return;
    const jump = document.createElement("p");
    jump.className = "pp-pdf-source-jump";
    const link = document.createElement("a");
    link.href = "#panel-pdf";
    link.textContent = "Find this wording in the original PDF ↑";
    link.addEventListener("click", openQuote);
    jump.append(link);
    block.after(jump);
    armOnScroll(block);
  }
  original.addEventListener("click", openQuote);
  window.addEventListener("hashchange", () => {
    if (/^#pp-source-\d+$/.test(location.hash) &&
        location.search + location.hash !== currentCitation) clearCue();
    bindCitation();
  });
  window.addEventListener("pagehide", () => { stopWatching(); clearCue(); });
  // The viewer builds (and replaces) its scroll box on DOMContentLoaded.
  if (document.readyState === "complete") bindCitation();
  else window.addEventListener("DOMContentLoaded", bindCitation, { once: true });
})();
