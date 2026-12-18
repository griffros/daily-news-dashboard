param(
    [string]$TaskName = "Daily News Dashboard Update",
    [string]$DailyTime = "07:30"
)

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BatchPath = Join-Path $Root "update_daily_brief.bat"

if (-not (Test-Path $BatchPath)) {
    throw "Missing update script: $BatchPath"
}

$Action = New-ScheduledTaskAction -Execute $BatchPath -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -Daily -At $DailyTime
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Updates the local Daily News Dashboard RSS brief." -Force
Write-Host "Installed scheduled task '$TaskName' for $DailyTime daily."
