# PowerShell DeFi Systems Health Check
# Run this script to check the health of all DeFi systems

Write-Host "DeFi Systems Health Check" -ForegroundColor Green
Write-Host "============================" -ForegroundColor Green

# Check Python processes
Write-Host "`nChecking Python Processes..." -ForegroundColor Yellow
$pythonProcesses = Get-Process python -ErrorAction SilentlyContinue

if ($pythonProcesses) {
    Write-Host "Found $($pythonProcesses.Count) Python processes running" -ForegroundColor Green
    $pythonProcesses | ForEach-Object {
        Write-Host "   - Process ID: $($_.Id), CPU: $($_.CPU), Memory: $([math]::Round($_.WorkingSet / 1MB, 2)) MB" -ForegroundColor White
    }
} else {
    Write-Host "No Python processes found" -ForegroundColor Red
}

# Check system files
Write-Host "`nChecking System Files..." -ForegroundColor Yellow

$systemFiles = @(
    "mev_bot_system.py",
    "flash_loan_system.py", 
    "yield_farming_system.py",
    "simple_get_eth.py",
    "production_config.json"
)

foreach ($file in $systemFiles) {
    if (Test-Path $file) {
        $size = (Get-Item $file).Length
        Write-Host "OK $file ($([math]::Round($size / 1KB, 2)) KB)" -ForegroundColor Green
    } else {
        Write-Host "MISSING $file" -ForegroundColor Red
    }
}

# Check dashboard files
Write-Host "`nChecking Dashboard Files..." -ForegroundColor Yellow

$dashboardFiles = @(
    "mev_bot_dashboard.html",
    "flash_loan_dashboard.html",
    "yield_farming_dashboard.html"
)

foreach ($dashboard in $dashboardFiles) {
    if (Test-Path $dashboard) {
        $size = (Get-Item $dashboard).Length
        Write-Host "OK $dashboard ($([math]::Round($size / 1KB, 2)) KB)" -ForegroundColor Green
    } else {
        Write-Host "MISSING $dashboard" -ForegroundColor Red
    }
}

# Check deployment structure
Write-Host "`nChecking Deployment Structure..." -ForegroundColor Yellow

if (Test-Path "production_deployment") {
    Write-Host "Production deployment directory exists" -ForegroundColor Green
    
    $deploymentDirs = @(
        "production_deployment\systems",
        "production_deployment\services", 
        "production_deployment\monitoring"
    )
    
    foreach ($dir in $deploymentDirs) {
        if (Test-Path $dir) {
            $fileCount = (Get-ChildItem $dir -File).Count
            Write-Host "OK $dir ($fileCount files)" -ForegroundColor Green
        } else {
            Write-Host "MISSING $dir" -ForegroundColor Red
        }
    }
} else {
    Write-Host "Production deployment directory missing" -ForegroundColor Red
}

# Check configuration
Write-Host "`nChecking Configuration..." -ForegroundColor Yellow

if (Test-Path "production_config.json") {
    try {
        $config = Get-Content "production_config.json" | ConvertFrom-Json
        Write-Host "Production configuration loaded" -ForegroundColor Green
        Write-Host "   - Version: $($config.deployment_info.version)" -ForegroundColor White
        Write-Host "   - Environment: $($config.deployment_info.environment)" -ForegroundColor White
        Write-Host "   - Systems enabled: $($config.systems.PSObject.Properties.Name -join ', ')" -ForegroundColor White
    } catch {
        Write-Host "Error reading configuration: $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "Production configuration missing" -ForegroundColor Red
}

# System status summary
Write-Host "`nSystem Status Summary" -ForegroundColor Cyan
Write-Host "=======================" -ForegroundColor Cyan

$totalSystems = 4
$runningSystems = $pythonProcesses.Count
$healthScore = [math]::Round(($runningSystems / $totalSystems) * 100, 1)

Write-Host "Systems Running: $runningSystems/$totalSystems" -ForegroundColor White
Write-Host "Health Score: $healthScore%" -ForegroundColor $(if($healthScore -ge 75){"Green"}elseif($healthScore -ge 50){"Yellow"}else{"Red"})

if ($healthScore -ge 75) {
    Write-Host "All systems healthy! Ready for production." -ForegroundColor Green
} elseif ($healthScore -ge 50) {
    Write-Host "Some systems need attention." -ForegroundColor Yellow
} else {
    Write-Host "Critical issues detected!" -ForegroundColor Red
}

Write-Host "`nDeFi Systems Health Check Complete!" -ForegroundColor Green 