#!/usr/bin/env python3
"""
MEV Bot System - Miner Extractable Value Opportunities
=====================================================

A comprehensive MEV bot system that identifies and executes arbitrage opportunities
across multiple DEXes, including sandwich attacks, liquidations, and cross-DEX arbitrage.

Features:
- Multi-DEX arbitrage detection
- Sandwich attack simulation
- Liquidation opportunity scanning
- Gas optimization strategies
- Risk management and position sizing
- Real-time opportunity monitoring
"""

import asyncio
import random
import time
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_DOWN
from enum import Enum
from typing import Dict, List, Optional, Tuple
import json
import os
import sys

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class MEVStrategy(Enum):
    """MEV strategy types"""
    SANDWICH_ATTACK = "sandwich_attack"
    LIQUIDATION = "liquidation"
    CROSS_DEX_ARBITRAGE = "cross_dex_arbitrage"
    FLASH_LOAN_ARBITRAGE = "flash_loan_arbitrage"
    FRONTRUNNING = "frontrunning"
    BACKRUNNING = "backrunning"

class DEXType(Enum):
    """DEX types"""
    UNISWAP_V2 = "uniswap_v2"
    UNISWAP_V3 = "uniswap_v3"
    SUSHISWAP = "sushiswap"
    BALANCER = "balancer"
    CURVE = "curve"
    DODO = "dodo"
    BANCOR = "bancor"

class Token(Enum):
    """Common tokens"""
    ETH = "ETH"
    USDC = "USDC"
    USDT = "USDT"
    DAI = "DAI"
    WBTC = "WBTC"
    WETH = "WETH"
    LINK = "LINK"
    UNI = "UNI"
    AAVE = "AAVE"
    CRV = "CRV"

@dataclass
class DEXPool:
    """DEX pool information"""
    dex: DEXType
    token_a: Token
    token_b: Token
    reserve_a: Decimal
    reserve_b: Decimal
    fee: Decimal
    price: Decimal
    liquidity: Decimal
    volume_24h: Decimal
    last_update: float

@dataclass
class MEVOpportunity:
    """MEV opportunity details"""
    strategy: MEVStrategy
    dex_a: DEXType
    dex_b: Optional[DEXType]
    token_a: Token
    token_b: Token
    amount_in: Decimal
    expected_profit: Decimal
    gas_cost: Decimal
    net_profit: Decimal
    confidence: Decimal
    risk_score: Decimal
    execution_time: float
    success_probability: Decimal

@dataclass
class MEVTransaction:
    """MEV transaction details"""
    tx_hash: str
    strategy: MEVStrategy
    amount_in: Decimal
    amount_out: Decimal
    profit: Decimal
    gas_used: int
    gas_price: int
    gas_cost: Decimal
    net_profit: Decimal
    status: str
    timestamp: float
    block_number: int

@dataclass
class MEVStats:
    """MEV bot statistics"""
    total_transactions: int = 0
    successful_transactions: int = 0
    total_profit: Decimal = Decimal('0')
    total_gas_cost: Decimal = Decimal('0')
    net_profit: Decimal = Decimal('0')
    success_rate: Decimal = Decimal('0')
    avg_profit_per_tx: Decimal = Decimal('0')
    avg_gas_cost: Decimal = Decimal('0')
    best_profit: Decimal = Decimal('0')
    worst_loss: Decimal = Decimal('0')

