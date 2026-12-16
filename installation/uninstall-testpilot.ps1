[CmdletBinding()]
param([string]$CodexHome, [switch]$DryRun)
$ErrorActionPreference = "Stop"
$parameters = @((Join-Path $PSScriptRoot "manage-testpilot.py"), "uninstall")
if ($CodexHome) { $parameters += @("--codex-home", $CodexHome) }
if ($DryRun) { $parameters += "--dry-run" }
& python @parameters
if ($LASTEXITCODE -ne 0) { throw "TestPilot uninstall failed." }
