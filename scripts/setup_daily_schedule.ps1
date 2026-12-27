<#
.SYNOPSIS
    Registers automated daily pre-market and post-market Windows Scheduled Tasks for market_bot.
.DESCRIPTION
    - Pre-Market Task (08:50 local): Generates fresh Ready-to-Execute Trade Tickets + Alerts.
    - Post-Market Task (16:15 local): Grades matured tickets, diagnoses Type A-D mistakes,
      recalibrates MAE stop-loss multipliers & retrains Purged CV meta-models.
#>
param(
    [string]$Profile = "india_nse",
    [double]$Capital = 1000000,
    [string]$PreMarketTime = "08:50",
    [string]$PostMarketTime = "16:15"
)

$ErrorActionPreference = "Stop"
$RepoDir = Split-Path -Parent $PSScriptRoot
$PythonExe = (Get-Command python).Source

$PreAction = New-ScheduledTaskAction -Execute $PythonExe -Argument "-m market_bot run --profile $Profile --capital $Capital --alert" -WorkingDirectory $RepoDir
$PreTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At $PreMarketTime

$PostAction = New-ScheduledTaskAction -Execute $PythonExe -Argument "-m market_bot learn --profile $Profile" -WorkingDirectory $RepoDir
$PostTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At $PostMarketTime

Register-ScheduledTask -TaskName "MarketBot_PreMarket_Tickets_$Profile" -Action $PreAction -Trigger $PreTrigger -Force | Out-Null
Register-ScheduledTask -TaskName "MarketBot_PostMarket_Learn_$Profile" -Action $PostAction -Trigger $PostTrigger -Force | Out-Null

Write-Host "Registered weekday MarketBot tasks:" -ForegroundColor Green
Write-Host "  1. MarketBot_PreMarket_Tickets_$Profile at $PreMarketTime (Mon-Fri)"
Write-Host "  2. MarketBot_PostMarket_Learn_$Profile  at $PostMarketTime (Mon-Fri)"
