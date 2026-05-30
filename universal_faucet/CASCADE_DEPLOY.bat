@echo off
setlocal enabledelayedexpansion

REM Universal Faucet - Cascade Deployment Launcher
REM ==============================================
REM Intelligent cascade deployment with validation and rollback

echo.
echo ============================================================
echo UNIVERSAL FAUCET - CASCADE DEPLOYMENT LAUNCHER
echo ============================================================
echo.
echo Intelligent cascade deployment with validation and rollback
echo Safe, gradual deployments with monitoring
echo.
echo ============================================================
echo.

REM Check if version is provided
if "%1"=="" (
    echo ERROR: Version number required
    echo.
    echo Usage: CASCADE_DEPLOY.bat [VERSION] [OPTIONS]
    echo.
    echo Examples:
    echo   CASCADE_DEPLOY.bat 1.0.0
    echo   CASCADE_DEPLOY.bat 2.1.3 --force
    echo   CASCADE_DEPLOY.bat 1.5.0 --stages validation build test
    echo.
    echo Options:
    echo   --force     Force deployment without validation
    echo   --stages    Specify deployment stages
    echo.
    pause
    exit /b 1
)

set VERSION=%1
shift

REM Parse additional arguments
set FORCE_FLAG=
set STAGES_FLAG=

:parse_args
if "%1"=="" goto :start_deployment
if "%1"=="--force" (
    set FORCE_FLAG=--force
    shift
    goto :parse_args
)
if "%1"=="--stages" (
    set STAGES_FLAG=--stages
    shift
    :collect_stages
    if "%1"=="" goto :start_deployment
    set STAGES_FLAG=%STAGES_FLAG% %1
    shift
    goto :collect_stages
)
shift
goto :parse_args

:start_deployment
echo.
echo Starting cascade deployment for version: %VERSION%
echo.

REM Check Python availability
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not available
    echo Please install Python and try again
    pause
    exit /b 1
)

REM Check Docker availability
docker --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not available
    echo Please install Docker and try again
    pause
    exit /b 1
)

REM Check if cascade_deploy.py exists
if not exist "cascade_deploy.py" (
    echo ERROR: cascade_deploy.py not found
    echo Please ensure you are in the correct directory
    pause
    exit /b 1
)

echo.
echo ============================================================
echo PRE-DEPLOYMENT CHECKS
echo ============================================================
echo.

REM Check system health
echo Checking system health...
python -c "import sys; sys.path.append('.'); from src.faucet_controller import FaucetController, NetworkConfig; from src.rank_logic import RankConfig; c = FaucetController({'test': NetworkConfig('http://localhost:8545', 31337, 'auto', '1 ETH', '', '')}, RankConfig()); print('System health check passed')" 2>nul
if errorlevel 1 (
    echo WARNING: System health check failed
    echo Continuing with deployment...
    echo.
)

REM Check dependencies
echo Checking dependencies...
python -c "import fastapi, web3, requests; print('Dependencies check passed')" 2>nul
if errorlevel 1 (
    echo ERROR: Missing dependencies
    echo Please install required packages: pip install fastapi web3 requests
    pause
    exit /b 1
)

echo.
echo ============================================================
echo CASCADE DEPLOYMENT INITIATED
echo ============================================================
echo.

REM Execute cascade deployment
echo Executing cascade deployment...
echo.

if "%STAGES_FLAG%"=="" (
    python cascade_deploy.py %VERSION% %FORCE_FLAG%
) else (
    python cascade_deploy.py %VERSION% %FORCE_FLAG% %STAGES_FLAG%
)

set DEPLOYMENT_RESULT=%errorlevel%

echo.
echo ============================================================
echo DEPLOYMENT COMPLETED
echo ============================================================
echo.

if %DEPLOYMENT_RESULT%==0 (
    echo SUCCESS: Cascade deployment completed successfully!
    echo.
    echo Deployment Summary:
    echo - Version: %VERSION%
    echo - Status: SUCCESS
    echo - All stages completed
    echo.
    echo The Universal Faucet is now live and ready for production!
    echo.
    echo Access your faucet at: http://localhost:8000
    echo API Documentation: http://localhost:8000/docs
    echo Health Check: http://localhost:8000/health
    echo.
) else (
    echo FAILURE: Cascade deployment failed!
    echo.
    echo Deployment Summary:
    echo - Version: %VERSION%
    echo - Status: FAILED
    echo - Rollback may have been triggered
    echo.
    echo Please check the logs above for details
    echo.
)

echo ============================================================
echo DEPLOYMENT LOGS
echo ============================================================
echo.

REM Show recent logs if available
if exist "deployment.log" (
    echo Recent deployment logs:
    echo.
    type deployment.log
    echo.
) else (
    echo No deployment logs found
    echo.
)

echo ============================================================
echo NEXT STEPS
echo ============================================================
echo.

if %DEPLOYMENT_RESULT%==0 (
    echo 1. Monitor system health: http://localhost:8000/health
    echo 2. Test API endpoints: http://localhost:8000/docs
    echo 3. Check system stats: http://localhost:8000/status/system
    echo 4. Monitor logs: docker logs production-faucet
    echo 5. Scale if needed: docker-compose up -d --scale api=3
    echo.
    echo Your Universal Faucet is ready for production use!
    echo.
) else (
    echo 1. Review error logs above
    echo 2. Check system dependencies
    echo 3. Verify Docker containers
    echo 4. Run manual tests: python test_coverage.py
    echo 5. Retry deployment: CASCADE_DEPLOY.bat %VERSION%
    echo.
    echo Please resolve issues before retrying deployment
    echo.
)

echo ============================================================
echo.

REM Ask user if they want to open the dashboard
set /p OPEN_DASHBOARD="Open dashboard in browser? (y/n): "
if /i "%OPEN_DASHBOARD%"=="y" (
    start http://localhost:8000
    start http://localhost:8000/docs
)

echo.
echo Cascade deployment process completed.
echo.
pause 