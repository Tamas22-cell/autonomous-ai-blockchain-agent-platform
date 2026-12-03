$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$rpcUrl = "http://127.0.0.1:8545"
$deployer = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
$agent = "0x0000000000000000000000000000000000001234"
$stateDir = Join-Path $repoRoot ".local\anvil"
$statePath = Join-Path $stateDir "state.json"
$pidPath = Join-Path $stateDir "anvil.pid"
$logPath = Join-Path $stateDir "anvil.log"
$errorPath = Join-Path $stateDir "anvil-error.log"
$envPath = Join-Path $repoRoot ".env"

function Resolve-FoundryTool([string]$name) {
    $command = Get-Command $name -ErrorAction SilentlyContinue
    if ($command -and $command.Source) { return $command.Source }
    $candidate = Join-Path $env:USERPROFILE ".foundry\bin\$name.exe"
    if (Test-Path $candidate) { return $candidate }
    throw "Foundry tool not found: $name"
}

function Get-EnvValue([string]$key) {
    if (-not (Test-Path $envPath)) { return $null }
    foreach ($line in [System.IO.File]::ReadAllLines($envPath)) {
        if ($line -match "^\s*$([regex]::Escape($key))\s*=\s*(.*)$") {
            return $Matches[1].Trim().Trim('"').Trim("'")
        }
    }
    return $null
}

function Set-EnvValue([string]$key, [string]$value) {
    $lines = [System.Collections.Generic.List[string]]::new()
    if (Test-Path $envPath) {
        foreach ($line in [System.IO.File]::ReadAllLines($envPath)) { $lines.Add($line) }
    }
    $pattern = "^\s*$([regex]::Escape($key))\s*="
    $found = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match $pattern) {
            $lines[$i] = "$key=$value"
            $found = $true
            break
        }
    }
    if (-not $found) { $lines.Add("$key=$value") }
    [System.IO.File]::WriteAllLines($envPath, $lines, [System.Text.UTF8Encoding]::new($false))
}

New-Item -ItemType Directory -Force -Path $stateDir | Out-Null
$anvilExe = Resolve-FoundryTool "anvil"
$castExe = Resolve-FoundryTool "cast"
$forgeExe = Resolve-FoundryTool "forge"

function Get-LocalChainId {
    try {
        $rpcBody = '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}'
        $rpcResult = Invoke-RestMethod -Uri $rpcUrl -Method Post -ContentType "application/json" -Body $rpcBody -TimeoutSec 1
        if ($rpcResult.result -match "^0x[0-9a-fA-F]+$") {
            return [Convert]::ToInt32($rpcResult.result.Substring(2), 16)
        }
    } catch {
        return 0
    }
    return 0
}

if ((Get-LocalChainId) -eq 31337) {
    throw "Anvil is already running on port 8545. Stop the current Anvil first, then run this script."
}

$arguments = "--silent --host 127.0.0.1 --port 8545 --state `"$statePath`" --state-interval 5"
$process = Start-Process -FilePath $anvilExe -ArgumentList $arguments -PassThru -WindowStyle Hidden -RedirectStandardOutput $logPath -RedirectStandardError $errorPath
$process.Id | Set-Content -Path $pidPath -NoNewline

$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    $chainId = Get-LocalChainId
    if ($chainId -eq 31337) {
        $ready = $true
        break
    }
    if ($process.HasExited) { break }
}
if (-not $ready) {
    throw "Anvil did not become ready. See $errorPath"
}

$contractAddress = Get-EnvValue "CONTRACT_ADDRESS"
$contractCode = ""
if ($contractAddress -match "^0x[a-fA-F0-9]{40}$") {
    $contractCode = & $castExe code $contractAddress --rpc-url $rpcUrl 2>$null
}
if ($contractAddress -notmatch "^0x[a-fA-F0-9]{40}$" -or $contractCode.Trim() -eq "0x" -or $LASTEXITCODE -ne 0) {
    Push-Location (Join-Path $repoRoot "contracts")
    try {
        $deployOutput = & $forgeExe create .\src\AgentAuthorization.sol:AgentAuthorization --rpc-url $rpcUrl --from $deployer --unlocked --broadcast 2>&1
        if ($LASTEXITCODE -ne 0) { throw "Contract deployment failed: $($deployOutput -join [Environment]::NewLine)" }
    } finally {
        Pop-Location
    }
    $match = [regex]::Match(($deployOutput -join [Environment]::NewLine), "Deployed to:\s*(0x[a-fA-F0-9]{40})")
    if (-not $match.Success) { throw "Could not read the deployed contract address from Forge output." }
    $contractAddress = $match.Groups[1].Value
}

Set-EnvValue "CHAIN_ID" "31337"
Set-EnvValue "ETH_RPC_URL" $rpcUrl
Set-EnvValue "CONTRACT_ADDRESS" $contractAddress

$authorized = & $castExe call $contractAddress "authorizedAgents(address)(bool)" $agent --rpc-url $rpcUrl 2>&1
if ($LASTEXITCODE -ne 0) { throw "Could not check the development agent authorization: $($authorized -join ' ')" }
if ("$authorized".Trim() -notmatch "^true$") {
    $authOutput = & $castExe send $contractAddress "authorizeAgent(address)" $agent --rpc-url $rpcUrl --from $deployer --unlocked --broadcast 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Agent authorization failed: $($authOutput -join [Environment]::NewLine)" }
}

Write-Host "Persistent Anvil is ready (chain 31337)."
Write-Host "Contract: $contractAddress"
Write-Host "Development agent: $agent (authorized)"
Write-Host "State file: $statePath"
Write-Host "Anvil PID: $($process.Id)"