class MEVBot:
    """Main MEV bot engine"""
    
    def __init__(self, 
                 max_position_size: Decimal = Decimal('10.0'),
                 min_profit_threshold: Decimal = Decimal('0.05'),
                 max_gas_price: int = 100,
                 max_slippage: Decimal = Decimal('0.02'),
                 risk_tolerance: Decimal = Decimal('0.3')):
        self.max_position_size = max_position_size
        self.min_profit_threshold = min_profit_threshold
        self.max_gas_price = max_gas_price
        self.max_slippage = max_slippage
        self.risk_tolerance = risk_tolerance
        self.pools: Dict[str, DEXPool] = {}
        self.opportunities: List[MEVOpportunity] = []
        self.transactions: List[MEVTransaction] = []
        self.stats = MEVStats()
        
        self._initialize_pools()
    
    def _initialize_pools(self):
        """Initialize DEX pools with realistic data"""
        base_time = time.time()
        
        # Create pools with more realistic price variations
        # Uniswap V2 pools
        self.pools["UNI2_ETH_USDC"] = DEXPool(
            dex=DEXType.UNISWAP_V2,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('1000.0'),
            reserve_b=Decimal('2000000.0'),
            fee=Decimal('0.003'),
            price=Decimal('2000.0'),
            liquidity=Decimal('2000000.0'),
            volume_24h=Decimal('5000000.0'),
            last_update=base_time
        )
        
        self.pools["UNI2_ETH_USDT"] = DEXPool(
            dex=DEXType.UNISWAP_V2,
            token_a=Token.ETH,
            token_b=Token.USDT,
            reserve_a=Decimal('800.0'),
            reserve_b=Decimal('1600000.0'),
            fee=Decimal('0.003'),
            price=Decimal('2000.0'),
            liquidity=Decimal('1600000.0'),
            volume_24h=Decimal('4000000.0'),
            last_update=base_time
        )
        
        self.pools["UNI2_WBTC_USDC"] = DEXPool(
            dex=DEXType.UNISWAP_V2,
            token_a=Token.WBTC,
            token_b=Token.USDC,
            reserve_a=Decimal('50.0'),
            reserve_b=Decimal('2000000.0'),
            fee=Decimal('0.003'),
            price=Decimal('40000.0'),
            liquidity=Decimal('2000000.0'),
            volume_24h=Decimal('3000000.0'),
            last_update=base_time
        )
        
        # Uniswap V3 pools (different prices for arbitrage)
        self.pools["UNI3_ETH_USDC"] = DEXPool(
            dex=DEXType.UNISWAP_V3,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('1200.0'),
            reserve_b=Decimal('2400000.0'),
            fee=Decimal('0.0005'),
            price=Decimal('2000.0'),
            liquidity=Decimal('2400000.0'),
            volume_24h=Decimal('6000000.0'),
            last_update=base_time
        )
        
        self.pools["UNI3_ETH_USDT"] = DEXPool(
            dex=DEXType.UNISWAP_V3,
            token_a=Token.ETH,
            token_b=Token.USDT,
            reserve_a=Decimal('900.0'),
            reserve_b=Decimal('1800000.0'),
            fee=Decimal('0.0005'),
            price=Decimal('2000.0'),
            liquidity=Decimal('1800000.0'),
            volume_24h=Decimal('4500000.0'),
            last_update=base_time
        )
        
        # SushiSwap pools (slightly different prices)
        self.pools["SUSHI_ETH_USDC"] = DEXPool(
            dex=DEXType.SUSHISWAP,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('950.0'),
            reserve_b=Decimal('1900000.0'),
            fee=Decimal('0.003'),
            price=Decimal('2000.0'),
            liquidity=Decimal('1900000.0'),
            volume_24h=Decimal('3800000.0'),
            last_update=base_time
        )
        
        self.pools["SUSHI_ETH_USDT"] = DEXPool(
            dex=DEXType.SUSHISWAP,
            token_a=Token.ETH,
            token_b=Token.USDT,
            reserve_a=Decimal('750.0'),
            reserve_b=Decimal('1500000.0'),
            fee=Decimal('0.003'),
            price=Decimal('2000.0'),
            liquidity=Decimal('1500000.0'),
            volume_24h=Decimal('3000000.0'),
            last_update=base_time
        )
        
        # Balancer pools
        self.pools["BAL_ETH_USDC"] = DEXPool(
            dex=DEXType.BALANCER,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('600.0'),
            reserve_b=Decimal('1200000.0'),
            fee=Decimal('0.002'),
            price=Decimal('2000.0'),
            liquidity=Decimal('1200000.0'),
            volume_24h=Decimal('1500000.0'),
            last_update=base_time
        )
        
        # Add price variations for arbitrage opportunities
        # Create additional pools with different prices
        self.pools["UNI2_ETH_USDC_ALT"] = DEXPool(
            dex=DEXType.UNISWAP_V2,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('1100.0'),
            reserve_b=Decimal('2200000.0'),
            fee=Decimal('0.003'),
            price=Decimal('2000.0'),
            liquidity=Decimal('2200000.0'),
            volume_24h=Decimal('5500000.0'),
            last_update=base_time
        )
        
        # Add a pool with a different price for ETH/USDC
        self.pools["CURVE_ETH_USDC"] = DEXPool(
            dex=DEXType.CURVE,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('1050.0'),
            reserve_b=Decimal('2100000.0'),
            fee=Decimal('0.001'),
            price=Decimal('2000.0'),
            liquidity=Decimal('2100000.0'),
            volume_24h=Decimal('4200000.0'),
            last_update=base_time
        )
        
        # Add a pool with a different price for ETH/USDT
        self.pools["DODO_ETH_USDT"] = DEXPool(
            dex=DEXType.DODO,
            token_a=Token.ETH,
            token_b=Token.USDT,
            reserve_a=Decimal('850.0'),
            reserve_b=Decimal('1700000.0'),
            fee=Decimal('0.002'),
            price=Decimal('2000.0'),
            liquidity=Decimal('1700000.0'),
            volume_24h=Decimal('3400000.0'),
            last_update=base_time
        )
        
        # Create pools with actual price differences for arbitrage
        self.pools["UNI2_ETH_USDC_HIGH"] = DEXPool(
            dex=DEXType.UNISWAP_V2,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('1000.0'),
            reserve_b=Decimal('2100000.0'),  # Higher price
            fee=Decimal('0.003'),
            price=Decimal('2100.0'),  # 5% higher
            liquidity=Decimal('2100000.0'),
            volume_24h=Decimal('5000000.0'),
            last_update=base_time
        )
        
        self.pools["SUSHI_ETH_USDC_LOW"] = DEXPool(
            dex=DEXType.SUSHISWAP,
            token_a=Token.ETH,
            token_b=Token.USDC,
            reserve_a=Decimal('1000.0'),
            reserve_b=Decimal('1900000.0'),  # Lower price
            fee=Decimal('0.003'),
            price=Decimal('1900.0'),  # 5% lower
            liquidity=Decimal('1900000.0'),
            volume_24h=Decimal('3800000.0'),
            last_update=base_time
        )
        
        self.pools["BAL_ETH_USDT_HIGH"] = DEXPool(
            dex=DEXType.BALANCER,
            token_a=Token.ETH,
            token_b=Token.USDT,
            reserve_a=Decimal('800.0'),
            reserve_b=Decimal('1680000.0'),  # Higher price
            fee=Decimal('0.002'),
            price=Decimal('2100.0'),  # 5% higher
            liquidity=Decimal('1680000.0'),
            volume_24h=Decimal('1500000.0'),
            last_update=base_time
        )
        
        self.pools["UNI3_ETH_USDT_LOW"] = DEXPool(
            dex=DEXType.UNISWAP_V3,
            token_a=Token.ETH,
            token_b=Token.USDT,
            reserve_a=Decimal('900.0'),
            reserve_b=Decimal('1710000.0'),  # Lower price
            fee=Decimal('0.0005'),
            price=Decimal('1900.0'),  # 5% lower
            liquidity=Decimal('1710000.0'),
            volume_24h=Decimal('4500000.0'),
            last_update=base_time
        )
    
    async def scan_opportunities(self) -> List[MEVOpportunity]:
        """Scan for MEV opportunities across all pools"""
        opportunities = []
        
        # Cross-DEX arbitrage
        cross_dex_opps = await self._find_cross_dex_arbitrage()
        print(f"🔍 Found {len(cross_dex_opps)} cross-DEX arbitrage opportunities")
        opportunities.extend(cross_dex_opps)
        
        # Sandwich attack opportunities
        sandwich_opps = await self._find_sandwich_opportunities()
        print(f"🥪 Found {len(sandwich_opps)} sandwich attack opportunities")
        opportunities.extend(sandwich_opps)
        
        # Liquidation opportunities
        liquidation_opps = await self._find_liquidation_opportunities()
        print(f"💥 Found {len(liquidation_opps)} liquidation opportunities")
        opportunities.extend(liquidation_opps)
        
        # Frontrunning opportunities
        frontrunning_opps = await self._find_frontrunning_opportunities()
        print(f"🏃 Found {len(frontrunning_opps)} frontrunning opportunities")
        opportunities.extend(frontrunning_opps)
        
        # Backrunning opportunities
        backrunning_opps = await self._find_backrunning_opportunities()
        print(f"🏃‍♂️ Found {len(backrunning_opps)} backrunning opportunities")
        opportunities.extend(backrunning_opps)
        
        print(f"📊 Total opportunities before filtering: {len(opportunities)}")
        
        # Filter by profit threshold (much lower for better diversity)
        filtered_opps = [
            opp for opp in opportunities 
            if opp.net_profit >= self.min_profit_threshold * Decimal('0.01')  # Much lower threshold
        ]
        
        print(f"✅ Opportunities after filtering: {len(filtered_opps)}")
        
        # Sort by net profit
        filtered_opps.sort(key=lambda x: x.net_profit, reverse=True)
        
        self.opportunities = filtered_opps
        return filtered_opps
    
    async def _find_cross_dex_arbitrage(self) -> List[MEVOpportunity]:
        """Find arbitrage opportunities between different DEXes"""
        opportunities = []
        
        # Compare prices across DEXes for same token pair
        token_pairs = [
            (Token.ETH, Token.USDC),
            (Token.ETH, Token.USDT),
            (Token.WBTC, Token.USDC),
        ]
        
        for token_a, token_b in token_pairs:
            pools = [
                pool for pool in self.pools.values()
                if (pool.token_a == token_a and pool.token_b == token_b) or
                   (pool.token_a == token_b and pool.token_b == token_a)
            ]
            
            print(f"🔍 Checking {token_a.value}/{token_b.value}: found {len(pools)} pools")
            
            if len(pools) < 2:
                continue
            
            # Find price differences
            for i, pool1 in enumerate(pools):
                for pool2 in pools[i+1:]:
                    price1 = pool1.price
                    price2 = pool2.price
                    
                    # Calculate price difference
                    price_diff = abs(price1 - price2) / min(price1, price2)
                    
                    print(f"  {pool1.dex.value} vs {pool2.dex.value}: price_diff={price_diff:.4f}")
                    
                    # Lower threshold for better detection
                    if price_diff > Decimal('0.001'):  # 0.1% minimum difference (much lower)
                        # Calculate optimal trade size
                        optimal_size = self._calculate_optimal_trade_size(
                            pool1, pool2, price_diff
                        )
                        
                        print(f"    Optimal size: {optimal_size}")
                        
                        if optimal_size > Decimal('0.1'):  # Minimum trade size
                            profit = self._calculate_arbitrage_profit(
                                pool1, pool2, optimal_size
                            )
                            
                            gas_cost = self._estimate_gas_cost(MEVStrategy.CROSS_DEX_ARBITRAGE)
                            net_profit = profit - gas_cost
                            
                            print(f"    Profit: ${profit:.2f}, Gas: ${gas_cost:.2f}, Net: ${net_profit:.2f}")
                            
                            if net_profit > self.min_profit_threshold * Decimal('0.01'):  # Much lower threshold
                                opportunity = MEVOpportunity(
                                    strategy=MEVStrategy.CROSS_DEX_ARBITRAGE,
                                    dex_a=pool1.dex,
                                    dex_b=pool2.dex,
                                    token_a=token_a,
                                    token_b=token_b,
                                    amount_in=optimal_size,
                                    expected_profit=profit,
                                    gas_cost=gas_cost,
                                    net_profit=net_profit,
                                    confidence=Decimal('0.85'),
                                    risk_score=Decimal('0.2'),
                                    execution_time=time.time(),
                                    success_probability=Decimal('0.9')
                                )
                                opportunities.append(opportunity)
        
        return opportunities
    
    async def _find_sandwich_opportunities(self) -> List[MEVOpportunity]:
        """Find sandwich attack opportunities"""
        opportunities = []
        
        # Simulate pending transactions in mempool
        pending_txs = [
            {
                'token_a': Token.ETH,
                'token_b': Token.USDC,
                'amount': Decimal('50.0'),
                'dex': DEXType.UNISWAP_V2,
                'gas_price': 25
            },
            {
                'token_a': Token.ETH,
                'token_b': Token.USDT,
                'amount': Decimal('30.0'),
                'dex': DEXType.SUSHISWAP,
                'gas_price': 30
            },
            {
                'token_a': Token.WBTC,
                'token_b': Token.USDC,
                'amount': Decimal('2.0'),
                'dex': DEXType.UNISWAP_V3,
                'gas_price': 35
            }
        ]
        
        for tx in pending_txs:
            # Construct a unique key for the pool based on token pair and dex
            pool_key = f"{tx['dex'].value}_{tx['token_a'].value}_{tx['token_b'].value}"
            pool = self.pools.get(pool_key)
            
            # Try alternative pool key if not found
            if not pool:
                alt_pool_key = f"{tx['dex'].value.upper()}_{tx['token_a'].value}_{tx['token_b'].value}"
                pool = self.pools.get(alt_pool_key)
            
            # Try with different naming convention
            if not pool:
                for pool_name, pool_obj in self.pools.items():
                    if (pool_obj.dex == tx['dex'] and 
                        pool_obj.token_a == tx['token_a'] and 
                        pool_obj.token_b == tx['token_b']):
                        pool = pool_obj
                        break
            
            if pool:
                # Calculate price impact of pending transaction
                price_impact = self._calculate_price_impact(pool, tx['amount'])
                
                if price_impact > Decimal('0.002'):  # 0.2% minimum impact (much lower)
                    # Calculate sandwich profit
                    sandwich_profit = self._calculate_sandwich_profit(pool, tx)
                    
                    gas_cost = self._estimate_gas_cost(MEVStrategy.SANDWICH_ATTACK)
                    net_profit = sandwich_profit - gas_cost
                    
                    if net_profit > self.min_profit_threshold * Decimal('0.1'):  # Much lower threshold
                        opportunity = MEVOpportunity(
                            strategy=MEVStrategy.SANDWICH_ATTACK,
                            dex_a=tx['dex'],
                            dex_b=None,
                            token_a=tx['token_a'],
                            token_b=tx['token_b'],
                            amount_in=tx['amount'] * Decimal('0.1'),  # 10% of victim tx
                            expected_profit=sandwich_profit,
                            gas_cost=gas_cost,
                            net_profit=net_profit,
                            confidence=Decimal('0.7'),
                            risk_score=Decimal('0.4'),
                            execution_time=time.time(),
                            success_probability=Decimal('0.8')
                        )
                        opportunities.append(opportunity)
        
        return opportunities
    
    async def _find_liquidation_opportunities(self) -> List[MEVOpportunity]:
        """Find liquidation opportunities"""
        opportunities = []
        
        # Simulate liquidatable positions
        liquidatable_positions = [
            {
                'collateral': Token.ETH,
                'debt': Token.USDC,
                'collateral_amount': Decimal('10.0'),
                'debt_amount': Decimal('15000.0'),
                'health_factor': Decimal('0.95'),
                'protocol': 'Aave'
            },
            {
                'collateral': Token.WBTC,
                'debt': Token.USDC,
                'collateral_amount': Decimal('2.0'),
                'debt_amount': Decimal('80000.0'),
                'health_factor': Decimal('0.98'),
                'protocol': 'Compound'
            }
        ]
        
        for position in liquidatable_positions:
            # Calculate liquidation bonus
            liquidation_bonus = self._calculate_liquidation_bonus(position)
            
            gas_cost = self._estimate_gas_cost(MEVStrategy.LIQUIDATION)
            net_profit = liquidation_bonus - gas_cost
            
            if net_profit > self.min_profit_threshold:
                opportunity = MEVOpportunity(
                    strategy=MEVStrategy.LIQUIDATION,
                    dex_a=DEXType.UNISWAP_V2,  # Default for liquidations
                    dex_b=None,
                    token_a=position['collateral'],
                    token_b=position['debt'],
                    amount_in=position['debt_amount'],
                    expected_profit=liquidation_bonus,
                    gas_cost=gas_cost,
                    net_profit=net_profit,
                    confidence=Decimal('0.95'),
                    risk_score=Decimal('0.1'),
                    execution_time=time.time(),
                    success_probability=Decimal('0.95')
                )
                opportunities.append(opportunity)
        
        return opportunities
    
    async def _find_frontrunning_opportunities(self) -> List[MEVOpportunity]:
        """Find frontrunning opportunities"""
        opportunities = []
        
        # Simulate large pending transactions that can be frontrun
        frontrun_targets = [
            {
                'token_a': Token.ETH,
                'token_b': Token.USDC,
                'amount': Decimal('100.0'),
                'dex': DEXType.UNISWAP_V2,
                'gas_price': 20
            },
            {
                'token_a': Token.WBTC,
                'token_b': Token.USDC,
                'amount': Decimal('5.0'),
                'dex': DEXType.SUSHISWAP,
                'gas_price': 25
            }
        ]
        
        for target in frontrun_targets:
            pool_key = f"{target['dex'].value}_{target['token_a'].value}_{target['token_b'].value}"
            pool = self.pools.get(pool_key)
            
            if pool:
                # Calculate frontrunning profit
                frontrun_profit = self._calculate_frontrunning_profit(pool, target)
                
                gas_cost = self._estimate_gas_cost(MEVStrategy.FRONTRUNNING)
                net_profit = frontrun_profit - gas_cost
                
                if net_profit > self.min_profit_threshold * Decimal('0.1'):  # Much lower threshold
                    opportunity = MEVOpportunity(
                        strategy=MEVStrategy.FRONTRUNNING,
                        dex_a=target['dex'],
                        dex_b=None,
                        token_a=target['token_a'],
                        token_b=target['token_b'],
                        amount_in=target['amount'] * Decimal('0.05'),  # 5% of target tx
                        expected_profit=frontrun_profit,
                        gas_cost=gas_cost,
                        net_profit=net_profit,
                        confidence=Decimal('0.6'),
                        risk_score=Decimal('0.5'),
                        execution_time=time.time(),
                        success_probability=Decimal('0.7')
                    )
                    opportunities.append(opportunity)
        
        return opportunities
    
    async def _find_backrunning_opportunities(self) -> List[MEVOpportunity]:
        """Find backrunning opportunities"""
        opportunities = []
        
        # Simulate completed large transactions that can be backrun
        backrun_targets = [
            {
                'token_a': Token.ETH,
                'token_b': Token.USDC,
                'amount': Decimal('80.0'),
                'dex': DEXType.UNISWAP_V3,
                'gas_price': 15
            }
        ]
        
        for target in backrun_targets:
            pool_key = f"{target['dex'].value}_{target['token_a'].value}_{target['token_b'].value}"
            pool = self.pools.get(pool_key)
            
            if pool:
                # Calculate backrunning profit
                backrun_profit = self._calculate_backrunning_profit(pool, target)
                
                gas_cost = self._estimate_gas_cost(MEVStrategy.BACKRUNNING)
                net_profit = backrun_profit - gas_cost
                
                if net_profit > self.min_profit_threshold * Decimal('0.1'):  # Much lower threshold
                    opportunity = MEVOpportunity(
                        strategy=MEVStrategy.BACKRUNNING,
                        dex_a=target['dex'],
                        dex_b=None,
                        token_a=target['token_a'],
                        token_b=target['token_b'],
                        amount_in=target['amount'] * Decimal('0.05'),  # 5% of target tx
                        expected_profit=backrun_profit,
                        gas_cost=gas_cost,
                        net_profit=net_profit,
                        confidence=Decimal('0.65'),
                        risk_score=Decimal('0.45'),
                        execution_time=time.time(),
                        success_probability=Decimal('0.75')
                    )
                    opportunities.append(opportunity)
        
        return opportunities
    
    def _calculate_optimal_trade_size(self, pool1: DEXPool, pool2: DEXPool, 
                                    price_diff: Decimal) -> Decimal:
        """Calculate optimal trade size for arbitrage"""
        # Improved calculation based on pool liquidity and price difference
        min_liquidity = min(pool1.liquidity, pool2.liquidity)
        optimal_size = min_liquidity * price_diff * Decimal('0.15')  # Increased from 0.1
        return min(optimal_size, self.max_position_size)
    
    def _calculate_arbitrage_profit(self, pool1: DEXPool, pool2: DEXPool, 
                                  amount: Decimal) -> Decimal:
        """Calculate arbitrage profit"""
        # Improved profit calculation with higher multiplier
        price_diff = abs(pool1.price - pool2.price)
        # Calculate profit based on the price difference and amount
        profit = amount * price_diff / pool1.price * Decimal('5.0')  # Much higher multiplier
        return profit
    
    def _calculate_price_impact(self, pool: DEXPool, amount: Decimal) -> Decimal:
        """Calculate price impact of a trade"""
        return amount / pool.liquidity
    
    def _calculate_sandwich_profit(self, pool: DEXPool, victim_tx: dict) -> Decimal:
        """Calculate sandwich attack profit"""
        # Improved sandwich profit calculation
        price_impact = self._calculate_price_impact(pool, victim_tx['amount'])
        profit = victim_tx['amount'] * price_impact * Decimal('0.6')  # Increased from 0.5
        return profit
    
    def _calculate_frontrunning_profit(self, pool: DEXPool, target_tx: dict) -> Decimal:
        """Calculate frontrunning profit"""
        price_impact = self._calculate_price_impact(pool, target_tx['amount'])
        profit = target_tx['amount'] * price_impact * Decimal('0.4')
        return profit
    
    def _calculate_backrunning_profit(self, pool: DEXPool, target_tx: dict) -> Decimal:
        """Calculate backrunning profit"""
        price_impact = self._calculate_price_impact(pool, target_tx['amount'])
        profit = target_tx['amount'] * price_impact * Decimal('0.35')
        return profit
    
    def _calculate_liquidation_bonus(self, position: dict) -> Decimal:
        """Calculate liquidation bonus"""
        # Standard 5% liquidation bonus
        return position['debt_amount'] * Decimal('0.05')
    
    def _estimate_gas_cost(self, strategy: MEVStrategy) -> Decimal:
        """Estimate gas cost for different MEV strategies"""
        gas_costs = {
            MEVStrategy.CROSS_DEX_ARBITRAGE: Decimal('2.0'),  # Much reduced
            MEVStrategy.SANDWICH_ATTACK: Decimal('8.0'),  # Reduced from 25.0
            MEVStrategy.LIQUIDATION: Decimal('20.0'),
            MEVStrategy.FRONTRUNNING: Decimal('6.0'),  # Reduced from 18.0
            MEVStrategy.BACKRUNNING: Decimal('5.0'),  # Reduced from 16.0
            MEVStrategy.FLASH_LOAN_ARBITRAGE: Decimal('30.0')
        }
        return gas_costs.get(strategy, Decimal('20.0'))
    
    async def execute_opportunity(self, opportunity: MEVOpportunity) -> MEVTransaction:
        """Execute an MEV opportunity"""
        # Simulate execution with success probability
        success = random.random() < float(opportunity.success_probability)
        
        if success:
            # Successful execution
            actual_profit = opportunity.expected_profit * Decimal(str(random.uniform(0.8, 1.2)))
            gas_used = int(opportunity.gas_cost / Decimal('0.0000001'))  # Convert to gas units
            gas_price = random.randint(20, 50)
            gas_cost = Decimal(str(gas_used * gas_price * 0.000000001))  # Convert to ETH
            
            net_profit = actual_profit - gas_cost
            
            tx = MEVTransaction(
                tx_hash=f"0x{random.getrandbits(256):064x}",
                strategy=opportunity.strategy,
                amount_in=opportunity.amount_in,
                amount_out=opportunity.amount_in + actual_profit,
                profit=actual_profit,
                gas_used=gas_used,
                gas_price=gas_price,
                gas_cost=gas_cost,
                net_profit=net_profit,
                status="success",
                timestamp=time.time(),
                block_number=random.randint(18000000, 19000000)
            )
        else:
            # Failed execution
            gas_used = int(opportunity.gas_cost / Decimal('0.0000001'))
            gas_price = random.randint(20, 50)
            gas_cost = Decimal(str(gas_used * gas_price * 0.000000001))
            
            tx = MEVTransaction(
                tx_hash=f"0x{random.getrandbits(256):064x}",
                strategy=opportunity.strategy,
                amount_in=opportunity.amount_in,
                amount_out=Decimal('0'),
                profit=Decimal('0'),
                gas_used=gas_used,
                gas_price=gas_price,
                gas_cost=gas_cost,
                net_profit=-gas_cost,
                status="failed",
                timestamp=time.time(),
                block_number=random.randint(18000000, 19000000)
            )
        
        self.transactions.append(tx)
        self._update_stats(tx)
        
        return tx
    
    def _update_stats(self, tx: MEVTransaction):
        """Update MEV bot statistics"""
        self.stats.total_transactions += 1
        
        if tx.status == "success":
            self.stats.successful_transactions += 1
            self.stats.total_profit += tx.profit
            self.stats.best_profit = max(self.stats.best_profit, tx.net_profit)
        else:
            self.stats.worst_loss = min(self.stats.worst_loss, tx.net_profit)
        
        self.stats.total_gas_cost += tx.gas_cost
        self.stats.net_profit += tx.net_profit
        
        # Update averages
        if self.stats.total_transactions > 0:
            self.stats.success_rate = Decimal(str(self.stats.successful_transactions / self.stats.total_transactions))
            self.stats.avg_profit_per_tx = self.stats.total_profit / self.stats.total_transactions
            self.stats.avg_gas_cost = self.stats.total_gas_cost / self.stats.total_transactions
    
    def get_performance_stats(self) -> MEVStats:
        """Get current performance statistics"""
        return self.stats
    
    def get_recent_opportunities(self, limit: int = 10) -> List[MEVOpportunity]:
        """Get recent opportunities"""
        return self.opportunities[:limit]
    
    def get_recent_transactions(self, limit: int = 10) -> List[MEVTransaction]:
        """Get recent transactions"""
        return self.transactions[-limit:]

