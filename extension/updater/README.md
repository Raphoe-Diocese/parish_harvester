# Parish Trainer auto-updater (Windows)

Keeps the Parish Trainer extension up to date in Brave/Chrome with no
downloading, unzipping or reload button. Set up once per Windows account.

## How it works

1. Every push that changes `extension/` runs `.github/workflows/extension-latest.yml`,
   which publishes `parish_trainer.zip` + `version.txt` to the release
   **trainer-latest** (fixed address, rolling).
2. A scheduled task on the PC runs `update-parish-trainer.ps1` at log-on and
   every 15 minutes. If GitHub's version is newer, it copies the new files into
   **the same folder Brave already loads the extension from** (manifest.json last).
3. The extension compares the manifest.json on disk with the running version
   every 5 minutes and on browser start, and reloads itself when they differ.
   Settings stay: the manifest `key` fixes the extension ID.

So to ship a change: bump `version` in `extension/manifest.json`, push to
`main`. It reaches the PC within about 20 minutes.

## One-time setup (Frank)

Open **PowerShell** (Start → type PowerShell → Enter; no admin) and paste:

```powershell
irm https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/main/extension/updater/install-updater.ps1 | iex
```

It finds the folder(s) every Brave/Chrome profile on this Windows account loads
Parish Trainer from, installs the updater in `%LOCALAPPDATA%\ParishTrainerUpdater`
and adds the task **Parish Trainer updater**. Then, **once only**, press the
reload button on Parish Trainer in `brave://extensions` (the copy running now
is older than the self-reload code). After that you never need to.

- Log: `%LOCALAPPDATA%\ParishTrainerUpdater\update.log` (dates DD/MM/YYYY).
- Folders it updates: `%LOCALAPPDATA%\ParishTrainerUpdater\config.json`.
- Remove: `Unregister-ScheduledTask -TaskName 'Parish Trainer updater' -Confirm:$false`
- If you later load the extension from a different folder, run the setup line again.

## Notes

- Free: GitHub releases and Windows Task Scheduler only.
- Anyone who can push to `main` can change code that runs in the browser —
  as before, keep write access to the repo to trusted people.
- A brief PowerShell window may flash every 15 minutes on some PCs.
