# Parish Trainer auto-updater (run by Windows Task Scheduler every 15 minutes).
#
# Reads the rolling GitHub release metadata, verifies the ZIP checksum and
# manifest identity, then updates the configured folders if it is newer.
# Settings stay with the same extension ID.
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

# SHA-256 of the fixed public key in Parish Trainer's manifest.
$TrainerKeySha256 = '9820777a09fe9a99871487a720389da2b2d0f9997f84e5cc2b6427d00ec8c112'

function Read-TrainerManifest([string]$Path) {
    $manifest = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $keyBytes = [Convert]::FromBase64String([string]$manifest.key)
        $keyHash = [BitConverter]::ToString($sha.ComputeHash($keyBytes)).Replace('-', '').ToLowerInvariant()
    } finally { $sha.Dispose() }
    if ($keyHash -ne $TrainerKeySha256) { throw 'This manifest is not for Parish Trainer.' }
    if ([string]$manifest.version -notmatch '^[0-9]+(?:\.[0-9]+){2,3}$') {
        throw 'Parish Trainer manifest version is invalid.'
    }
    return $manifest
}

try {
    New-Item -ItemType Directory -Force -Path $Home_ | Out-Null
    if (-not (Test-Path $Config)) { Write-Log 'No config.json - run install-updater.ps1 first.'; exit 1 }
    $folders = @((Get-Content -LiteralPath $Config -Raw -Encoding UTF8 | ConvertFrom-Json).folders)
    $targets = @(
        foreach ($folder in $folders) {
            if (-not $folder) { continue }
            try {
                $m = Read-TrainerManifest (Join-Path $folder 'manifest.json')
                [pscustomobject]@{ Folder = [string]$folder; Version = [version]$m.version }
            } catch {
                Write-Log ("Skipped configured folder '{0}': {1}" -f $folder, $_.Exception.Message)
            }
        }
    )
    if (-not $targets) { throw 'No configured Parish Trainer folder could be verified. Re-run install-updater.ps1.' }

    $tmp = Join-Path $env:TEMP ('parish-trainer-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    try {
        # Save response bytes before decoding; this also works in PowerShell 5.1.
        $metadataFile = Join-Path $tmp 'update.json'
        Invoke-WebRequest -UseBasicParsing -Uri "$Base/update.json" -OutFile $metadataFile -Headers @{ 'Cache-Control' = 'no-cache' } -TimeoutSec 45
        $release = Get-Content -LiteralPath $metadataFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $versionOk = [string]$release.version -match '^[0-9]+(?:\.[0-9]+){2,3}$'
        $commitOk = [string]$release.commit -match '^[0-9a-f]{40}$'
        $hashOk = [string]$release.sha256 -match '^[0-9a-f]{64}$'
        if ($release.schema -ne 1 -or -not ($versionOk -and $commitOk -and $hashOk)) {
            throw 'Invalid release metadata; nothing was installed.'
        }
        $latest = [version]$release.version
        $stale = @($targets | Where-Object { $_.Version -lt $latest })
        if (-not $stale) { Write-Log "Up to date ($latest; commit $($release.commit.Substring(0, 8)))."; exit 0 }

        $zip = Join-Path $tmp 'parish_trainer.zip'
        Invoke-WebRequest -UseBasicParsing -Uri "$Base/parish_trainer.zip" -OutFile $zip -Headers @{ 'Cache-Control' = 'no-cache' } -TimeoutSec 60
        if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $release.sha256) {
            throw 'ZIP checksum did not match the published release. Nothing was installed; the next scheduled check will retry.'
        }
        $unz = Join-Path $tmp 'x'
        Expand-Archive -LiteralPath $zip -DestinationPath $unz -Force
        $newManifest = Join-Path $unz 'manifest.json'
        $new = Read-TrainerManifest $newManifest
        if ([string]$new.version -cne [string]$release.version) {
            throw 'ZIP version did not match the published release. Nothing was installed.'
        }
        $zipVersion = [version]$new.version

        foreach ($target in $stale) {
            $folder = $target.Folder
            $currentManifest = Join-Path $folder 'manifest.json'
            $before = [version](Read-TrainerManifest $currentManifest).version
            if ($before -ge $zipVersion) { continue }
            # Everything except manifest.json first; manifest.json last, so the
            # extension only reloads once all new files are in place. The
            # updater folder (if present in a repo checkout) is left alone.
            & robocopy $unz $folder /E /XF manifest.json /XD updater .git /NFL /NDL /NJH /NJS /NP /R:2 /W:2 | Out-Null
            if ($LASTEXITCODE -ge 8) { throw "robocopy failed ($LASTEXITCODE) for $folder" }
            $nextManifest = Join-Path $folder ('.manifest-' + [guid]::NewGuid().ToString('N') + '.tmp')
            try {
                Copy-Item -LiteralPath $newManifest -Destination $nextManifest
                [IO.File]::Replace($nextManifest, $currentManifest, [NullString]::Value)
            } finally {
                Remove-Item -LiteralPath $nextManifest -Force -ErrorAction SilentlyContinue
            }
            Write-Log "Updated $folder from $before to $zipVersion; verified ZIP for commit $($release.commit.Substring(0, 8))."
        }
    } finally {
        Remove-Item -Recurse -Force -Path $tmp -ErrorAction SilentlyContinue
    }
} catch {
    Write-Log ("Update check failed: " + $_.Exception.Message)
    exit 1
}
exit 0
