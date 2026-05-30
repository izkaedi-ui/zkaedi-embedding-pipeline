# Universal Testnet Faucet with Rank-Logic System

A smart, adaptive faucet system that works across arbitrary EVM-compatible testnets with embedded rank-logic for abuse prevention and intelligent distribution.

## 🎯 **System Overview**

This universal faucet combines:

- **On-chain smart contract** for secure token distribution
- **Off-chain controller** with rank-logic algorithm for adaptive control
- **HTTP API** for request handling and signature verification
- **Dashboard** for monitoring and analytics

## 🏗️ **Architecture**

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Client App    │    │   HTTP API       │    │  Rank Logic     │
│   (Frontend)    │◄──►│   (FastAPI)      │◄──►│  Controller     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │  Smart Contract  │
                       │  (Solidity)      │
                       └──────────────────┘
```

## 🚀 **Features**

### **Universal Compatibility**

- ✅ Works with any EVM-compatible testnet (Sepolia, Goerli, local devnets)
- ✅ Configurable RPC endpoints and gas parameters
- ✅ Support for ETH and ERC-20 tokens

### **Intelligent Distribution**

- ✅ Rank-logic algorithm for adaptive scoring
- ✅ Abuse detection and prevention
- ✅ Dynamic cooldown periods
- ✅ Reputation-based prioritization

### **Security & Anti-Abuse**

- ✅ Wallet signature verification
- ✅ Rate limiting and throttling
- ✅ Proof-of-work challenges
- ✅ Cooldown enforcement

### **Monitoring & Analytics**

- ✅ Real-time dashboard
- ✅ Success/failure metrics
- ✅ Rank-logic visualization
- ✅ Network health monitoring

## 📦 **Components**

### **1. Smart Contract (`contracts/UniversalFaucet.sol`)**

- EVM-compatible faucet contract
- Configurable amounts and cooldowns
- Event emission for tracking
- Admin functions for management

### **2. Controller Service (`src/faucet_controller.py`)**

- Rank-logic integration
- Request validation and scoring
- Transaction management
- Feedback loop implementation

### **3. HTTP API (`src/api.py`)**

- FastAPI-based REST API
- Signature verification
- Request queuing and prioritization
- Health checks and metrics

### **4. Dashboard (`src/dashboard.py`)**

- Real-time monitoring
- Rank-logic visualization
- Network statistics
- User interface

## 🛠️ **Installation**

### **Prerequisites**

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Node.js for contract deployment
npm install -g hardhat
```

### **Environment Setup**

```bash
# Copy environment template
cp .env.example .env

# Configure your settings
RPC_URL=https://sepolia.infura.io/v3/YOUR_KEY
PRIVATE_KEY=0x...
FAUCET_CONTRACT_ADDRESS=0x...
```

### **Deploy Contract**

```bash
# Deploy to your chosen testnet
npx hardhat deploy --network sepolia
```

## 🚀 **Quick Start**

### **1. Start the API Server**

```bash
python src/api.py
```

### **2. Access the Dashboard**

```bash
python src/dashboard.py
```

### **3. Request Tokens**

```bash
# Via API
curl -X POST "http://localhost:8000/request" \
  -H "Content-Type: application/json" \
  -d '{"wallet": "0x...", "signature": "0x..."}'

# Via Python client
python src/client.py --wallet 0x... --request-tokens
```

## 📊 **Rank-Logic System**

The rank-logic algorithm provides adaptive control:

### **Scoring Components**

- **Historical Success Rate**: Past claim success/failure
- **Time-based Decay**: Recent activity weighted more heavily
- **Network Health**: Current testnet conditions
- **Abuse Patterns**: Detection of suspicious behavior

### **Adaptive Features**

- **Dynamic Cooldowns**: Based on user reputation
- **Amount Scaling**: Higher amounts for trusted users
- **Priority Queuing**: Rank-based request ordering
- **Automatic Throttling**: Network congestion response

## 🔧 **Configuration**

### **Network Configuration**

