# Registers a daily Windows Task Scheduler job that posts the stand-up to Webex.
#
# Before running it:
#   1. Create the virtual environment:  python -m venv .venv
#   2. Install the packages:            .venv\Scripts\python.exe -m pip install -r requirements.txt
#   3. Create the .env file with your Trello and Webex values
#
# Usage, from the repo folder:
#   powershell -ExecutionPolicy Bypass -File .\setup_scheduler.ps1
#   powershell -ExecutionPolicy Bypass -File .\setup_scheduler.ps1 -Time "08:30"
#   powershell -ExecutionPolicy Bypass -File .\setup_scheduler.ps1 -Remove
#
# The task runs only while the user is signed in to Windows.
# If the computer was off at the scheduled time, the run starts when it is next on.

param(
    [string]$Time = "09:00",
    [string]$TaskName = "AgileBacklogBotStandup",
    [switch]$Remove
)

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
    Write-Host "Removed task '$TaskName'."
    exit 0
}

$repo = $PSScriptRoot
$python = Join-Path $repo ".venv\Scripts\python.exe"
$script = Join-Path $repo "backlog_bot.py"
$envFile = Join-Path $repo ".env"

if (-not (Test-Path $python)) {
    throw "Missing $python. Create the virtual environment first: python -m venv .venv"
}
if (-not (Test-Path $script)) {
    throw "Missing $script."
}
if (-not (Test-Path $envFile)) {
    throw "Missing .env file in $repo. Create it with your Trello and Webex values first."
}

& $python -c "import requests, rich, dotenv" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "Packages are missing. Run: .venv\Scripts\python.exe -m pip install -r requirements.txt"
}

$argument = "`"$script`" --no-color standup --yes"
$action = New-ScheduledTaskAction -Execute $python -Argument $argument -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Description "Daily stand-up reminder from the Agile Team Backlog Bot" -Force -ErrorAction Stop | Out-Null

Write-Host "Task '$TaskName' will run every day at $Time."
Write-Host "Test it now with: Start-ScheduledTask -TaskName $TaskName"