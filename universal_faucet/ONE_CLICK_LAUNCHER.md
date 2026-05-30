# 🚀 Universal Faucet - One-Click Launcher

## 🎯 **One-Click Deployment**

The Universal Faucet system now includes **one-click launchers** for easy deployment and testing!

### **📋 Available Launchers**

| Platform | File | Description |
|----------|------|-------------|
| **Cross-Platform** | `launch.py` | Python launcher with full automation |
| **Windows** | `LAUNCH.bat` | Windows batch file launcher |
| **PowerShell** | `LAUNCH.ps1` | PowerShell script with colored output |

### **🚀 How to Use**

#### **Option 1: Python Launcher (Recommended)**
```bash
# Navigate to the universal_faucet directory
cd universal_faucet

# Run the one-click launcher
python launch.py
```

#### **Option 2: Windows Batch File**
```bash
# Double-click LAUNCH.bat or run:
LAUNCH.bat
```

#### **Option 3: PowerShell Script**
```powershell
# Run PowerShell script:
.\LAUNCH.ps1
```

### **🎬 What the Launcher Does**

The one-click launcher automatically performs these steps:

1. **🔍 System Tests**
   - Runs comprehensive test suite
   - Validates all components
   - Checks dependencies

2. **🌐 Start API Server**
   - Launches FastAPI server
   - Opens on http://localhost:8000
   - Validates server health

3. **🎬 Run Simulation**
   - Executes faucet simulation
   - Shows real-world scenarios
   - Displays performance metrics

4. **🌐 Open Dashboard**
   - Opens API documentation
   - Shows health check page
   - Provides system status

5. **📊 Show Status**
   - Displays system health
   - Lists available endpoints
   - Shows usage instructions

### **📊 Expected Output**

```
============================================================
🚀 Universal Faucet - One-Click Launcher
============================================================
🎯 Intelligent, adaptive token distribution
🧠 Rank-logic algorithm for abuse prevention
🌐 Multi-network support (Sepolia, Goerli)
🛡️ Production-ready security features
============================================================

🎯 Starting Universal Faucet system...

🔍 Step 1: Running System Tests...
✅ All tests passed!

🌐 Step 2: Starting API Server...
✅ API server started successfully!

🎬 Step 3: Running Simulation...
✅ Simulation completed!
📊 Success Rate: 61.22%

🌐 Step 4: Opening Dashboard...
✅ Dashboard opened in browser

📊 System Status:
----------------------------------------
✅ API Server: Running
   URL: http://localhost:8000

🔗 Available Endpoints:
   • Health Check: http://localhost:8000/health
   • API Docs: http://localhost:8000/docs
   • System Stats: http://localhost:8000/status/system
   • User Status: http://localhost:8000/status/user/{wallet}

🎉 Universal Faucet is ready!
============================================================
✅ System tested and validated
✅ API server running on http://localhost:8000
✅ Simulation completed successfully
✅ Dashboard opened in browser
============================================================

🚀 Your Universal Faucet is ready to handle:
   • Sepolia network attacks with automatic failover
   • Abuse prevention through intelligent pattern recognition
   • Fair distribution using rank-logic algorithms
   • Multi-network scaling across all EVM testnets

🎯 The system is production-ready!
```

### **🔧 System Requirements**

- **Python 3.8+** installed and in PATH
- **Dependencies** installed (run `pip install -r requirements.txt`)
- **Universal Faucet** directory structure intact

### **🚨 Troubleshooting**

#### **Common Issues:**

**1. Python Not Found**
```bash
# Install Python 3.8+ from python.org
# Make sure it's added to PATH
python --version
```

**2. Missing Dependencies**
```bash
# Install all dependencies
pip install web3 eth-account eth-utils fastapi uvicorn python-multipart numpy scipy pydantic python-dotenv structlog prometheus-client
```

**3. Wrong Directory**
```bash
# Make sure you're in the universal_faucet directory
cd universal_faucet
ls  # Should show src/, quick_test.py, etc.
```

**4. Port Already in Use**
```bash
# Kill existing process
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### **🎯 Success Indicators**

✅ **All tests pass**: System components validated
✅ **Server starts**: API server running on port 8000
✅ **Simulation runs**: Real-world scenarios tested
✅ **Dashboard opens**: Browser shows API documentation
✅ **Health check works**: Server responds to requests

### **🌐 Access Points**

Once launched, you can access:

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **System Stats**: http://localhost:8000/status/system
- **User Status**: http://localhost:8000/status/user/{wallet}

### **🛑 Stopping the System**

- **Python Launcher**: Press `Ctrl+C` to stop server
- **Batch File**: Press any key to stop server
- **PowerShell**: Press `Ctrl+C` to stop server

### **🎉 Ready for Production!**

The one-click launcher ensures your Universal Faucet is:

1. **✅ Fully Tested**: All components validated
2. **✅ Server Running**: API available for requests
3. **✅ Simulation Complete**: Real-world scenarios tested
4. **✅ Dashboard Open**: Easy access to system features
5. **✅ Production Ready**: Ready for real deployment

**Your Universal Faucet is now ready to handle Sepolia network attacks and provide intelligent, adaptive token distribution!** 🚀✨ 