```python
# config/networks.py
NETWORKS = {
    "sepolia": {
        "rpc_url": "https://sepolia.infura.io/v3/YOUR_KEY",
        "chain_id": 11155111,
        "gas_price": "auto",
        "amount_per_claim": "0.1 ETH"
    },
    "goerli": {
        "rpc_url": "https://goerli.infura.io/v3/YOUR_KEY", 
        "chain_id": 5,
        "gas_price": "auto",
        "amount_per_claim": "0.1 ETH"
    }
}
```

### **Rank-Logic Parameters**

```python
# config/rank_logic.py
RANK_CONFIG = {
    "n_components": 32,
    "logic_depth": 6,
    "cooldown_base": 3600,  # 1 hour
    "success_threshold": 0.7,
    "abuse_threshold": 0.9
}
```

## 📈 **Monitoring**

### **Dashboard Metrics**

- **Request Rate**: Tokens per hour
- **Success Rate**: Successful vs failed claims
- **Rank Distribution**: User score distribution
- **Network Health**: Gas prices and congestion
- **Abuse Detection**: Suspicious activity alerts

### **API Endpoints**

```bash
# Health check
GET /health

# Request tokens
POST /request

# Get user status
GET /status/{wallet}

# Get faucet stats
GET /stats

# Get rank-logic info
GET /rank-logic
```

## 🔒 **Security Features**

### **Signature Verification**

```python
# Verify wallet ownership
def verify_signature(wallet: str, message: str, signature: str) -> bool:
    message_hash = Web3.keccak(text=message)
    recovered_address = w3.eth.account.recover_message(message_hash, signature=signature)
    return recovered_address.lower() == wallet.lower()
```

### **Rate Limiting**

```python
# Adaptive rate limiting based on rank
def get_rate_limit(wallet: str) -> int:
    rank = get_user_rank(wallet)
    return max(60, int(3600 * rank))  # 1 hour to 1 minute based on rank
```

### **Abuse Detection**

```python
# Detect suspicious patterns
def detect_abuse(wallet: str) -> bool:
    recent_claims = get_recent_claims(wallet, hours=24)
    if len(recent_claims) > 10:  # More than 10 claims per day
        return True
    return False
```

## 🧪 **Testing**

### **Unit Tests**

```bash
# Run all tests
pytest tests/

# Run specific test categories
pytest tests/test_rank_logic.py
pytest tests/test_controller.py
pytest tests/test_api.py
```

### **Integration Tests**

```bash
# Test with local testnet
npx hardhat test

# Test API endpoints
pytest tests/test_integration.py
```

### **Load Testing**

```bash
# Simulate high load
python tests/load_test.py --requests 1000 --concurrent 10
```

## 📚 **API Documentation**

### **Request Tokens**

```http
POST /request
Content-Type: application/json

{
    "wallet": "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6",
    "signature": "0x...",
    "message": "Request tokens at timestamp: 1234567890"
}
```

### **Response**

```json
{
    "success": true,
    "transaction_hash": "0x...",
    "amount": "0.1 ETH",
    "rank": 0.75,
    "cooldown": 3600
}
```

## 🚀 **Deployment**

### **Docker Deployment**

```bash
# Build and run with Docker
docker build -t universal-faucet .
docker run -p 8000:8000 universal-faucet
```

### **Kubernetes Deployment**

```bash
# Deploy to Kubernetes
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

### **Production Considerations**

- **Load Balancing**: Multiple API instances
- **Database**: Persistent storage for rank-logic state
- **Monitoring**: Prometheus metrics and Grafana dashboards
- **Backup**: Regular state backups
- **Security**: HTTPS, API keys, rate limiting

## 🤝 **Contributing**

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 **License**

MIT License - see [LICENSE](LICENSE) for details.

## 🙏 **Acknowledgments**

- **Web3.py**: Ethereum interaction
- **FastAPI**: HTTP API framework
- **Hardhat**: Smart contract development
- **Rank-Logic Algorithm**: Adaptive control system

---

**Universal Testnet Faucet** - Intelligent, adaptive token distribution across all EVM testnets! 🚀✨
