param([ValidateSet('Status','Install','Remove')][string]$Action='Status', [switch]$Afternoon)
$ErrorActionPreference='Stop'
$name='Daily News Dashboard V2 - Morning Edition'
$exe=Join-Path (Split-Path $PSScriptRoot) 'dist\Daily News Dashboard V2\Daily News Dashboard V2.exe'
$existing=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($Action -eq 'Status') {
    if ($existing) { $existing | Get-ScheduledTaskInfo } else { Write-Output 'V2 task is not installed.' }
    return
}
if ($existing -and $existing.Actions.Execute -ne $exe) { throw 'Task belongs to a different application path.' }
if ($Action -eq 'Remove') {
    if ($existing) { Unregister-ScheduledTask -TaskName $name }
    return
}
if (!(Test-Path -LiteralPath $exe)) { throw 'Build V2 first.' }
$triggers=@(New-ScheduledTaskTrigger -Daily -At '08:00')
if ($Afternoon) { $triggers+=New-ScheduledTaskTrigger -Daily -At '14:00' }
$job=New-ScheduledTaskAction -Execute $exe -Argument '--refresh' -WorkingDirectory (Split-Path $exe)
$options=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $job -Settings $options -Trigger $triggers -Force
