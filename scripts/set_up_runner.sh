#!/usr/bin/env bash
# Sets up a GitHub computer for the harvest: the browser, LibreOffice (newsletters in Word) and tesseract (scans).
#
# A diocese whose set-up fails or hangs is not harvested at all: Meath on 13/12/2026, Cashel & Emly in the trial of 23/12/2026
# (45 minutes). Tried on 62 computers that evening, GitHub's own package mirror crawled on seven of them, Ubuntu's on none.
# So GitHub's mirror gets three and a half minutes, then Ubuntu's is asked. Without LibreOffice or tesseract the harvest still
# goes on: a few parishes with Word files or scans are better lost than a whole diocese. Without a browser it cannot.
set -uo pipefail

packages() {
  sudo timeout -k 10 "$1" apt-get update -y &&
    sudo timeout -k 10 "$2" apt-get install -y --no-install-recommends libreoffice-writer ghostscript tesseract-ocr tesseract-ocr-eng
}
other_mirror() {
  sudo sed -i 's#http://azure.archive.ubuntu.com#http://archive.ubuntu.com#g' \
    /etc/apt/apt-mirrors.txt /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null || true
  sudo timeout -k 10 120 dpkg --configure -a || true
}
browser_works() {
  timeout -k 10 90 python - <<'PY'
import os, tempfile
from playwright.sync_api import sync_playwright
with sync_playwright() as p, tempfile.TemporaryDirectory() as folder:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<h1>Aifreann</h1>")
    page.pdf(path=f"{folder}/a.pdf")
    browser.close()
    assert os.path.getsize(f"{folder}/a.pdf") > 500
PY
}

printf 'Acquire::Retries "3";\nAcquire::http::Timeout "15";\nAcquire::https::Timeout "15";\nDPkg::Lock::Timeout "60";\n' |
  sudo tee /etc/apt/apt.conf.d/99harvest >/dev/null

if ! packages 60 150; then
  echo "::warning::GitHub's package mirror was too slow; asking Ubuntu's own"
  other_mirror
  packages 120 420 || { other_mirror; packages 120 420; } || true
fi
command -v soffice || echo "::warning::No LibreOffice: newsletters in Word will be missing"
gs --version || echo "::warning::No ghostscript: the books will be heavier"
command -v tesseract || echo "::warning::No tesseract: scans that do not name their Sunday will be missing"

for attempt in 1 2 3; do
  timeout -k 10 300 python -m playwright install chromium || true
  if browser_works; then echo "The browser works"; exit 0; fi
  echo "::warning::The browser does not work yet (attempt $attempt of 3); adding what it may need"
  other_mirror
  sudo timeout -k 10 420 "$(command -v python)" -m playwright install-deps chromium || true
done
exit 1
