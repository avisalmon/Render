# Installs the industry harvester on this PC (spec 3.5, sprint IN-1.8).
# Run by hand, once, when Avi says the harvest may start:
#   powershell -NoProfile -ExecutionPolicy Bypass -File industry\harvester\install.ps1 -Token <INDUSTRY_AGENT_TOKEN>
#
# It makes:
#   C:\Projects\Render-harvest\CLAUDE.md      the agent's rules (from agent_CLAUDE.md)
#   C:\Projects\Render-harvest\bin\harvester  a copy of this package (stdlib only; the repo can change under it)
#   ~\.claude\industry-harvest\config.json    the site, the token, the folder
#   the scheduled task "industry-harvest"     one tick every 5 minutes; parallel ticks allowed,
#                                             the supervisor keeps to the window's number of agents
#   the scheduled task "industry-review"      the daily review (post-mortem) at 09:15 (PM-137)
#   the statusLine in ~\.claude\settings.json  shows the plan's 5h and weekly use and saves them,
#                                             so the harvester keeps the week's buffer for Avi
# Stop at once:  New-Item ~\.claude\industry-harvest\STOP    (remove the file to go on)
# Pause/resume:  the button on the board, or  python -m harvester.loop pause|resume  in bin\
# Remove:        Unregister-ScheduledTask industry-harvest -Confirm:$false
param(
    [Parameter(Mandatory = $true)][string]$Token,
    [string]$Folder = "C:\Projects\Render-harvest",
    [string]$Base = "https://babook.co.il",
    [string]$Python = "C:\Projects\Render\env\Scripts\python.exe",
    [int]$EveryMinutes = 5
)
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$State = Join-Path $HOME ".claude\industry-harvest"

New-Item -ItemType Directory -Force $Folder, (Join-Path $Folder "tasks"), (Join-Path $Folder "bin"), $State | Out-Null
Copy-Item (Join-Path $Here "agent_CLAUDE.md") (Join-Path $Folder "CLAUDE.md") -Force
$Bin = Join-Path $Folder "bin\harvester"
if (Test-Path $Bin) { Remove-Item $Bin -Recurse -Force }
New-Item -ItemType Directory -Force $Bin | Out-Null
Get-ChildItem $Here -Filter *.py | Copy-Item -Destination $Bin
Copy-Item (Join-Path $Here "review_CLAUDE.md") $Bin -Force

$cfg = @{ base = $Base; token = $Token; harvest_folder = $Folder } | ConvertTo-Json
[IO.File]::WriteAllText((Join-Path $State "config.json"), $cfg, (New-Object Text.UTF8Encoding $false))

$action = New-ScheduledTaskAction -Execute $Python -Argument "-m harvester.loop tick" -WorkingDirectory (Join-Path $Folder "bin")
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes $EveryMinutes)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances Parallel -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 75) -Priority 6 -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "industry-harvest" -Action $action -Trigger $trigger -Settings $settings `
    -Description "industry harvester: one supervised tick (babook /industry/)" -Force | Out-Null
Write-Output "installed: $Folder, tick every $EveryMinutes minutes"

$raction = New-ScheduledTaskAction -Execute $Python -Argument "-m harvester.review" -WorkingDirectory (Join-Path $Folder "bin")
$rtrigger = New-ScheduledTaskTrigger -Daily -At "09:15"
$rsettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 50) -Priority 6 `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "industry-review" -Action $raction -Trigger $rtrigger -Settings $rsettings `
    -Description "industry harvest: the daily review (babook /industry/harvest/reviews/)" -Force | Out-Null

# The status line: the only documented source of the plan's weekly use (code.claude.com/docs/en/statusline).
& $Python (Join-Path $Bin "statusline.py") install
Write-Output "installed: the daily review at 09:15"
