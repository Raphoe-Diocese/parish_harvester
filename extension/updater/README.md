# Parish Trainer auto-updater (Windows)

Updates the unpacked extension in the folder your browser already uses. No administrator
rights are needed. The task runs at log-on and every 15 minutes.

## Install or refresh an existing Windows task

Install from the official repository only, once the [rolling release][release] has
`update.json`. Updating the extension does not replace the scheduled script on your PC.
Existing tasks can still use `version.txt`; re-run this installer once to get checksum
verification and clearer logs.

Open PowerShell and download the installer as a file:

```powershell
$installer = Join-Path $env:TEMP 'install-parish-trainer-updater.ps1'
Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/main/extension/updater/install-updater.ps1' -OutFile $installer
```

You can inspect the downloaded file first. Then run it in a separate PowerShell process
without changing the machine’s execution policy:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer
```

If it finds the wrong folder, get the actual **Loaded from** path in `brave://extensions`
(Developer mode), or use the folder you chose under **Load unpacked**. Run the same command
with `-ExtensionFolder "C:\path\to\that\folder"` appended. That folder must contain
Parish Trainer’s `manifest.json`.

## If Brave still looks old

1. Request an immediate scheduled check with `Start-ScheduledTask -TaskName 'Parish Trainer updater'`.
2. Read the result: `Get-Content "$env:LOCALAPPDATA\ParishTrainerUpdater\update.log" -Tail 12`.
   Compare the logged folder with the one Brave loads. If the task is missing, rerun setup.
3. If the log shows the current version but the browser does not, use **Reload** in
   `brave://extensions` or `chrome://extensions`, then refresh open parish pages.
   New extension builds check for file changes within about five minutes while the browser is running.

## What is verified

GitHub publishes `parish_trainer.zip`, then the legacy `version.txt`, then `update.json`
with the version, source commit, and SHA-256 checksum. The current updater checks the ZIP
before extraction and checks the manifest version and Parish Trainer identity before
copying. The checksum catches corruption and mismatched releases. It is not an independent
signature against someone with GitHub release access.

To publish extension changes, bump `extension/manifest.json` and push to the default branch.
To remove the task: `Unregister-ScheduledTask -TaskName 'Parish Trainer updater' -Confirm:$false`.

[release]: https://github.com/Raphoe-Diocese/parish_harvester/releases/tag/trainer-latest
