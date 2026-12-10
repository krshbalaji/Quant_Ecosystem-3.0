# Harden the existing QE3 GOW task against laptop power transitions.
# This script preserves the registered action, trigger, principal, and task name.
# It changes battery eligibility/stop behaviour, missed-run recovery, and the run-time cap.

[CmdletBinding()]
param(
    [string]$TaskName = "QE3 BTC GOW Watch"
)

$ErrorActionPreference = "Stop"

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
if (-not $task) {
    throw "Scheduled task '$TaskName' was not found."
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupPath = Join-Path $env:TEMP "QE3_GOW_task_before_power_hardening_$stamp.xml"
Export-ScheduledTask -TaskName $TaskName |
    Set-Content -LiteralPath $backupPath -Encoding Unicode

$settings = $task.Settings

# Keep GOW eligible to run on battery and prevent Windows from stopping an
# in-flight scan solely because the laptop changed from AC to battery power.
$settings.DisallowStartIfOnBatteries = $false
$settings.StopIfGoingOnBatteries = $false

# Recover the next run if Windows missed a scheduled time while the laptop
# was asleep, transitioning power, or otherwise unavailable.
$settings.StartWhenAvailable = $true

# Preserve the existing no-overlap policy and bound a single scan so a stuck
# process cannot block subsequent hourly executions for the previous 72-hour limit.
$settings.MultipleInstances = "IgnoreNew"
$settings.ExecutionTimeLimit = "PT15M"

# Preserve RestartCount and RestartInterval,
# action, trigger cadence, principal, and logon settings.

Set-ScheduledTask -TaskName $TaskName -Settings $settings | Out-Null

$verified = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
$info = Get-ScheduledTaskInfo -TaskName $TaskName

Write-Host "===== QE3 GOW TASK POWER HARDENING ====="
Write-Host "Backup XML: $backupPath"
Write-Host "Task: $TaskName"
Write-Host "DisallowStartIfOnBatteries: $($verified.Settings.DisallowStartIfOnBatteries)"
Write-Host "StopIfGoingOnBatteries: $($verified.Settings.StopIfGoingOnBatteries)"
Write-Host "StartWhenAvailable: $($verified.Settings.StartWhenAvailable)"
Write-Host "MultipleInstances: $($verified.Settings.MultipleInstances)"
Write-Host "ExecutionTimeLimit: $($verified.Settings.ExecutionTimeLimit)"
Write-Host "LastRunTime: $($info.LastRunTime)"
Write-Host "LastTaskResult: $($info.LastTaskResult)"
Write-Host "NextRunTime: $($info.NextRunTime)"

if ($verified.Settings.DisallowStartIfOnBatteries -or
    $verified.Settings.StopIfGoingOnBatteries -or
    -not $verified.Settings.StartWhenAvailable -or
    $verified.Settings.MultipleInstances -ne "IgnoreNew" -or
    $verified.Settings.ExecutionTimeLimit -ne "PT15M") {
    throw "GOW task settings verification failed."
}

Write-Host "Verification: PASS"
Write-Host "Task action and hourly trigger were not replaced."
