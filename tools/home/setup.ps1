# One-time setup on the home Windows computer. Run in PowerShell opened with "Run as administrator".
# It installs two Python packages, lets scheduled tasks wake the computer, and schedules the nightly run.
$ErrorActionPreference = "Stop"
$repo = (Resolve-Path "$PSScriptRoot\..\..").Path
Write-Host "Recruiting Project folder: $repo"

Write-Host "1/3 Installing Python packages..."
py -3 -m pip install --quiet --user requests beautifulsoup4

Write-Host "2/3 Allowing scheduled tasks to wake this computer..."
powercfg /SETACVALUEINDEX SCHEME_CURRENT SUB_SLEEP RTCWAKE 1
powercfg /SETDCVALUEINDEX SCHEME_CURRENT SUB_SLEEP RTCWAKE 1
powercfg /SETACTIVE SCHEME_CURRENT

Write-Host "3/3 Scheduling the nightly run for 3:30 AM..."
$action   = New-ScheduledTaskAction -Execute "py.exe" -Argument "-3 `"$repo\tools\home\run.py`"" -WorkingDirectory $repo
$trigger  = New-ScheduledTaskTrigger -Daily -At 3:30am
$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2)
Register-ScheduledTask -TaskName "Recruiting Project nightly" -Action $action -Trigger $trigger -Settings $settings `
  -Description "Reads rosters for programs whose sites block cloud servers, then pushes them to GitHub." -Force | Out-Null

Write-Host ""
Write-Host "Done. Every night at 3:30 AM this computer wakes, runs for about 15 minutes, and goes back to sleep on its usual timer."
Write-Host "If it was off at 3:30, the run happens the next time it's on."