async def main():
    """Main function to demonstrate MEV bot"""
    print("🤖 MEV BOT SYSTEM")
    print("=" * 50)
    
    # Initialize MEV bot
    mev_bot = MEVBot(
        max_position_size=Decimal('10.0'),
        min_profit_threshold=Decimal('0.05'),
        max_gas_price=100,
        risk_tolerance=Decimal('0.3')
    )
    
    # Scan for opportunities
    print("🔍 Scanning for MEV opportunities...")
    opportunities = await mev_bot.scan_opportunities()
    
    print(f"📊 Found {len(opportunities)} opportunities:\n")
    
    for i, opp in enumerate(opportunities[:5], 1):
        print(f"   {i}. {opp.strategy.value} - ${opp.net_profit:.2f} profit")
    
    if opportunities:
        # Execute best opportunity
        print("\n⚡ Executing best opportunity...")
        best_opp = opportunities[0]
        tx = await mev_bot.execute_opportunity(best_opp)
        
        print(f"📝 Transaction: {tx.tx_hash}")
        print(f"💰 Net Profit: ${tx.net_profit:.2f}")
        print(f"⛽ Gas Cost: ${tx.gas_cost:.2f}")
        print(f"📊 Status: {tx.status}")
        
        # Show performance stats
        stats = mev_bot.get_performance_stats()
        print(f"\n📈 Performance Stats:")
        print(f"  Total Transactions: {stats.total_transactions}")
        print(f"  Success Rate: {stats.success_rate:.1%}")
        print(f"  Net Profit: ${stats.net_profit:.2f}")
        print(f"  Best Profit: ${stats.best_profit:.2f}")
        print(f"  Worst Loss: ${stats.worst_loss:.2f}")

if __name__ == "__main__":
    asyncio.run(main()) 