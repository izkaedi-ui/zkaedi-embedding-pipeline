"""
Faucet Controller for Universal Testnet Faucet
==============================================

Integrates rank-logic algorithm with blockchain interactions for intelligent
token distribution across multiple testnets.
"""

import asyncio
import time
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from web3 import Web3
from web3.exceptions import TransactionNotFound, TimeExhausted
from eth_account import Account
import json

from .rank_logic import RankLogicCorrelatedAlgorithm, RankConfig, RankCategory

logger = logging.getLogger(__name__)


@dataclass
class NetworkConfig:
    """Configuration for a specific testnet."""
    rpc_url: str
    chain_id: int
    gas_price: str = "auto"  # "auto", "slow", "fast", or specific value
    amount_per_claim: str = "0.1 ETH"
    contract_address: str = ""
    private_key: str = ""


@dataclass
class ClaimRequest:
    """Request for claiming tokens."""
    wallet: str
    network: str
    signature: str
    message: str
    timestamp: float


@dataclass
class ClaimResult:
    """Result of a claim attempt."""
    success: bool
    transaction_hash: Optional[str] = None
    amount: Optional[str] = None
    rank: float = 0.0
    cooldown: int = 0
    reason: str = ""
    error: Optional[str] = None


class FaucetController:
    """
    Main controller for the universal faucet system.
    
    Integrates rank-logic algorithm with blockchain interactions to provide
    intelligent, adaptive token distribution.
    """
    
    def __init__(self, networks: Dict[str, NetworkConfig], rank_config: RankConfig):
        self.networks = networks
        self.rank_logic = RankLogicCorrelatedAlgorithm(rank_config)
        self.web3_instances: Dict[str, Web3] = {}
        self.contracts: Dict[str, any] = {}
        self.account: Optional[Account] = None
        
        # Initialize Web3 connections
        self._initialize_connections()
        
        # Contract ABI (minimal for claim function)
        self.contract_abi = [
            {
                "inputs": [
                    {"name": "network", "type": "string"},
                    {"name": "user", "type": "address"},
                    {"name": "userRank", "type": "uint256"}
                ],
                "name": "dispatchClaim",
                "outputs": [],
                "stateMutability": "nonpayable",
                "type": "function"
            },
            {
                "inputs": [
                    {"name": "network", "type": "string"},
                    {"name": "user", "type": "address"}
                ],
                "name": "canClaim",
                "outputs": [
                    {"name": "canClaim_", "type": "bool"},
                    {"name": "timeUntilNextClaim", "type": "uint256"}
                ],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [
                    {"name": "network", "type": "string"},
                    {"name": "user", "type": "address"}
                ],
                "name": "getUserInfo",
                "outputs": [
                    {"name": "lastClaim", "type": "uint256"},
                    {"name": "totalClaims", "type": "uint256"},
                    {"name": "totalAmount", "type": "uint256"},
                    {"name": "isBlacklisted", "type": "bool"}
                ],
                "stateMutability": "view",
                "type": "function"
            }
        ]
        
        logger.info("FaucetController initialized")
    
    def _initialize_connections(self):
        """Initialize Web3 connections for all networks."""
        for network_name, config in self.networks.items():
            try:
                # Create Web3 instance
                w3 = Web3(Web3.HTTPProvider(config.rpc_url))
                
                # Test connection
                if w3.is_connected():
                    logger.info(f"Connected to {network_name}")
                    self.web3_instances[network_name] = w3
                    
                    # Load contract if address is provided
                    if config.contract_address:
                        contract = w3.eth.contract(
                            address=config.contract_address,
                            abi=self.contract_abi
                        )
                        self.contracts[network_name] = contract
                        logger.info(f"Loaded contract for {network_name}")
                    
                    # Set account if private key is provided
                    if config.private_key and not self.account:
                        self.account = Account.from_key(config.private_key)
                        logger.info(f"Set account: {self.account.address}")
                        
                else:
                    logger.error(f"Failed to connect to {network_name}")
                    
            except Exception as e:
                logger.error(f"Error initializing {network_name}: {e}")
    
    def verify_signature(self, wallet: str, message: str, signature: str) -> bool:
        """
        Verify wallet signature.
        
        Args:
            wallet: Wallet address
            message: Original message
            signature: Signature to verify
            
        Returns:
            True if signature is valid
        """
        try:
            # Create message hash
            message_hash = Web3.keccak(text=message)
            
            # Recover address from signature
            recovered_address = Account.recover_message(message_hash, signature=signature)
            
            # Compare addresses (case-insensitive)
            return recovered_address.lower() == wallet.lower()
            
        except Exception as e:
            logger.error(f"Signature verification failed: {e}")
            return False
    
    async def process_claim_request(self, request: ClaimRequest) -> ClaimResult:
        """
        Process a claim request using rank-logic algorithm.
        
        Args:
            request: Claim request with wallet and signature
            
        Returns:
            ClaimResult with success status and details
        """
        try:
            # Verify signature
            if not self.verify_signature(request.wallet, request.message, request.signature):
                return ClaimResult(
                    success=False,
                    reason="invalid_signature",
                    error="Signature verification failed"
                )
            
            # Check if network is supported
            if request.network not in self.networks:
                return ClaimResult(
                    success=False,
                    reason="unsupported_network",
                    error=f"Network {request.network} not supported"
                )
            
            # Get rank-logic decision
            should_allow, reason, dynamic_rank = self.rank_logic.should_allow_claim(
                request.wallet, request.network
            )
            
            if not should_allow:
                return ClaimResult(
                    success=False,
                    reason=reason,
                    rank=dynamic_rank,
                    error=f"Claim denied: {reason}"
                )
            
            # Execute claim on blockchain
            claim_result = await self._execute_claim(request.wallet, request.network, dynamic_rank)
            
            # Record feedback for rank-logic
            self.rank_logic.record_feedback(
                wallet=request.wallet,
                success=claim_result.success,
                hierarchical_response=dynamic_rank / 100.0,  # Normalize to 0-1
                dynamic_rank=dynamic_rank,
                additional_info={
                    'network': request.network,
                    'transaction_hash': claim_result.transaction_hash,
                    'amount': claim_result.amount
                }
            )
            
            return claim_result
            
        except Exception as e:
            logger.error(f"Error processing claim request: {e}")
            return ClaimResult(
                success=False,
                reason="internal_error",
                error=str(e)
            )
    
    async def _execute_claim(self, wallet: str, network: str, user_rank: float) -> ClaimResult:
        """
        Execute claim transaction on blockchain.
        
        Args:
            wallet: Wallet address
            network: Network identifier
            user_rank: User's rank score
            
        Returns:
            ClaimResult with transaction details
        """
        try:
            # Get Web3 instance and contract
            w3 = self.web3_instances.get(network)
            contract = self.contracts.get(network)
            
            if not w3 or not contract:
                return ClaimResult(
                    success=False,
                    reason="network_unavailable",
                    error=f"Network {network} not available"
                )
            
            # Check if user can claim (on-chain validation)
            can_claim, time_until_next = contract.functions.canClaim(
                network, wallet
            ).call()
            
            if not can_claim:
                return ClaimResult(
                    success=False,
                    reason="onchain_validation_failed",
                    cooldown=int(time_until_next),
                    error="On-chain validation failed"
                )
            
            # Build transaction
            nonce = w3.eth.get_transaction_count(self.account.address)
            
            # Get gas price
            if self.networks[network].gas_price == "auto":
                gas_price = w3.eth.gas_price
            else:
                gas_price = w3.to_wei(self.networks[network].gas_price, "gwei")
            
            # Build transaction
            tx = contract.functions.dispatchClaim(network, wallet, int(user_rank)).build_transaction({
                "from": self.account.address,
                "nonce": nonce,
                "gas": 150_000,
                "gasPrice": gas_price,
            })
            
            # Sign transaction
            signed_tx = w3.eth.account.sign_transaction(tx, self.account.key)
            
            # Send transaction
            tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            # Wait for confirmation
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt.status == 1:
                # Get claim amount from network config
                amount = self.networks[network].amount_per_claim
                
                return ClaimResult(
                    success=True,
                    transaction_hash=tx_hash.hex(),
                    amount=amount,
                    rank=user_rank,
                    reason="success"
                )
            else:
                return ClaimResult(
                    success=False,
                    reason="transaction_failed",
                    error="Transaction reverted"
                )
                
        except TransactionNotFound:
            return ClaimResult(
                success=False,
                reason="transaction_not_found",
                error="Transaction not found"
            )
        except TimeExhausted:
            return ClaimResult(
                success=False,
                reason="transaction_timeout",
                error="Transaction timeout"
            )
        except Exception as e:
            logger.error(f"Error executing claim: {e}")
            return ClaimResult(
                success=False,
                reason="execution_error",
                error=str(e)
            )
    
    def get_user_status(self, wallet: str, network: str = "sepolia") -> Dict:
        """
        Get comprehensive user status.
        
        Args:
            wallet: Wallet address
            network: Network identifier
            
        Returns:
            Dictionary with user status
        """
        try:
            # Get rank-logic stats
            rank_stats = self.rank_logic.get_user_stats(wallet)
            
            # Get on-chain info if available
            onchain_info = {}
            if network in self.contracts:
                try:
                    contract = self.contracts[network]
                    last_claim, total_claims, total_amount, is_blacklisted = contract.functions.getUserInfo(
                        network, wallet
                    ).call()
                    
                    onchain_info = {
                        'last_claim_timestamp': last_claim,
                        'total_claims': total_claims,
                        'total_amount_wei': total_amount,
                        'is_blacklisted': is_blacklisted
                    }
                except Exception as e:
                    logger.warning(f"Failed to get on-chain info: {e}")
            
            # Combine rank-logic and on-chain data
            status = {
                'wallet': wallet,
                'network': network,
                'rank_logic': rank_stats,
                'onchain': onchain_info,
                'can_claim': rank_stats['category'] != RankCategory.ABUSIVE.value
            }
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting user status: {e}")
            return {
                'wallet': wallet,
                'network': network,
                'error': str(e)
            }
    
    def get_network_status(self, network: str) -> Dict:
        """
        Get network status and statistics.
        
        Args:
            network: Network identifier
            
        Returns:
            Dictionary with network status
        """
        try:
            w3 = self.web3_instances.get(network)
            if not w3:
                return {'error': f'Network {network} not available'}
            
            # Get network info
            network_info = {
                'network': network,
                'connected': w3.is_connected(),
                'chain_id': w3.eth.chain_id,
                'latest_block': w3.eth.block_number,
                'gas_price': w3.eth.gas_price,
                'config': {
                    'rpc_url': self.networks[network].rpc_url,
                    'amount_per_claim': self.networks[network].amount_per_claim,
                    'contract_address': self.networks[network].contract_address
                }
            }
            
            # Get faucet balance if contract is available
            if network in self.contracts:
                try:
                    balance = w3.eth.get_balance(self.networks[network].contract_address)
                    network_info['faucet_balance'] = w3.from_wei(balance, 'ether')
                except Exception as e:
                    logger.warning(f"Failed to get faucet balance: {e}")
            
            return network_info
            
        except Exception as e:
            logger.error(f"Error getting network status: {e}")
            return {'error': str(e)}
    
    def get_system_stats(self) -> Dict:
        """
        Get comprehensive system statistics.
        
        Returns:
            Dictionary with system statistics
        """
        try:
            # Get rank-logic stats
            rank_stats = self.rank_logic.get_system_stats()
            
            # Get network status
            network_status = {}
            for network in self.networks:
                network_status[network] = self.get_network_status(network)
            
            # Combine stats
            system_stats = {
                'rank_logic': rank_stats,
                'networks': network_status,
                'total_networks': len(self.networks),
                'active_networks': len([n for n in network_status.values() if n.get('connected', False)])
            }
            
            return system_stats
            
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            return {'error': str(e)}
    
    def update_network_config(self, network: str, config: NetworkConfig):
        """
        Update network configuration.
        
        Args:
            network: Network identifier
            config: New network configuration
        """
        self.networks[network] = config
        
        # Reinitialize connection
        try:
            w3 = Web3(Web3.HTTPProvider(config.rpc_url))
            if w3.is_connected():
                self.web3_instances[network] = w3
                
                if config.contract_address:
                    contract = w3.eth.contract(
                        address=config.contract_address,
                        abi=self.contract_abi
                    )
                    self.contracts[network] = contract
                
                logger.info(f"Updated network config for {network}")
            else:
                logger.error(f"Failed to connect to {network}")
                
        except Exception as e:
            logger.error(f"Error updating network config: {e}")
    
    def health_check(self) -> Dict:
        """
        Perform system health check.
        
        Returns:
            Dictionary with health status
        """
        health_status = {
            'overall': 'healthy',
            'networks': {},
            'rank_logic': 'healthy',
            'account': 'healthy' if self.account else 'unhealthy'
        }
        
        # Check network connections
        for network, w3 in self.web3_instances.items():
            try:
                connected = w3.is_connected()
                health_status['networks'][network] = 'healthy' if connected else 'unhealthy'
                
                if not connected:
                    health_status['overall'] = 'degraded'
                    
            except Exception as e:
                health_status['networks'][network] = f'unhealthy: {e}'
                health_status['overall'] = 'degraded'
        
        # Check rank-logic
        try:
            stats = self.rank_logic.get_system_stats()
            if stats.get('error'):
                health_status['rank_logic'] = 'unhealthy'
                health_status['overall'] = 'degraded'
        except Exception as e:
            health_status['rank_logic'] = f'unhealthy: {e}'
            health_status['overall'] = 'degraded'
        
        return health_status 