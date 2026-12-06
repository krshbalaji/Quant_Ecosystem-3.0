param([switch]$Remove)

$ErrorActionPreference = 'Stop'
$taskName = 'QE3 BTC GOW Watch'

if ($Remove) {
    & schtasks.exe /Delete /TN $taskName /F *> $null
    if ($LASTEXITCODE -ne 0) {
        throw 'The QE3 BTC GOW scheduled task could not be removed.'
    }
    Write-Output 'QE3 BTC GOW hourly schedule removed.'
    exit 0
}

$existing = & schtasks.exe /Query /TN $taskName 2>$null
if ($LASTEXITCODE -eq 0) {
    throw 'A QE3 BTC GOW scheduled task already exists; refusing to replace it.'
}

$python = Get-Command python -ErrorAction Stop
$scriptPath = Join-Path $PSScriptRoot 'btc_gow_alert.py'
$run = '"{0}" "{1}"' -f $python.Source, $scriptPath
$nextRun = (Get-Date).AddHours(1)
$date = $nextRun.ToString('MM/dd/yyyy')
$time = $nextRun.ToString('HH:mm')
$principal = if ($env:USERDOMAIN) { "$env:USERDOMAIN\$env:USERNAME" } else { $env:USERNAME }

$arguments = @(
    '/Create', '/SC', 'HOURLY', '/MO', '1',
    '/TN', $taskName,
    '/TR', $run,
    '/ST', $time,
    '/SD', $date,
    '/RU', $principal,
    '/IT',
    '/RL', 'LIMITED'
)
$result = & schtasks.exe @arguments 2>&1
if ($LASTEXITCODE -ne 0) {
    throw "Task Scheduler registration failed: $result"
}

& schtasks.exe /Run /TN $taskName *> $null
if ($LASTEXITCODE -ne 0) {
    throw 'The GOW schedule was created, but its first run could not be started.'
}

Write-Output 'QE3 BTC GOW now scans hourly and has started its first run.'
