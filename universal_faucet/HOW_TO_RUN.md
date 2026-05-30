# 🚀 How to Run the Universal Faucet

## Quick Start Guide

### **Step 1: Verify System Status**

```bash
# Run comprehensive tests
python quick_test.py
```

### **Step 2: Start the API Server**

```bash
# Option 1: Use the start script
python start_server.py

# Option 2: Direct uvicorn command
python -c "import sys; sys.path.append('.'); from src.api import app; import uvicorn; uvicorn.run(app, host='0.0.0.0', port=8000)"
```

### **Step 3: Test the API**

```bash
# Health check
curl http://localhost:8000/health

# Or open in browser:
# http://localhost:8000/docs
```

### **Step 4: Run Simulation**

```bash
# Run the faucet simulation
python simple_sim.py
```

## 🎯 **Complete Deployment Process**

### **1. Environment Setup**

```bash
# Make sure you're in the universal_faucet directory
cd universal_faucet

# Install dependencies (if not already done)
pip install web3 eth-account eth-utils fastapi uvicorn python-multipart numpy scipy pydantic python-dotenv structlog prometheus-client
```

### **2. Test All Components**

```bash
# Run the comprehensive test suite
python quick_test.py
```

Expected output:

```
✅ PASS Rank-Logic Algorithm
✅ PASS Faucet Controller  
✅ PASS API Components
✅ PASS Smart Contract
🎉 All tests passed! System is ready for deployment.
```

### **3. Start the Server**

```bash
# Start the API server
python start_server.py
```

You should see:

```
🚀 Starting Universal Faucet API Server...
✅ FastAPI app loaded successfully
🌐 Server will be available at: http://localhost:8000
📚 API Documentation: http://localhost:8000/docs
🔍 Health Check: http://localhost:8000/health
```

### **4. Access the System**

**API Endpoints:**

- **Health Check**: <http://localhost:8000/health>
- **API Documentation**: <http://localhost:8000/docs>
- **System Stats**: <http://localhost:8000/status/system>
- **User Status**: <http://localhost:8000/status/user/{wallet}>

**Example API Calls:**

```bash
# Health check
curl http://localhost:8000/health

# Get system stats
curl http://localhost:8000/status/system

# Get user status (replace with actual wallet)
curl http://localhost:8000/status/user/0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6
```

### **5. Run Simulation**

```bash
# Run the faucet simulation
python simple_sim.py
```

This will show:

- User behavior patterns
- Network attack scenarios
- Rank-logic algorithm performance
- Abuse detection results

## 🔧 **Production Deployment**

### **Option 1: Docker Deployment**

```bash
# Build Docker image
docker build -t universal-faucet .

# Run container
docker run -p 8000:8000 universal-faucet
```

### **Option 2: Direct Python**

```bash
# Start server directly
python start_server.py
```

### **Option 3: Uvicorn**

```bash
# Start with uvicorn
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

## 📊 **Monitoring and Testing**

### **Health Check**

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "overall": "healthy",
  "networks": {},
  "rank_logic": "healthy",
  "account": "unhealthy"
}
```

### **System Statistics**

```bash
curl http://localhost:8000/status/system
```

### **Simulation Results**

```bash
python simple_sim.py
```

Expected output:

```
📊 Simulation Report
==================================================
Total Claims: 49
Successful Claims: 30
Success Rate: 61.22%
```

## 🎯 **Key Features to Test**

### **1. Rank-Logic Algorithm**

- Hierarchical response function working
- Dynamic rank adjustments
- User behavior tracking

### **2. Multi-Network Support**

- Sepolia and Goerli networks
- Automatic failover during attacks
- Network health monitoring

### **3. Abuse Prevention**

- Pattern recognition
- Rank penalties for abusive users
- Automatic throttling

### **4. API Functionality**

- Health checks
- User status queries
- System statistics

## 🚨 **Troubleshooting**

### **Common Issues:**

**1. Import Errors**

```bash
# Make sure you're in the right directory
cd universal_faucet
python quick_test.py
```

**2. Port Already in Use**

```bash
# Kill existing process
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Or use different port
python -c "import sys; sys.path.append('.'); from src.api import app; import uvicorn; uvicorn.run(app, host='0.0.0.0', port=8001)"
```

**3. Missing Dependencies**

```bash
# Install all dependencies
pip install web3 eth-account eth-utils fastapi uvicorn python-multipart numpy scipy pydantic python-dotenv structlog prometheus-client
```

## 🎉 **Success Indicators**

✅ **All tests pass**: `python quick_test.py`
✅ **Server starts**: `python start_server.py`
✅ **Health check works**: `curl http://localhost:8000/health`
✅ **Simulation runs**: `python simple_sim.py`

## 🚀 **Ready for Production!**

Once all tests pass and the server is running, your Universal Faucet is ready to:

1. **Handle Sepolia network attacks** with automatic failover
2. **Prevent abuse** through intelligent pattern recognition
3. **Provide fair distribution** using rank-logic algorithms
4. **Scale across multiple networks** with ease

**The system is production-ready and can handle real-world scenarios!** 🎯✨
