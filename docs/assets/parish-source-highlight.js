/* Highlight only a source phrase that actually occurs in its cited OCR block. */
(() => {
  const pattern = /[\p{L}\p{M}\p{N}]+/gu;
  const tokens = (s) => Array.from(s.matchAll(pattern));
  const key = (word) => word.normalize("NFC").toLowerCase();
  const prior = new Set();
  let activeBlock;
  let activeQuery;

  function clear() {
    activeBlock?.classList.remove("pp-source-active");
    activeBlock = undefined;
    activeQuery = undefined;
    for (const mark of prior) {
      const parent = mark.parentNode;
      if (parent) {
        mark.replaceWith(document.createTextNode(mark.textContent));
        parent.normalize();
      }
    }
    prior.clear();
  }

  function highlight() {
    const id = /^#(pp-source-\d+)$/.exec(location.hash)?.[1];
    const query = new URLSearchParams(location.search).get("find") || "";
    if (!id) return;
    const block = document.getElementById(id);
    if (!block || (block === activeBlock && query === activeQuery)) return;
    clear();
    activeBlock = block;
    activeQuery = query;
    block.classList.add("pp-source-active");
    for (let parent = block.parentElement; parent; parent = parent.parentElement) {
      if (parent.tagName === "DETAILS") parent.open = true;
    }
    if (!query || query.length > 700) {
      block.scrollIntoView({ block: "center" });
      return;
    }
    const want = tokens(query).map((w) => key(w[0]));
    if (!want.length) return;
    function words(container) {
      const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT);
      const all = [];
      let node;
      while ((node = walker.nextNode())) {
        for (const word of tokens(node.data)) {
          all.push({ node, start: word.index, end: word.index + word[0].length, key: key(word[0]) });
        }
      }
      return all;
    }
    function occurrences(all) {
      const result = [];
      for (let i = 0; i + want.length <= all.length; i++) {
        if (want.every((w, j) => w === all[i + j].key)) result.push(i);
      }
      return result;
    }
    let all = words(block);
    let matches = occurrences(all);
    const prev = block.previousElementSibling;
    if (!matches.length && prev && /^pp-source-\d+$/.test(prev.id) &&
        /:\s*next mass will take place on\s/i.test(query)) {
      const left = words(prev);
      all = left.concat(all);
      matches = occurrences(all).filter((i) => i < left.length && i + want.length > left.length);
    }
    // A repeated quote is ambiguous. Leave the visible paragraph outline only.
    if (matches.length !== 1) return;
    const spans = [];
    for (const hit of all.slice(matches[0], matches[0] + want.length)) {
      const previous = spans[spans.length - 1];
      if (previous?.node === hit.node) previous.end = hit.end;
      else spans.push({ node: hit.node, start: hit.start, end: hit.end });
    }
    let first;
    for (const span of spans.reverse()) {
      const range = document.createRange();
      range.setStart(span.node, span.start);
      range.setEnd(span.node, span.end);
      const mark = document.createElement("mark");
      mark.className = "pp-source-quote";
      range.surroundContents(mark);
      prior.add(mark);
      first = mark;
    }
    if (first) first.scrollIntoView({ block: "center" });
  }
  window.addEventListener("hashchange", highlight);
  window.addEventListener("pagehide", clear);
  if (performance.getEntriesByType("navigation")[0]?.type !== "reload") highlight();
})();
