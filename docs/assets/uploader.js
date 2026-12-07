/* Parish Press uploader page (GAMEPLAN G1). A parish office opens its
 * private link /upload/#p=<parish key>&k=<token>, chooses the newsletter and
 * presses Publish. The file goes to the Google Apps Script receiver
 * (uploader/apps_script/Code.gs), which checks the token and saves it to the
 * Parish Press Drive; the harvest takes it from there. The token stays in the
 * # part of the address, so it is never sent to parishpress.ie or counted. */
(function () {
  "use strict";

  var MAX_BYTES = 20 * 1024 * 1024;
  var MAX_PAGES = 40;
  var SHRINK_EDGE = 2000;
  var JPEG_QUALITY = 0.8;
  var ENDPOINT = String(window.PP_UPLOAD_ENDPOINT || "");

  function $(id) { return document.getElementById(id); }

  var hash = new URLSearchParams(location.hash.replace(/^#/, ""));
  var parishKey = hash.get("p") || "";
  var token = hash.get("k") || "";
  if (!/^[a-z0-9_-]{1,80}$/.test(parishKey) || !/^[A-Za-z0-9_-]{32}$/.test(token)) {
    $("up-nolink").hidden = false;
    return;
  }
  $("up-main").hidden = false;

  var files = [];
  var uploading = false;
  var linkOk = false;

  function ukDateTime(iso) {
    var d = new Date(iso);
    if (isNaN(d)) return "";
    function two(n) { return (n < 10 ? "0" : "") + n; }
    return two(d.getDate()) + "/" + two(d.getMonth() + 1) + "/" + d.getFullYear() +
      " at " + two(d.getHours()) + ":" + two(d.getMinutes());
  }

  function say(kind, text) {
    var box = $("up-msg");
    box.className = "up-msg show " + kind;
    box.textContent = text;
  }

  function count(path) {
    try {
      if (window.goatcounter && window.goatcounter.count) {
        window.goatcounter.count({ path: path, title: path, event: true });
      }
    } catch (e) { /* never break the page */ }
  }

  function updateButton() {
    $("up-publish").disabled = uploading || !linkOk || files.length === 0;
  }

  // ── Who is this? ─────────────────────────────────────────────────────
  fetch("/upload/parishes.json", { cache: "no-cache" })
    .then(function (r) { return r.ok ? r.json() : { parishes: [] }; })
    .then(function (data) {
      var row = (data.parishes || []).filter(function (p) { return p.key === parishKey; })[0];
      if (!row) return;
      $("up-title").textContent = row.name + ": upload this week's newsletter";
      $("up-sub").textContent = row.diocese_name;
      document.title = "Upload: " + row.name + " | Parish Press";
      if (row.page) {
        $("up-current-link").href = row.page;
        $("up-current").hidden = false;
      }
    })
    .catch(function () { /* the name is a nicety */ });

  // ── Is the link good? ────────────────────────────────────────────────
  if (!ENDPOINT) {
    $("up-check").textContent = "The uploader is not switched on yet. Please try again later.";
  } else {
    fetch(ENDPOINT + "?action=check&p=" + encodeURIComponent(parishKey) + "&k=" + encodeURIComponent(token))
      .then(function (r) { return r.json(); })
      .then(function (res) {
        if (res && res.status === "success") {
          linkOk = true;
          $("up-check").textContent = res.last_upload
            ? "Link checked. Your last upload was on " + ukDateTime(res.last_upload) + "."
            : "Link checked. Ready for your first upload.";
        } else {
          $("up-check").textContent = (res && res.message) || "This upload link is not valid.";
        }
        updateButton();
      })
      .catch(function () {
        // Could not reach the receiver; let them try anyway.
        linkOk = true;
        $("up-check").textContent = "Could not check the link just now. You can still try to publish.";
        updateButton();
      });
  }

  // ── Choosing files ───────────────────────────────────────────────────
  function kind(file) {
    var n = file.name.toLowerCase();
    if (file.type === "application/pdf" || /\.pdf$/.test(n)) return "pdf";
    if (/\.docx$/.test(n)) return "docx";
    if (file.type === "application/msword" || /\.doc$/.test(n)) return "doc";
    if (file.type === "image/jpeg" || /\.jpe?g$/.test(n)) return "jpg";
    if (file.type === "image/png" || /\.png$/.test(n)) return "png";
    return "";
  }

  function addFiles(list) {
    var refused = [];
    Array.prototype.forEach.call(list, function (f) {
      var k = kind(f);
      if (!k) { refused.push(f.name); return; }
      files.push({ file: f, kind: k, rot: 0, url: (k === "jpg" || k === "png") ? URL.createObjectURL(f) : "" });
    });
    if (refused.length) say("err", "Not a PDF, Word document or photo: " + refused.join(", "));
    else $("up-msg").className = "up-msg";
    render();
  }

  function render() {
    var ul = $("up-files");
    ul.textContent = "";
    files.forEach(function (item, i) {
      var li = document.createElement("li");
      var thumb;
      if (item.url) {
        thumb = document.createElement("img");
        thumb.src = item.url;
        thumb.alt = "";
        thumb.style.transform = "rotate(" + item.rot + "deg)";
      } else {
        thumb = document.createElement("span");
        thumb.className = "up-doc";
        thumb.textContent = item.kind.toUpperCase();
      }
      li.appendChild(thumb);
      var name = document.createElement("span");
      name.className = "up-name";
      name.textContent = item.file.name + " (" + (item.file.size / 1048576).toFixed(1) + " MB)";
      li.appendChild(name);
      function btn(label, title, fn, disabled) {
        var b = document.createElement("button");
        b.type = "button";
        b.textContent = label;
        b.title = title;
        b.setAttribute("aria-label", title);
        b.disabled = !!disabled || uploading;
        b.addEventListener("click", fn);
        li.appendChild(b);
      }
      btn("↑", "Move up", function () { files.splice(i - 1, 0, files.splice(i, 1)[0]); render(); }, i === 0);
      btn("↓", "Move down", function () { files.splice(i + 1, 0, files.splice(i, 1)[0]); render(); }, i === files.length - 1);
      if (item.url) btn("⟳", "Turn a quarter", function () { item.rot = (item.rot + 90) % 360; render(); });
      btn("✕", "Remove", function () {
        if (item.url) URL.revokeObjectURL(item.url);
        files.splice(i, 1);
        render();
      });
      ul.appendChild(li);
    });
    updateButton();
  }

  $("up-input").addEventListener("change", function (e) { addFiles(e.target.files); e.target.value = ""; });
  var drop = $("up-drop");
  ["dragenter", "dragover"].forEach(function (t) {
    drop.addEventListener(t, function (e) { e.preventDefault(); drop.classList.add("over"); });
  });
  ["dragleave", "drop"].forEach(function (t) {
    drop.addEventListener(t, function (e) { e.preventDefault(); drop.classList.remove("over"); });
  });
  drop.addEventListener("drop", function (e) { if (e.dataTransfer) addFiles(e.dataTransfer.files); });

  // ── Making one file ──────────────────────────────────────────────────
  function photoToJpeg(item) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      img.onload = function () {
        var w = img.naturalWidth, h = img.naturalHeight;
        var scale = Math.min(1, SHRINK_EDGE / Math.max(w, h));
        w = Math.max(1, Math.round(w * scale));
        h = Math.max(1, Math.round(h * scale));
        var turned = item.rot === 90 || item.rot === 270;
        var canvas = document.createElement("canvas");
        canvas.width = turned ? h : w;
        canvas.height = turned ? w : h;
        var ctx = canvas.getContext("2d");
        ctx.fillStyle = "#fff";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.translate(canvas.width / 2, canvas.height / 2);
        ctx.rotate(item.rot * Math.PI / 180);
        ctx.drawImage(img, -w / 2, -h / 2, w, h);
        canvas.toBlob(function (b) {
          if (b) resolve(b); else reject(new Error("Could not read photo " + item.file.name));
        }, "image/jpeg", JPEG_QUALITY);
      };
      img.onerror = function () { reject(new Error("Could not read photo " + item.file.name)); };
      img.src = item.url;
    });
  }

  async function buildUpload() {
    var docx = files.filter(function (f) { return f.kind === "docx" || f.kind === "doc"; });
    if (docx.length) {
      if (files.length > 1) throw new Error("Send a Word document on its own. Remove the other files and try again.");
      return { blob: files[0].file, ext: files[0].kind, name: files[0].file.name };
    }
    if (files.length === 1 && files[0].kind === "pdf") {
      // One PDF goes exactly as it is, so its text can be read without OCR.
      return { blob: files[0].file, ext: "pdf", name: files[0].file.name };
    }
    var PDFLib = window.PDFLib;
    if (!PDFLib) throw new Error("The page has not finished loading. Wait a moment and try again.");
    var out = await PDFLib.PDFDocument.create();
    for (var i = 0; i < files.length; i++) {
      var item = files[i];
      if (item.kind === "pdf") {
        var src = await PDFLib.PDFDocument.load(await item.file.arrayBuffer(), { ignoreEncryption: true });
        var pages = await out.copyPages(src, src.getPageIndices());
        pages.forEach(function (p) { out.addPage(p); });
      } else {
        var jpeg = await out.embedJpg(await (await photoToJpeg(item)).arrayBuffer());
        var page = out.addPage([595, 842]);
        var fit = jpeg.scaleToFit(565, 812);
        page.drawImage(jpeg, { x: (595 - fit.width) / 2, y: (842 - fit.height) / 2, width: fit.width, height: fit.height });
      }
      if (out.getPageCount() > MAX_PAGES) throw new Error("That is more than " + MAX_PAGES + " pages. Check you chose the right files.");
    }
    return { blob: new Blob([await out.save()], { type: "application/pdf" }), ext: "pdf", name: "newsletter.pdf" };
  }

  function toBase64(blob) {
    return new Promise(function (resolve, reject) {
      var r = new FileReader();
      r.onload = function () { resolve(String(r.result).replace(/^data:[^,]*,/, "")); };
      r.onerror = function () { reject(new Error("Could not read the file.")); };
      r.readAsDataURL(blob);
    });
  }

  function reference() {
    var a = new Uint8Array(8);
    crypto.getRandomValues(a);
    return "PPU-" + Array.prototype.map.call(a, function (b) { return (b < 16 ? "0" : "") + b.toString(16); }).join("").toUpperCase();
  }

  // ── Publishing ───────────────────────────────────────────────────────
  $("up-publish").addEventListener("click", async function () {
    if (uploading || !files.length) return;
    uploading = true;
    render();
    var btn = $("up-publish");
    var ref = reference();
    try {
      btn.textContent = "Getting your newsletter ready…";
      var up = await buildUpload();
      if (up.blob.size > MAX_BYTES) throw new Error("The file is too big (" + (up.blob.size / 1048576).toFixed(1) + " MB). The limit is 20 MB.");
      btn.textContent = "Sending…";
      say("info", "Keep this page open while your newsletter is sent.");
      var body = JSON.stringify({ p: parishKey, k: token, ext: up.ext, name: up.name, reference: ref, data: await toBase64(up.blob) });
      var res;
      try {
        var r = await fetch(ENDPOINT, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: body });
        res = await r.json();
      } catch (e) {
        throw new Error("The connection dropped before Parish Press confirmed it. Please try again.");
      }
      if (!res || res.status !== "success") throw new Error((res && res.message) || "Parish Press did not confirm the upload. Please try again.");
      say("ok", res.message || "Thank you. Your newsletter has arrived.");
      count("upload/published");
      files.forEach(function (f) { if (f.url) URL.revokeObjectURL(f.url); });
      files = [];
      $("up-check").textContent = "Your last upload was just now.";
    } catch (e) {
      say("err", (e && e.message ? e.message : "Something went wrong.") + " (Reference " + ref + ")");
      count("upload/failed");
    }
    uploading = false;
    btn.textContent = "Publish newsletter";
    render();
  });

  render();
})();
