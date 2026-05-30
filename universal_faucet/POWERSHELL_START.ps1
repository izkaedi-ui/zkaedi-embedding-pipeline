# PowerShell DeFi Systems Starter
# Run this script to start all DeFi systems

Write-Host "Starting DeFi Systems on PowerShell..." -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green

# Check if we're in the right directory
if (-not (Test-Path "production_config.json")) {
    Write-Host "Error: production_config.json not found!" -ForegroundColor Red
    Write-Host "Please run this script from the universal_faucet directory" -ForegroundColor Yellow
    exit 1
}

Write-Host "Found production configuration" -ForegroundColor Green

# Start MEV Bot System
Write-Host "Starting MEV Bot System..." -ForegroundColor Cyan
if (Test-Path "mev_bot_system.py") {
    Start-Process python -ArgumentList "mev_bot_system.py" -WindowStyle Normal
    Write-Host "MEV Bot started" -ForegroundColor Green
}
else {
    Write-Host "MEV Bot system not found" -ForegroundColor Red
}

# Start Flash Loan System
Write-Host "Starting Flash Loan System..." -ForegroundColor Cyan
if (Test-Path "flash_loan_system.py") {
    Start-Process python -ArgumentList "flash_loan_system.py" -WindowStyle Normal
    Write-Host "Flash Loan started" -ForegroundColor Green
}
else {
    Write-Host "Flash Loan system not found" -ForegroundColor Red
}

# Start Yield Farming System
Write-Host "Starting Yield Farming System..." -ForegroundColor Cyan
if (Test-Path "yield_farming_system.py") {
    Start-Process python -ArgumentList "yield_farming_system.py" -WindowStyle Normal
    Write-Host "Yield Farming started" -ForegroundColor Green
}
else {
    Write-Host "Yield Farming system not found" -ForegroundColor Red
}

# Start Faucet System
Write-Host "Starting Faucet System..." -ForegroundColor Cyan
if (Test-Path "simple_get_eth.py") {
    Start-Process python -ArgumentList "simple_get_eth.py" -WindowStyle Normal
    Write-Host "Faucet started" -ForegroundColor Green
}
else {
    Write-Host "Faucet system not found" -ForegroundColor Red
}

Write-Host ""
Write-Host "All DeFi systems started!" -ForegroundColor Green
Write-Host ""
Write-Host "To view dashboards:" -ForegroundColor Yellow
Write-Host "   - Open mev_bot_dashboard.html in your browser" -ForegroundColor White
Write-Host "   - Open flash_loan_dashboard.html in your browser" -ForegroundColor White
Write-Host "   - Open yield_farming_dashboard.html in your browser" -ForegroundColor White
Write-Host ""
Write-Host "To check system status:" -ForegroundColor Yellow
Write-Host "   Get-Process python" -ForegroundColor White
Write-Host ""
Write-Host "Your DeFi systems are now running and ready to generate profits!" -ForegroundColor Green 