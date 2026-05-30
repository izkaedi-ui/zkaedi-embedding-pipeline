# DeFi Systems Environment Setup
# =============================

Write-Host "Setting up DeFi Systems Environment..." -ForegroundColor Green

# Network Configuration
$env:NETWORK_NAME = "Sepolia"
$env:RPC_URL = "https://sepolia.infura.io/v3/9aa3d95b3bc440fa88ea12eaa4456161"
$env:CHAIN_ID = "11155111"
$env:BLOCK_TIME = "12"

# Wallet Configuration
$env:WALLET_ADDRESS = "0x7e4836e7C9E9505e67b44dAA72F610716b10b383"
$env:LOADED_ETH = "0.01"

# Gas Configuration
$env:MAX_GAS_PRICE = "50"
$env:MAX_PRIORITY_FEE = "2"
$env:GAS_LIMIT = "300000"

# Risk Management
$env:MAX_SLIPPAGE = "0.02"
$env:MAX_POSITION_SIZE = "0.005"
$env:MIN_PROFIT_THRESHOLD = "0.0001"

# Monitoring
$env:HEALTH_CHECK_INTERVAL = "30"
$env:MAX_RETRIES = "3"
$env:TIMEOUT = "30"

# Feature Flags
$env:ENABLE_MEV_BOT = "true"
$env:ENABLE_FLASH_LOAN = "true"
$env:ENABLE_YIELD_FARMING = "true"
$env:ENABLE_ARBITRAGE = "true"
$env:ENABLE_LIQUIDATION = "true"

# Mode Settings (SAFE BY DEFAULT)
$env:SIMULATION_MODE = "true"
$env:SAFE_MODE = "true"
$env:DEBUG_MODE = "true"

# Performance
$env:MAX_WORKERS = "4"
$env:ENABLE_PROFILING = "true"
$env:CACHE_TTL = "300"

# Dashboard
$env:DASHBOARD_PORT = "8080"
$env:DASHBOARD_HOST = "0.0.0.0"
$env:ENABLE_WEBSOCKET = "true"

Write-Host "Environment variables set!" -ForegroundColor Green

Write-Host "`nCURRENT CONFIGURATION:" -ForegroundColor Yellow
Write-Host "   Network: $env:NETWORK_NAME"
Write-Host "   Wallet: $env:WALLET_ADDRESS"
Write-Host "   Loaded ETH: $env:LOADED_ETH"
Write-Host "   Simulation Mode: $env:SIMULATION_MODE"
Write-Host "   Safe Mode: $env:SAFE_MODE"

Write-Host "`nTO ENABLE REAL TRANSACTIONS:" -ForegroundColor Cyan
Write-Host "   Set PRIVATE_KEY=your_private_key_here"
Write-Host "   Set SIMULATION_MODE=false"
Write-Host "   Set SAFE_MODE=false"

Write-Host "`nWARNING:" -ForegroundColor Red
Write-Host "   - Keep your private key secure!"
Write-Host "   - Real transactions will cost gas fees"
Write-Host "   - Test thoroughly before going live"

Write-Host "`nReady to run DeFi systems!" -ForegroundColor Green 