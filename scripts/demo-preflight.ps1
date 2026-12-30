param(
    [switch]$AllowIncomplete
)

$ErrorActionPreference = "Stop"

$apiBase = if ($env:PROOFLOOP_API_URL) { $env:PROOFLOOP_API_URL.TrimEnd("/") } else { "http://127.0.0.1:8001" }
$webBase = if ($env:PROOFLOOP_WEB_URL) { $env:PROOFLOOP_WEB_URL.TrimEnd("/") } else { "http://localhost:3000" }
$failures = 0
$warnings = 0

function Check-Endpoint([string]$Name, [string]$Url) {
    try {
        $result = Invoke-RestMethod -Uri $Url -Method Get -TimeoutSec 12
        Write-Host "[PASS] $Name" -ForegroundColor Green
        return $result
    }
    catch {
        Write-Host "[FAIL] $Name — $($_.Exception.Message)" -ForegroundColor Red
        throw
    }
}

function Report-Gap([string]$Message) {
    if ($AllowIncomplete) {
        $script:warnings += 1
        Write-Host "[WARN] $Message" -ForegroundColor Yellow
    }
    else {
        $script:failures += 1
        Write-Host "[FAIL] $Message" -ForegroundColor Red
    }
}

Write-Host "`nProofLoop end-to-end demo preflight" -ForegroundColor Cyan
Write-Host "API: $apiBase"
Write-Host "Web: $webBase"

$health = Check-Endpoint "Backend health" "$apiBase/health"
if ($health.status -ne "ok") { throw "Backend health did not return status=ok." }

$null = Check-Endpoint "Frontend reachable" $webBase
$provider = Check-Endpoint "Provider status" "$apiBase/api/v1/providers/status"
if (-not $provider.configured -or -not $provider.model_configured) {
    Report-Gap "Target provider is not configured. Check the effective backend environment and restart the API."
}
else {
    Write-Host "[PASS] Target provider: $($provider.provider) / $($provider.model)" -ForegroundColor Green
}

if (-not $provider.independent_verifier_configured) {
    Report-Gap "Independent verifier is not configured. Set PROOFLOOP_VERIFIER_API_KEY, PROOFLOOP_VERIFIER_BASE_URL, PROOFLOOP_VERIFIER_MODEL and PROOFLOOP_VERIFIER_API_MODE."
}
elseif (-not $provider.verifier_model) {
    Report-Gap "Verifier model identifier is missing."
}
elseif ($provider.verifier_model -eq $provider.model) {
    Report-Gap "Verifier model matches the target model. Configure a genuinely separate verifier model."
}
else {
    Write-Host "[PASS] Separate verifier model configured: $($provider.verifier_model)" -ForegroundColor Green
}

$evidence = Check-Endpoint "Evidence library" "$apiBase/api/v1/evidence"
$count = @($evidence.items).Count
if ($count -lt 1) {
    Report-Gap "Evidence library is empty. Ingest an authorised source before the live check."
}
else {
    Write-Host "[PASS] Evidence sources available: $count" -ForegroundColor Green
}

if ($failures -gt 0) {
    Write-Host "`nPreflight blocked: $failures required item(s) are incomplete." -ForegroundColor Red
    Write-Host "Fix the items above and rerun .\scripts\demo-preflight.ps1." -ForegroundColor Yellow
    exit 1
}

if ($warnings -gt 0) {
    Write-Host "`nPreflight completed with $warnings warning(s). This is not full demo readiness." -ForegroundColor Yellow
}
else {
    Write-Host "`n[READY] API, frontend, target provider, separate verifier and evidence library are available." -ForegroundColor Green
}
Write-Host "No model call was made and no records were changed." -ForegroundColor Cyan
