#!/usr/bin/env bash
# Copy the last fortnight of parish uploads (GAMEPLAN G1) from the
# "Uploaded by parishes" folder of the Parish Press archive shared drive into
# _parish_uploads/, where main.py (harvester/parish_uploads.py) finds them.
# Needs GDRIVE_SERVICE_ACCOUNT_JSON and GDRIVE_ARCHIVE_DRIVE_ID in the
# environment; without them, or if Drive is unreachable, it says so and
# exits 0 so the harvest always runs.
set -uo pipefail

DEST="${PARISH_UPLOADS_DIR:-_parish_uploads}"
mkdir -p "${DEST}"
if [ -z "${GDRIVE_SERVICE_ACCOUNT_JSON:-}" ] || [ -z "${GDRIVE_ARCHIVE_DRIVE_ID:-}" ]; then
  echo "Parish uploads: Drive secrets not set; skipping."
  exit 0
fi
if ! command -v rclone >/dev/null 2>&1; then
  sudo apt-get update -qq >/dev/null 2>&1 && sudo apt-get install -y -qq rclone >/dev/null 2>&1 || {
    echo "::warning::Parish uploads: could not install rclone; harvesting without uploads."
    exit 0
  }
fi
export RCLONE_CONFIG_UPLOADS_TYPE=drive
export RCLONE_CONFIG_UPLOADS_SCOPE=drive.readonly
export RCLONE_CONFIG_UPLOADS_SERVICE_ACCOUNT_CREDENTIALS="${GDRIVE_SERVICE_ACCOUNT_JSON}"
export RCLONE_CONFIG_UPLOADS_TEAM_DRIVE="${GDRIVE_ARCHIVE_DRIVE_ID}"
if ! rclone lsf "uploads:" --dirs-only 2>/dev/null | grep -qx 'Uploaded by parishes/'; then
  echo "Parish uploads: no 'Uploaded by parishes' folder on the drive yet."
  exit 0
fi
if rclone copy "uploads:Uploaded by parishes" "${DEST}" --max-age 15d --max-size 25M \
     --include '*.{pdf,jpg,jpeg,png,docx,doc}' --transfers 8; then
  echo "Parish uploads: $(find "${DEST}" -type f | wc -l) file(s) from the last 15 days."
else
  echo "::warning::Parish uploads: copy from Drive failed; harvesting without uploads."
fi
exit 0
