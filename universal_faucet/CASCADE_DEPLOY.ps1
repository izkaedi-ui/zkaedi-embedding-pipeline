#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Universal Faucet - Cascade Deployment Launcher
    
.DESCRIPTION
    Intelligent cascade deployment with validation and rollback capabilities.
    Safe, gradual deployments with monitoring and automatic rollback.
    
.PARAMETER Version
    Version number to deploy (e.g., "1.0.0")
    
.PARAMETER Force
    Force deployment without validation
    
.PARAMETER Stages
    Specific deployment stages to execute
    
.EXAMPLE
    .\CASCADE_DEPLOY.ps1 -Version "1.0.0"
    
.EXAMPLE
    .\CASCADE_DEPLOY.ps1 -Version "2.1.3" -Force
    
.EXAMPLE
    .\CASCADE_DEPLOY.ps1 -Version "1.5.0" -Stages "validation", "build", "test"
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$Version,
    
    [Parameter(Mandatory = $false)]
    [switch]$Force,
    
    [Parameter(Mandatory = $false)]
    [string[]]$Stages
)

# Set encoding for Windows compatibility
if ($PSVersionTable.Platform -eq "Win32NT") {
    $OutputEncoding = [System.Text.Encoding]::UTF8
}

# Color functions
function Write-Success { param($Message) Write-Host $Message -ForegroundColor Green }
function Write-Error { param($Message) Write-Host $Message -ForegroundColor Red }
function Write-Warning { param($Message) Write-Host $Message -ForegroundColor Yellow }
function Write-Info { param($Message) Write-Host $Message -ForegroundColor Cyan }

# Banner
Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "UNIVERSAL FAUCET - CASCADE DEPLOYMENT LAUNCHER" -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""
Write-Host "Intelligent cascade deployment with validation and rollback" -ForegroundColor White
Write-Host "Safe, gradual deployments with monitoring" -ForegroundColor White
Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

# Validate version format
if ($Version -notmatch '^\d+\.\d+\.\d+$') {
    Write-Error "ERROR: Invalid version format. Expected format: X.Y.Z (e.g., 1.0.0)"
    exit 1
}

Write-Info "Starting cascade deployment for version: $Version"
Write-Host ""

# Check Python availability
Write-Info "Checking Python availability..."
try {
    $pythonVersion = python --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Python not found"
    }
    Write-Success "Python available: $pythonVersion"
}
catch {
    Write-Error "ERROR: Python is not available"
    Write-Error "Please install Python and try again"
    exit 1
}

# Check Docker availability
Write-Info "Checking Docker availability..."
try {
    $dockerVersion = docker --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Docker not found"
    }
    Write-Success "Docker available: $dockerVersion"
}
catch {
    Write-Error "ERROR: Docker is not available"
    Write-Error "Please install Docker and try again"
    exit 1
}

# Check if cascade_deploy.py exists
Write-Info "Checking deployment script..."
if (-not (Test-Path "cascade_deploy.py")) {
    Write-Error "ERROR: cascade_deploy.py not found"
    Write-Error "Please ensure you are in the correct directory"
    exit 1
}
Write-Success "Deployment script found"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "PRE-DEPLOYMENT CHECKS" -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

# Check system health
Write-Info "Checking system health..."
try {
    $healthCheck = python -c "import sys; sys.path.append('.'); from src.faucet_controller import FaucetController, NetworkConfig; from src.rank_logic import RankConfig; c = FaucetController({'test': NetworkConfig('http://localhost:8545', 31337, 'auto', '1 ETH', '', '')}, RankConfig()); print('System health check passed')" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Success "System health check passed"
    }
    else {
        Write-Warning "WARNING: System health check failed"
        Write-Warning "Continuing with deployment..."
    }
}
catch {
    Write-Warning "WARNING: System health check failed"
    Write-Warning "Continuing with deployment..."
}

