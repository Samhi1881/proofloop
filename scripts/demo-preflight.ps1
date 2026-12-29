$ErrorActionPreference = "Stop"

$apiBase = if ($env:PROOFLOOP_API_URL) { $env:PROOFLOOP_API_URL.TrimEnd("/") } else { "http://127.0.0.1:8000" }
$webBase = if ($env:PROOFLOOP_WEB_URL) { $env:PROOFLOOP_WEB_URL.TrimEnd("/") } else { "http://localhost:3000" }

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

Write-Host "`nProofLoop demo preflight" -ForegroundColor Cyan
$health = Check-Endpoint "Backend health" "$apiBase/health"
if ($health.status -ne "ok") { throw "Backend health did not return status=ok." }

$web = Check-Endpoint "Frontend reachable" $webBase
$provider = Check-Endpoint "Provider status" "$apiBase/api/v1/providers/status"
if (-not $provider.configured -or -not $provider.model_configured) {
    throw "Target provider is not configured. Check backend/.env and restart the backend."
}
Write-Host "[PASS] Target provider: $($provider.provider) / $($provider.model)" -ForegroundColor Green

if (-not $provider.independent_verifier_configured) {
    Write-Host "[WARN] Independent verifier is not configured. The demo can run, but it will not demonstrate provider separation." -ForegroundColor Yellow
}
else {
    Write-Host "[PASS] Independent verifier: $($provider.verifier_model)" -ForegroundColor Green
}

$evidence = Check-Endpoint "Evidence library" "$apiBase/api/v1/evidence"
$count = @($evidence.items).Count
if ($count -lt 1) {
    Write-Host "[WARN] Evidence library is empty. Add an authorised source in Evidence explorer before the live check." -ForegroundColor Yellow
}
else {
    Write-Host "[PASS] Evidence sources available: $count" -ForegroundColor Green
}

Write-Host "`nPreflight complete. No model call was made and no records were changed." -ForegroundColor Cyan
