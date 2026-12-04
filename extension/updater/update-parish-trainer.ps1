# Parish Trainer auto-updater (run by Windows Task Scheduler every 15 minutes).
#
# Checks the version GitHub published (release "trainer-latest", built by
# .github/workflows/extension-latest.yml). When it is newer than the copy in
# each folder Brave/Chrome loads the extension from, it downloads the zip and
# copies it in place. The extension notices the new manifest.json within
# 5 minutes and reloads itself; settings are kept (fixed extension ID).
#
# Installed by install-updater.ps1. Log: %LOCALAPPDATA%\ParishTrainerUpdater\update.log

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Home_ = Join-Path $env:LOCALAPPDATA 'ParishTrainerUpdater'
$Config = Join-Path $Home_ 'config.json'
$Log = Join-Path $Home_ 'update.log'
$Base = 'https://github.com/Raphoe-Diocese/parish_harvester/releases/download/trainer-latest'

function Write-Log([string]$Text) {
    $line = '{0:dd/MM/yyyy HH:mm:ss}  {1}' -f (Get-Date), $Text
    Add-Content -Path $Log -Value $line -Encoding UTF8
    Write-Host $line
    # Keep the log short.
    $all = Get-Content -Path $Log -ErrorAction SilentlyContinue
    if ($all.Count -gt 400) { $all | Select-Object -Last 300 | Set-Content -Path $Log -Encoding UTF8 }
}

function Get-LocalVersion([string]$Folder) {
    $m = Join-Path $Folder 'manifest.json'
    if (-not (Test-Path $m)) { return [version]'0.0.0' }
    try { return [version]((Get-Content $m -Raw | ConvertFrom-Json).version) } catch { return [version]'0.0.0' }
}

try {
    New-Item -ItemType Directory -Force -Path $Home_ | Out-Null
    if (-not (Test-Path $Config)) { Write-Log 'No config.json - run install-updater.ps1 first.'; exit 1 }
    $folders = @((Get-Content $Config -Raw | ConvertFrom-Json).folders) | Where-Object { $_ -and (Test-Path $_) }
    if (-not $folders) { Write-Log 'No extension folder found on this PC.'; exit 1 }

    # Save to a file and read it back: Windows PowerShell 5.1 returns a
    # GitHub release file as raw bytes, not text (04/12/2026 first install
    # stopped here and left 1.61.49 in place).
    $verFile = Join-Path $Home_ 'latest-version.txt'
    Invoke-WebRequest -UseBasicParsing -Uri "$Base/version.txt" -OutFile $verFile -Headers @{ 'Cache-Control' = 'no-cache' }
    $latest = [version]((Get-Content -Path $verFile -Raw).Trim())

    $stale = @($folders | Where-Object { (Get-LocalVersion $_) -lt $latest })
    if (-not $stale) { Write-Log "Up to date ($latest)."; exit 0 }

    $tmp = Join-Path $env:TEMP ('parish-trainer-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    try {
        $zip = Join-Path $tmp 'parish_trainer.zip'
        Invoke-WebRequest -UseBasicParsing -Uri "$Base/parish_trainer.zip" -OutFile $zip
        $unz = Join-Path $tmp 'x'
        Expand-Archive -Path $zip -DestinationPath $unz -Force
        $newManifest = Join-Path $unz 'manifest.json'
        if (-not (Test-Path $newManifest)) { throw 'Downloaded zip has no manifest.json.' }
        $zipVersion = [version]((Get-Content $newManifest -Raw | ConvertFrom-Json).version)

        foreach ($folder in $stale) {
            $before = Get-LocalVersion $folder
            # Everything except manifest.json first; manifest.json last, so the
            # extension only reloads once all new files are in place. The
            # updater folder (if present in a repo checkout) is left alone.
            & robocopy $unz $folder /E /XF manifest.json /XD updater .git /NFL /NDL /NJH /NJS /NP /R:2 /W:2 | Out-Null
            if ($LASTEXITCODE -ge 8) { throw "robocopy failed ($LASTEXITCODE) for $folder" }
            Copy-Item -Path $newManifest -Destination (Join-Path $folder 'manifest.json') -Force
            Write-Log "Updated $folder from $before to $zipVersion"
        }
    } finally {
        Remove-Item -Recurse -Force -Path $tmp -ErrorAction SilentlyContinue
    }
} catch {
    Write-Log ("Update check failed: " + $_.Exception.Message)
    exit 1
}
