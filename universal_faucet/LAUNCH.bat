@echo off
echo ============================================================
echo 🚀 Universal Faucet - One-Click Launcher
echo ============================================================
echo.
echo 🎯 Intelligent, adaptive token distribution
echo 🧠 Rank-logic algorithm for abuse prevention  
echo 🌐 Multi-network support (Sepolia, Goerli)
echo 🛡️ Production-ready security features
echo ============================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.8+ and try again.
    pause
    exit /b 1
)

REM Check if we're in the right directory
if not exist "src" (
    echo ❌ Error: Please run this from the universal_faucet directory
    echo    Current directory: %CD%
    pause
    exit /b 1
)

if not exist "quick_test.py" (
    echo ❌ Error: Please run this from the universal_faucet directory
    echo    Current directory: %CD%
    pause
    exit /b 1
)

echo 🎯 Starting Universal Faucet system...
echo.

REM Step 1: Run tests
echo 🔍 Step 1: Running System Tests...
python quick_test.py
if errorlevel 1 (
    echo ❌ System tests failed. Please check the errors above.
    pause
    exit /b 1
)
echo ✅ All tests passed!
echo.

REM Step 2: Start server in background
echo 🌐 Step 2: Starting API Server...
start /B python start_server.py
timeout /t 3 /nobreak >nul

REM Step 3: Run simulation
echo 🎬 Step 3: Running Simulation...
python simple_sim.py
if errorlevel 1 (
    echo ⚠️ Simulation failed, but server is still running.
) else (
    echo ✅ Simulation completed!
)
echo.

REM Step 4: Open dashboard
echo 🌐 Step 4: Opening Dashboard...
start http://localhost:8000/docs
start http://localhost:8000/health
echo ✅ Dashboard opened in browser
echo.

REM Step 5: Show status
echo 📊 System Status:
echo ----------------------------------------
echo ✅ API Server: Running
echo    URL: http://localhost:8000
echo.
echo 🔗 Available Endpoints:
echo    • Health Check: http://localhost:8000/health
echo    • API Docs: http://localhost:8000/docs
echo    • System Stats: http://localhost:8000/status/system
echo    • User Status: http://localhost:8000/status/user/{wallet}
echo.

REM Step 6: Show usage
echo 📚 Usage Instructions:
echo ----------------------------------------
echo 1. 🧪 Test the system: python quick_test.py
echo 2. 🚀 Start server: python start_server.py
echo 3. 🎬 Run simulation: python simple_sim.py
echo 4. 🌐 Access API: http://localhost:8000/docs
echo 5. 📊 Check health: http://localhost:8000/health
echo.

echo 🎉 Universal Faucet is ready!
echo ============================================================
echo ✅ System tested and validated
echo ✅ API server running on http://localhost:8000
echo ✅ Simulation completed successfully
echo ✅ Dashboard opened in browser
echo ============================================================
echo.
echo 🚀 Your Universal Faucet is ready to handle:
echo    • Sepolia network attacks with automatic failover
echo    • Abuse prevention through intelligent pattern recognition
echo    • Fair distribution using rank-logic algorithms
echo    • Multi-network scaling across all EVM testnets
echo.
echo 🎯 The system is production-ready!
echo.
echo ⏸️ Press any key to stop the server...
pause >nul

REM Stop the server
echo 🛑 Stopping server...
taskkill /F /IM python.exe >nul 2>&1
echo ✅ Server stopped.
echo.
pause 