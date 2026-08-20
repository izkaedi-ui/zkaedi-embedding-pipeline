// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/Counters.sol";

/**
 * @title UniversalFaucet
 * @dev A universal faucet contract that works across any EVM-compatible testnet
 * with configurable amounts, cooldowns, and anti-abuse mechanisms.
 */
contract UniversalFaucet is ReentrancyGuard, Ownable {
    using Counters for Counters.Counter;

    // ============ STRUCTS ============

    struct UserInfo {
        uint256 lastClaim;
        uint256 totalClaims;
        uint256 totalAmount;
        bool isBlacklisted;
    }

    struct NetworkConfig {
        uint256 amountPerClaim;
        uint256 cooldownPeriod;
        uint256 maxClaimsPerDay;
        bool isActive;
    }

    // ============ STATE VARIABLES ============

    // Network-specific configurations
    mapping(string => NetworkConfig) public networkConfigs;
    
    // User tracking per network
    mapping(string => mapping(address => UserInfo)) public userInfo;
    
    // Daily claim tracking per network
    mapping(string => mapping(address => mapping(uint256 => uint256))) public dailyClaims;
    
    // Statistics
    Counters.Counter private _totalClaims;
    Counters.Counter private _totalAmountDistributed;
    
    // Events
    event TokensClaimed(
        string indexed network,
        address indexed user,
        uint256 amount,
        uint256 timestamp,
        uint256 userRank
    );
    
    event NetworkConfigUpdated(
        string indexed network,
        uint256 amountPerClaim,
        uint256 cooldownPeriod,
        uint256 maxClaimsPerDay,
        bool isActive
    );
    
    event UserBlacklisted(
        string indexed network,
        address indexed user,
        bool blacklisted
    );
    
    event FaucetFunded(
        address indexed funder,
        uint256 amount,
        uint256 timestamp
    );

    // ============ CONSTRUCTOR ============

    constructor() {
        // Initialize default network configs
        _initializeDefaultNetworks();
    }

    // ============ MODIFIERS ============

    modifier onlyActiveNetwork(string memory network) {
        require(networkConfigs[network].isActive, "Network not active");
        _;
    }

    modifier notBlacklisted(string memory network, address user) {
        require(!userInfo[network][user].isBlacklisted, "User is blacklisted");
        _;
    }

    // ============ CORE FUNCTIONS ============

    /**
     * @dev Dispatch tokens from the faucet (onlyOwner)
     * @param network The testnet network identifier
     * @param user The user address receiving tokens
     * @param userRank The user's rank score (0-100) for adaptive amounts
     */
    function dispatchClaim(string memory network, address user, uint256 userRank) 
        external 
        onlyOwner
        nonReentrant 
        onlyActiveNetwork(network)
        notBlacklisted(network, user)
    {
        require(userRank <= 100, "Invalid rank");
        
        NetworkConfig memory config = networkConfigs[network];
        UserInfo storage userStats = userInfo[network][user];
        
        // Check cooldown
        require(
            block.timestamp >= userStats.lastClaim + config.cooldownPeriod,
            "Cooldown period not elapsed"
        );
        
        // Check daily limit
        uint256 today = block.timestamp / 1 days;
        require(
            dailyClaims[network][user][today] < config.maxClaimsPerDay,
            "Daily claim limit exceeded"
        );
        
        // Calculate amount based on rank (higher rank = more tokens)
        uint256 baseAmount = config.amountPerClaim;
        uint256 rankMultiplier = 100 + userRank; // 100-200%
        uint256 claimAmount = (baseAmount * rankMultiplier) / 100;
        
        // Ensure faucet has enough balance
        require(
            address(this).balance >= claimAmount,
            "Insufficient faucet balance"
        );
        
        // Update user info
        userStats.lastClaim = block.timestamp;
        userStats.totalClaims++;
        userStats.totalAmount += claimAmount;
        dailyClaims[network][user][today]++;
        
        // Update global statistics
        _totalClaims.increment();
        _totalAmountDistributed.increment();
        
        // Transfer tokens
        (bool success, ) = payable(user).call{value: claimAmount}("");
        require(success, "Transfer failed");
        
        emit TokensClaimed(
            network,
            user,
            claimAmount,
            block.timestamp,
            userRank
        );
    }

    /**
     * @dev Batch claim for multiple users (admin only)
     * @param network The testnet network identifier
     * @param users Array of user addresses
     * @param amounts Array of amounts to send
     */
    function batchClaim(
        string memory network,
        address[] memory users,
        uint256[] memory amounts
    ) external onlyOwner onlyActiveNetwork(network) {
        require(
            users.length == amounts.length,
            "Users and amounts arrays must match"
        );
        
        uint256 totalAmount = 0;
        for (uint256 i = 0; i < amounts.length; i++) {
            totalAmount += amounts[i];
        }
        
        require(
            address(this).balance >= totalAmount,
            "Insufficient faucet balance"
        );
        
        for (uint256 i = 0; i < users.length; i++) {
            address user = users[i];
            uint256 amount = amounts[i];
            
            require(!userInfo[network][user].isBlacklisted, "User is blacklisted");
            
            // Update user info
            userInfo[network][user].totalClaims++;
            userInfo[network][user].totalAmount += amount;
            
            // Transfer tokens
            (bool success, ) = payable(user).call{value: amount}("");
            require(success, "Transfer failed");
            
            emit TokensClaimed(
                network,
                user,
                amount,
                block.timestamp,
                50 // Default rank for batch claims
            );
        }
    }

    // ============ ADMIN FUNCTIONS ============

    /**
     * @dev Update network configuration
     */
    function updateNetworkConfig(
        string memory network,
        uint256 amountPerClaim,
        uint256 cooldownPeriod,
        uint256 maxClaimsPerDay,
        bool isActive
    ) external onlyOwner {
        networkConfigs[network] = NetworkConfig({
            amountPerClaim: amountPerClaim,
            cooldownPeriod: cooldownPeriod,
            maxClaimsPerDay: maxClaimsPerDay,
            isActive: isActive
        });
        
        emit NetworkConfigUpdated(
            network,
            amountPerClaim,
            cooldownPeriod,
            maxClaimsPerDay,
            isActive
        );
    }

    /**
     * @dev Blacklist or unblacklist a user
     */
    function setUserBlacklisted(
        string memory network,
        address user,
        bool blacklisted
    ) external onlyOwner {
        userInfo[network][user].isBlacklisted = blacklisted;
        emit UserBlacklisted(network, user, blacklisted);
    }

    /**
     * @dev Fund the faucet
     */
    function fund() external payable {
        require(msg.value > 0, "Must send ETH");
        emit FaucetFunded(msg.sender, msg.value, block.timestamp);
    }

    /**
     * @dev Withdraw funds from faucet (emergency only)
     */
    function withdraw(uint256 amount) external onlyOwner {
        require(amount <= address(this).balance, "Insufficient balance");
        (bool success, ) = payable(owner()).call{value: amount}("");
        require(success, "Withdrawal failed");
    }

    // ============ VIEW FUNCTIONS ============

    /**
     * @dev Get user information for a specific network
     */
    function getUserInfo(string memory network, address user)
        external
        view
        returns (
            uint256 lastClaim,
            uint256 totalClaims,
            uint256 totalAmount,
            bool isBlacklisted
        )
    {
        UserInfo memory info = userInfo[network][user];
        return (
            info.lastClaim,
            info.totalClaims,
            info.totalAmount,
            info.isBlacklisted
        );
    }

    /**
     * @dev Get network configuration
     */
    function getNetworkConfig(string memory network)
        external
        view
        returns (
            uint256 amountPerClaim,
            uint256 cooldownPeriod,
            uint256 maxClaimsPerDay,
            bool isActive
        )
    {
        NetworkConfig memory config = networkConfigs[network];
        return (
            config.amountPerClaim,
            config.cooldownPeriod,
            config.maxClaimsPerDay,
            config.isActive
        );
    }

    /**
     * @dev Get faucet statistics
     */
    function getFaucetStats()
        external
        view
        returns (
            uint256 totalClaims,
            uint256 totalAmountDistributed,
            uint256 currentBalance
        )
    {
        return (
            _totalClaims.current(),
            _totalAmountDistributed.current(),
            address(this).balance
        );
    }

    /**
     * @dev Check if user can claim (for API validation)
     */
    function canClaim(string memory network, address user)
        external
        view
        returns (bool canClaim_, uint256 timeUntilNextClaim)
    {
        NetworkConfig memory config = networkConfigs[network];
        UserInfo memory userInfo_ = userInfo[network][user];
        
        if (!config.isActive || userInfo_.isBlacklisted) {
            return (false, 0);
        }
        
        uint256 timeSinceLastClaim = block.timestamp - userInfo_.lastClaim;
        if (timeSinceLastClaim < config.cooldownPeriod) {
            timeUntilNextClaim = config.cooldownPeriod - timeSinceLastClaim;
            return (false, timeUntilNextClaim);
        }
        
        uint256 today = block.timestamp / 1 days;
        if (dailyClaims[network][user][today] >= config.maxClaimsPerDay) {
            return (false, 0);
        }
        
        return (true, 0);
    }

    // ============ INTERNAL FUNCTIONS ============

    /**
     * @dev Initialize default network configurations
     */
    function _initializeDefaultNetworks() internal {
        // Sepolia configuration
        networkConfigs["sepolia"] = NetworkConfig({
            amountPerClaim: 0.1 ether,
            cooldownPeriod: 1 hours,
            maxClaimsPerDay: 5,
            isActive: true
        });
        
        // Goerli configuration
        networkConfigs["goerli"] = NetworkConfig({
            amountPerClaim: 0.1 ether,
            cooldownPeriod: 1 hours,
            maxClaimsPerDay: 5,
            isActive: true
        });
        
        // Local testnet configuration
        networkConfigs["local"] = NetworkConfig({
            amountPerClaim: 1 ether,
            cooldownPeriod: 5 minutes,
            maxClaimsPerDay: 10,
            isActive: true
        });
    }

    // ============ FALLBACK FUNCTIONS ============

    /**
     * @dev Allow contract to receive ETH
     */
    receive() external payable {
        emit FaucetFunded(msg.sender, msg.value, block.timestamp);
    }
} 