# One-time setup of the Parish Trainer auto-updater on a Windows PC.
#
# Run once in PowerShell (no admin needed):
#   irm https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/main/extension/updater/install-updater.ps1 | iex
#
# It finds every folder that Brave or Chrome loads Parish Trainer from (in
# any browser profile on this Windows account), saves that list, installs the
# updater and adds a scheduled task: at log-on and every 15 minutes. From
# then on new versions arrive by themselves and the extension reloads itself.
# Remove it again with:  Unregister-ScheduledTask -TaskName 'Parish Trainer updater' -Confirm:$false

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Fixed ID from the "key" in extension/manifest.json.
$ExtensionId = 'jicahhhkajpojkjjihbeihkhcadijnkc'
$Home_ = Join-Path $env:LOCALAPPDATA 'ParishTrainerUpdater'
$Raw = 'https://raw.githubusercontent.com/Raphoe-Diocese/parish_harvester/main/extension/updater'
$TaskName = 'Parish Trainer updater'

New-Item -ItemType Directory -Force -Path $Home_ | Out-Null

# 1. Where is the extension loaded from? Read each browser profile's settings.
$roots = @(
    (Join-Path $env:LOCALAPPDATA 'BraveSoftware\Brave-Browser\User Data'),
    (Join-Path $env:LOCALAPPDATA 'Google\Chrome\User Data')
) | Where-Object { Test-Path $_ }

$folders = New-Object System.Collections.Generic.List[string]
foreach ($root in $roots) {
    foreach ($prof in Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue) {
        foreach ($name in 'Secure Preferences', 'Preferences') {
            $file = Join-Path $prof.FullName $name
            if (-not (Test-Path $file)) { continue }
            try {
                $text = Get-Content $file -Raw -Encoding UTF8
                $path = ''
                try {
                    $entry = ($text | ConvertFrom-Json).extensions.settings.$ExtensionId
                    $path = [string]$entry.path
                } catch {
                    # Windows PowerShell 5.1 cannot parse some browser settings
                    # files; fall back to reading the "path" near our ID.
                    $at = $text.IndexOf('"' + $ExtensionId + '":{')
                    if ($at -ge 0) {
                        $chunk = $text.Substring($at, [Math]::Min(40000, $text.Length - $at))
                        $m = [regex]::Match($chunk, '"path"\s*:\s*"((?:[^"\\]|\\.)*)"')
                        if ($m.Success) { $path = $m.Groups[1].Value -replace '\\\\', '\' }
                    }
                }
                if ($path -and -not [IO.Path]::IsPathRooted($path)) { $path = Join-Path (Join-Path $prof.FullName 'Extensions') $path }
                if ($path -and (Test-Path (Join-Path $path 'manifest.json')) -and -not $folders.Contains($path)) {
                    $folders.Add($path)
                    Write-Host "Found Parish Trainer ($($prof.Name)): $path"
                }
            } catch { }
        }
    }
}

if ($folders.Count -eq 0) {
    Write-Host 'Could not find Parish Trainer in Brave or Chrome settings.'
    $typed = Read-Host 'Paste the folder you load the extension from (the one with manifest.json)'
    $typed = $typed.Trim('"', ' ')
    if (-not (Test-Path (Join-Path $typed 'manifest.json'))) { throw "No manifest.json in '$typed'." }
    $folders.Add($typed)
}

@{ folders = $folders } | ConvertTo-Json | Set-Content -Path (Join-Path $Home_ 'config.json') -Encoding UTF8

# 2. Install the updater script.
$updater = Join-Path $Home_ 'update-parish-trainer.ps1'
Invoke-WebRequest -UseBasicParsing -Uri "$Raw/update-parish-trainer.ps1" -OutFile $updater

# 3. Scheduled task: at log-on and every 15 minutes, hidden, as this user.
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$updater`""
$atLogon = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
# No RepetitionDuration: on Windows 10/11 that repeats for ever (a very long
# duration makes Register-ScheduledTask fail on some PCs).
$repeat = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger @($atLogon, $repeat) -Settings $settings `
    -Description 'Keeps the Parish Trainer browser extension up to date from GitHub.' -Force | Out-Null

# 4. First update now.
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $updater
Write-Host ''
Write-Host "Done. Parish Trainer will now update itself (folders: $($folders -join '; '))."
Write-Host "Log: $(Join-Path $Home_ 'update.log')"
Write-Host 'If the extension does not show the new version within 5 minutes, press its reload button once in brave://extensions; after that it reloads itself.'
