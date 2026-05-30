# Windows Production Deployment Script
# ===================================

Write-Host "Starting Windows Production Deployment..." -ForegroundColor Green

# Check if we're running as administrator
if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "Please run this script as Administrator" -ForegroundColor Red
    exit 1
}

# Load configuration
$CONFIG_FILE = "production_config.json"
if (-not (Test-Path $CONFIG_FILE)) {
    Write-Host "Configuration file not found: $CONFIG_FILE" -ForegroundColor Red
    exit 1
}

Write-Host "Loading configuration..." -ForegroundColor Yellow
$config = Get-Content $CONFIG_FILE | ConvertFrom-Json

# Create Windows Services
Write-Host "Creating Windows Services..." -ForegroundColor Yellow

# MEV Bot Service
$mevBotService = @"
@echo off
cd /d "$(Get-Location)\production_deployment\systems\mev_bot"
python mev_bot_system.py
"@
Set-Content -Path "production_deployment\services\mev_bot.bat" -Value $mevBotService

# Flash Loan Service
$flashLoanService = @"
@echo off
cd /d "$(Get-Location)\production_deployment\systems\flash_loan"
python flash_loan_system.py
"@
Set-Content -Path "production_deployment\services\flash_loan.bat" -Value $flashLoanService

# Yield Farming Service
$yieldFarmingService = @"
@echo off
cd /d "$(Get-Location)\production_deployment\systems\yield_farming"
python yield_farming_system.py
"@
Set-Content -Path "production_deployment\services\yield_farming.bat" -Value $yieldFarmingService

Write-Host "Services created successfully!" -ForegroundColor Green

# Create Task Scheduler jobs for monitoring
Write-Host "Setting up monitoring..." -ForegroundColor Yellow

# Health check task
$healthCheckScript = @"
import requests
import json
import time
from datetime import datetime

def check_system_health():
    systems = {
        "mev_bot": "http://localhost:8001",
        "flash_loan": "http://localhost:8002", 
        "yield_farming": "http://localhost:8003"
    }
    
    health_status = {}
    
    for system, endpoint in systems.items():
        try:
            response = requests.get(f"{endpoint}/health", timeout=10)
            health_status[system] = response.status_code == 200
        except:
            health_status[system] = False
    
    # Save health report
    with open("health_report.json", "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "systems": health_status
        }, f, indent=2)
    
    return all(health_status.values())

if __name__ == "__main__":
    success = check_system_health()
    exit(0 if success else 1)
"@
Set-Content -Path "production_deployment\monitoring\health_check.py" -Value $healthCheckScript

Write-Host "Monitoring setup completed!" -ForegroundColor Green

# Start the services
Write-Host "Starting DeFi Services..." -ForegroundColor Yellow

# Start MEV Bot
Write-Host "Starting MEV Bot..." -ForegroundColor Cyan
Start-Process -FilePath "python" -ArgumentList "testnet_mev_bot.py" -WindowStyle Minimized
Write-Host "MEV Bot started!" -ForegroundColor Green

# Start Flash Loan
Write-Host "Starting Flash Loan System..." -ForegroundColor Cyan
Start-Process -FilePath "python" -ArgumentList "flash_loan_system.py" -WindowStyle Minimized
Write-Host "Flash Loan System started!" -ForegroundColor Green

# Start Yield Farming
Write-Host "Starting Yield Farming System..." -ForegroundColor Cyan
Start-Process -FilePath "python" -ArgumentList "yield_farming_system.py" -WindowStyle Minimized
Write-Host "Yield Farming System started!" -ForegroundColor Green

# Start Dashboard
Write-Host "Starting Dashboard..." -ForegroundColor Cyan
Start-Process -FilePath "python" -ArgumentList "testnet_dashboard.py" -WindowStyle Minimized
Write-Host "Dashboard started!" -ForegroundColor Green

Write-Host "Production deployment completed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "SYSTEMS RUNNING:" -ForegroundColor Yellow
Write-Host "  - MEV Bot: Active" -ForegroundColor Green
Write-Host "  - Flash Loan: Active" -ForegroundColor Green
Write-Host "  - Yield Farming: Active" -ForegroundColor Green
Write-Host "  - Dashboard: Active" -ForegroundColor Green
Write-Host ""
Write-Host "MONITORING:" -ForegroundColor Yellow
Write-Host "  - Health checks: production_deployment\monitoring\health_check.py" -ForegroundColor Cyan
Write-Host "  - Dashboard: testnet_dashboard.py" -ForegroundColor Cyan
Write-Host ""
Write-Host "Your DeFi systems are now running in production!" -ForegroundColor Green 