# Check dependencies
Write-Info "Checking dependencies..."
try {
    $depCheck = python -c "import fastapi, web3, requests; print('Dependencies check passed')" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Dependencies check passed"
    }
    else {
        throw "Dependencies missing"
    }
}
catch {
    Write-Error "ERROR: Missing dependencies"
    Write-Error "Please install required packages: pip install fastapi web3 requests"
    exit 1
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "CASCADE DEPLOYMENT INITIATED" -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

# Build command arguments
$args = @($Version)
if ($Force) {
    $args += "--force"
}
if ($Stages) {
    $args += "--stages"
    $args += $Stages
}

# Execute cascade deployment
Write-Info "Executing cascade deployment..."
Write-Host ""

try {
    $deploymentResult = python cascade_deploy.py @args
    $deploymentSuccess = $LASTEXITCODE -eq 0
}
catch {
    Write-Error "ERROR: Deployment execution failed: $_"
    $deploymentSuccess = $false
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "DEPLOYMENT COMPLETED" -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

if ($deploymentSuccess) {
    Write-Success "SUCCESS: Cascade deployment completed successfully!"
    Write-Host ""
    Write-Host "Deployment Summary:" -ForegroundColor White
    Write-Host "- Version: $Version" -ForegroundColor White
    Write-Host "- Status: SUCCESS" -ForegroundColor Green
    Write-Host "- All stages completed" -ForegroundColor Green
    Write-Host ""
    Write-Success "The Universal Faucet is now live and ready for production!"
    Write-Host ""
    Write-Host "Access your faucet at: http://localhost:8000" -ForegroundColor Cyan
    Write-Host "API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
    Write-Host "Health Check: http://localhost:8000/health" -ForegroundColor Cyan
    Write-Host ""
}
else {
    Write-Error "FAILURE: Cascade deployment failed!"
    Write-Host ""
    Write-Host "Deployment Summary:" -ForegroundColor White
    Write-Host "- Version: $Version" -ForegroundColor White
    Write-Host "- Status: FAILED" -ForegroundColor Red
    Write-Host "- Rollback may have been triggered" -ForegroundColor Yellow
    Write-Host ""
    Write-Error "Please check the logs above for details"
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Blue
Write-Host "DEPLOYMENT LOGS" -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

# Show recent logs if available
if (Test-Path "deployment.log") {
    Write-Info "Recent deployment logs:"
    Write-Host ""
    Get-Content "deployment.log" -Tail 20
    Write-Host ""
}
else {
    Write-Info "No deployment logs found"
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Blue
Write-Host "NEXT STEPS" -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

if ($deploymentSuccess) {
    Write-Host "1. Monitor system health: http://localhost:8000/health" -ForegroundColor White
    Write-Host "2. Test API endpoints: http://localhost:8000/docs" -ForegroundColor White
    Write-Host "3. Check system stats: http://localhost:8000/status/system" -ForegroundColor White
    Write-Host "4. Monitor logs: docker logs production-faucet" -ForegroundColor White
    Write-Host "5. Scale if needed: docker-compose up -d --scale api=3" -ForegroundColor White
    Write-Host ""
    Write-Success "Your Universal Faucet is ready for production use!"
    Write-Host ""
}
else {
    Write-Host "1. Review error logs above" -ForegroundColor White
    Write-Host "2. Check system dependencies" -ForegroundColor White
    Write-Host "3. Verify Docker containers" -ForegroundColor White
    Write-Host "4. Run manual tests: python test_coverage.py" -ForegroundColor White
    Write-Host "5. Retry deployment: .\CASCADE_DEPLOY.ps1 -Version $Version" -ForegroundColor White
    Write-Host ""
    Write-Warning "Please resolve issues before retrying deployment"
    Write-Host ""
}

Write-Host "============================================================" -ForegroundColor Blue
Write-Host ""

# Ask user if they want to open the dashboard
$openDashboard = Read-Host "Open dashboard in browser? (y/n)"
if ($openDashboard -eq "y" -or $openDashboard -eq "Y") {
    try {
        Start-Process "http://localhost:8000"
        Start-Process "http://localhost:8000/docs"
        Write-Success "Dashboard opened in browser"
    }
    catch {
        Write-Warning "Failed to open dashboard: $_"
    }
}

Write-Host ""
Write-Info "Cascade deployment process completed."
Write-Host ""

# Wait for user input
Read-Host "Press Enter to continue" 