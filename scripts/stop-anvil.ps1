$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$stateDir = Join-Path $repoRoot ".local\anvil"
$pidPath = Join-Path $stateDir "anvil.pid"

if (-not (Test-Path $pidPath)) {
    Write-Host "No managed Anvil process was found."
    exit 0
}

$anvilProcessId = [int](Get-Content $pidPath -Raw).Trim()
$process = Get-Process -Id $anvilProcessId -ErrorAction SilentlyContinue
if ($process) {
    Write-Host "Saving the latest chain state..."
    Start-Sleep -Seconds 6
    Stop-Process -Id $anvilProcessId
    Start-Sleep -Milliseconds 500
    Write-Host "Anvil stopped. State is saved under .local\anvil."
} else {
    Write-Host "Anvil is not running."
}
Remove-Item $pidPath -Force -ErrorAction SilentlyContinue
