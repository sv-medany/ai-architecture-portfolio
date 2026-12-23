# Runs the whole system with one command. Needs Docker Desktop, and Ollama unless you use -Offline.
#   .\demo.ps1 up [-Offline]     start everything and open the pages
#   .\demo.ps1 play [stage ...]  play the demo, one Enter per stage. Stages: system dates router policy campaign customers feedback release
#   .\demo.ps1 check             play the demo without stopping, then run every automated test
#   .\demo.ps1 publish <file>    publish a policy document while customers are chatting
#   .\demo.ps1 withdraw <name>   take a policy document away again
#   .\demo.ps1 status | logs | down | reset
param(
    [Parameter(Position = 0)][ValidateSet("up", "play", "check", "publish", "withdraw", "status", "logs", "down", "reset")][string]$Command = "status",
    [Parameter(Position = 1, ValueFromRemainingArguments = $true)][string[]]$Rest,
    [switch]$Offline
)
Set-Location $PSScriptRoot

function Invoke-Compose {
    docker compose @args
    if ($LASTEXITCODE -ne 0) { Write-Host "Stopped: docker compose $($args -join ' ')" -ForegroundColor Red; exit 1 }
}

function New-Secret { [guid]::NewGuid().ToString("N") }

function Initialize-Settings {
    if (-not (Test-Path .env)) {
        $lines = Get-Content .env.example | ForEach-Object { if ($_ -match "=change-me$") { $_ -replace "change-me$", (New-Secret) } else { $_ } }
        Set-Content -Path .env -Value $lines -Encoding ascii
        Write-Host "Made .env with random passwords"
    }
    $mode = if ($Offline) { "offline" } else { "ollama" }
    Set-Content -Path .env -Encoding ascii -Value ((Get-Content .env) -replace "^SANAD_MODE=.*", "SANAD_MODE=$mode")
}

function Start-Everything {
    Initialize-Settings
    Invoke-Compose build
    # Checks and warms up the models first, so a missing model is found now and not during the demo
    Invoke-Compose run --rm --no-deps assistant python -m sanad.check_models
    Invoke-Compose up -d --wait --wait-timeout 600
    Invoke-Compose run --rm history
    # Only now, because a job without history would publish empty lists
    Invoke-Compose exec airflow airflow dags unpause nightly_personalization
    Invoke-Compose exec airflow airflow dags unpause nightly_grading
    Write-Host ""
    Write-Host "Shop            http://localhost:8080"
    Write-Host "Customer groups http://localhost:8080/customers.html"
    Write-Host "Staff portal    http://localhost:8001   (noura, faisal or layla, password in .env)"
    Write-Host "Assistant       http://localhost:8000"
    Write-Host "Policy desk     http://localhost:8000/desk (mona)"
    Write-Host "Airflow         http://localhost:8088"
    Write-Host "MLflow          http://localhost:5000"
    Write-Host "Next: .\demo.ps1 play"
}

switch ($Command) {
    "up"       { Start-Everything }
    "play"     { Invoke-Compose run --rm demo python -m demo.play @Rest }
    "check"    { Invoke-Compose run --rm demo python -m demo.play --auto; Invoke-Compose run --rm --build tests }
    "publish"  { Invoke-Compose cp $Rest[0] "ingestion-worker:/app/data/policies/"; Start-Sleep 5; Invoke-Compose logs --tail 3 ingestion-worker }
    "withdraw" { Invoke-Compose exec ingestion-worker rm "/app/data/policies/$($Rest[0])"; Start-Sleep 5; Invoke-Compose logs --tail 3 ingestion-worker }
    "status"   { Invoke-Compose ps }
    "logs"     { Invoke-Compose logs --tail 50 @Rest }
    "down"     { Invoke-Compose --profile tools down }
    "reset"    { Invoke-Compose --profile tools down --volumes }
}
