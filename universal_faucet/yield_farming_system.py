#!/usr/bin/env python3
"""
Universal Faucet Yield Farming System
=====================================
Advanced yield farming with multi-protocol optimization,
risk management, and automated strategy selection.
"""

import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
from decimal import Decimal, getcontext
import logging

# Set high precision for financial calculations
getcontext().prec = 50


class YieldProtocol(Enum):
    """Supported yield farming protocols."""
    AAVE = "aave"
    COMPOUND = "compound"
    CURVE = "curve"
    YEARN = "yearn"
    CONVEX = "convex"
    BALANCER = "balancer"
    UNISWAP_V3 = "uniswap_v3"
    SUSHISWAP = "sushiswap"


class StrategyType(Enum):
    """Yield farming strategy types."""
    LENDING = "lending"
    LIQUIDITY_PROVISION = "liquidity_provision"
    YIELD_AGGREGATION = "yield_aggregation"
    STAKING = "staking"
    GOVERNANCE = "governance"
    LEVERAGED_YIELD = "leveraged_yield"


class RiskLevel(Enum):
    """Risk assessment levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


@dataclass
class YieldPool:
    """Yield farming pool representation."""
    protocol: YieldProtocol
    strategy_type: StrategyType
    pool_name: str
    pool_address: str
    apy: Decimal
    tvl: Decimal  # Total Value Locked
    risk_level: RiskLevel
    min_deposit: Decimal
    max_deposit: Decimal
    lock_period: int  # Days
    withdrawal_fee: Decimal
    performance_fee: Decimal
    supported_tokens: List[str]
    is_active: bool = True


@dataclass
class YieldStrategy:
    """Yield farming strategy configuration."""
    name: str
    description: str
    target_apy: Decimal
    max_risk: RiskLevel
    min_tvl: Decimal
    max_allocation: Decimal
    rebalance_frequency: int  # Days
    protocols: List[YieldProtocol]
    tokens: List[str]


@dataclass
class YieldOpportunity:
    """Yield farming opportunity details."""
    pool: YieldPool
    expected_apy: Decimal
    risk_score: float  # 0-1
    confidence: float  # 0-1
    estimated_return: Decimal
    gas_cost: int
    lock_period: int
    liquidity_score: float  # 0-1


@dataclass
class YieldPortfolio:
    """Yield farming portfolio."""
    total_value: Decimal
    total_apy: Decimal
    weighted_risk: float
    active_positions: List[Dict[str, Any]]
    performance_history: List[Dict[str, Any]]
    rebalance_needed: bool = False


class YieldFarmingEngine:
    """Advanced yield farming execution engine."""
    
    def __init__(self):
        self.protocols = self._initialize_protocols()
        self.pools = self._initialize_pools()
        self.strategies = self._initialize_strategies()
        self.portfolio = YieldPortfolio(
            total_value=Decimal('0'),
            total_apy=Decimal('0'),
            weighted_risk=0.0,
            active_positions=[],
            performance_history=[]
        )
        self.risk_manager = YieldRiskManager()
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def _initialize_protocols(self) -> Dict[YieldProtocol, Dict[str, Any]]:
        """Initialize yield farming protocol configurations."""
        return {
            YieldProtocol.AAVE: {
                "name": "Aave",
                "address": "0x7d2768dE32b0b80b7a3454c06BdAc94A69DDc7A9",
                "type": "lending",
                "risk_level": RiskLevel.LOW,
                "min_deposit": Decimal('100'),
                "performance_fee": Decimal('0.001'),  # 0.1%
                "withdrawal_fee": Decimal('0')
            },
            YieldProtocol.COMPOUND: {
                "name": "Compound",
                "address": "0x3d9819210A31b4961b30EF54bE2aeD79B9c9Cd3B",
                "type": "lending",
                "risk_level": RiskLevel.LOW,
                "min_deposit": Decimal('50'),
                "performance_fee": Decimal('0.002'),  # 0.2%
                "withdrawal_fee": Decimal('0')
            },
            YieldProtocol.CURVE: {
                "name": "Curve Finance",
                "address": "0x90E00ACe148ca3b23Ac1bC8C240C2a7Dd9c2d7f5",
                "type": "liquidity_provision",
                "risk_level": RiskLevel.MEDIUM,
                "min_deposit": Decimal('1000'),
                "performance_fee": Decimal('0.005'),  # 0.5%
                "withdrawal_fee": Decimal('0.001')  # 0.1%
            },
            YieldProtocol.YEARN: {
                "name": "Yearn Finance",
                "address": "0x0bc529c00C6401aEF6D220BE8C6Ea1667F6Ad9eE",
                "type": "yield_aggregation",
                "risk_level": RiskLevel.MEDIUM,
                "min_deposit": Decimal('500'),
                "performance_fee": Decimal('0.02'),  # 2%
                "withdrawal_fee": Decimal('0.005')  # 0.5%
            },
            YieldProtocol.CONVEX: {
                "name": "Convex Finance",
                "address": "0xF403C135812408BFbE8713b5A23a04b3D48AAE31",
                "type": "yield_aggregation",
                "risk_level": RiskLevel.HIGH,
                "min_deposit": Decimal('1000'),
                "performance_fee": Decimal('0.015'),  # 1.5%
                "withdrawal_fee": Decimal('0.002')  # 0.2%
            },
            YieldProtocol.BALANCER: {
                "name": "Balancer",
                "address": "0xBA12222222228d8Ba445958a75a0704d566BF2C8",
                "type": "liquidity_provision",
                "risk_level": RiskLevel.MEDIUM,
                "min_deposit": Decimal('500'),
                "performance_fee": Decimal('0.003'),  # 0.3%
                "withdrawal_fee": Decimal('0.001')  # 0.1%
            },
            YieldProtocol.UNISWAP_V3: {
                "name": "Uniswap V3",
                "address": "0x1F98431c8aD98523631AE4a59f267346ea31F984",
                "type": "liquidity_provision",
                "risk_level": RiskLevel.MEDIUM,
                "min_deposit": Decimal('200'),
                "performance_fee": Decimal('0.0025'),  # 0.25%
                "withdrawal_fee": Decimal('0.0005')  # 0.05%
            },
            YieldProtocol.SUSHISWAP: {
                "name": "SushiSwap",
                "address": "0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F",
                "type": "liquidity_provision",
                "risk_level": RiskLevel.MEDIUM,
                "min_deposit": Decimal('300'),
                "performance_fee": Decimal('0.003'),  # 0.3%
                "withdrawal_fee": Decimal('0.001')  # 0.1%
            }
        }
    
    def _initialize_pools(self) -> List[YieldPool]:
        """Initialize yield farming pools."""
        return [
            # Aave Pools
            YieldPool(
                protocol=YieldProtocol.AAVE,
                strategy_type=StrategyType.LENDING,
                pool_name="Aave USDC Pool",
                pool_address="0xBcca60bB61934080951369a648Fb03DF4F96263C",
                apy=Decimal('0.045'),  # 4.5% APY
                tvl=Decimal('50000000'),  # $50M TVL
                risk_level=RiskLevel.LOW,
                min_deposit=Decimal('100'),
                max_deposit=Decimal('1000000'),
                lock_period=0,
                withdrawal_fee=Decimal('0'),
                performance_fee=Decimal('0.001'),
                supported_tokens=["USDC"]
            ),
            YieldPool(
                protocol=YieldProtocol.AAVE,
                strategy_type=StrategyType.LENDING,
                pool_name="Aave WETH Pool",
                pool_address="0x030bA81f1c18d280636F32af80b9AAd02Cf0854e",
                apy=Decimal('0.032'),  # 3.2% APY
                tvl=Decimal('30000000'),  # $30M TVL
                risk_level=RiskLevel.LOW,
                min_deposit=Decimal('100'),
                max_deposit=Decimal('1000000'),
                lock_period=0,
                withdrawal_fee=Decimal('0'),
                performance_fee=Decimal('0.001'),
                supported_tokens=["WETH"]
            ),
            
            # Compound Pools
            YieldPool(
                protocol=YieldProtocol.COMPOUND,
                strategy_type=StrategyType.LENDING,
                pool_name="Compound USDC Pool",
                pool_address="0x39AA39c021dfbaE8faC545936693aC917d5E7563",
                apy=Decimal('0.042'),  # 4.2% APY
                tvl=Decimal('40000000'),  # $40M TVL
                risk_level=RiskLevel.LOW,
                min_deposit=Decimal('50'),
                max_deposit=Decimal('500000'),
                lock_period=0,
                withdrawal_fee=Decimal('0'),
                performance_fee=Decimal('0.002'),
                supported_tokens=["USDC"]
            ),
            
            # Curve Pools
            YieldPool(
                protocol=YieldProtocol.CURVE,
                strategy_type=StrategyType.LIQUIDITY_PROVISION,
                pool_name="Curve 3Pool",
                pool_address="0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7",
                apy=Decimal('0.085'),  # 8.5% APY
                tvl=Decimal('80000000'),  # $80M TVL
                risk_level=RiskLevel.MEDIUM,
                min_deposit=Decimal('1000'),
                max_deposit=Decimal('5000000'),
                lock_period=7,
                withdrawal_fee=Decimal('0.001'),
                performance_fee=Decimal('0.005'),
                supported_tokens=["USDC", "USDT", "DAI"]
            ),
            
            # Yearn Pools
            YieldPool(
                protocol=YieldProtocol.YEARN,
                strategy_type=StrategyType.YIELD_AGGREGATION,
                pool_name="Yearn USDC Vault",
                pool_address="0x5f18C75AbDAe578b483E5F43A12bE1D9E9C4f959",
                apy=Decimal('0.125'),  # 12.5% APY
                tvl=Decimal('25000000'),  # $25M TVL
                risk_level=RiskLevel.MEDIUM,
                min_deposit=Decimal('500'),
                max_deposit=Decimal('2000000'),
                lock_period=0,
                withdrawal_fee=Decimal('0.005'),
                performance_fee=Decimal('0.02'),
                supported_tokens=["USDC"]
            ),
            
            # Convex Pools
            YieldPool(
                protocol=YieldProtocol.CONVEX,
                strategy_type=StrategyType.YIELD_AGGREGATION,
                pool_name="Convex 3Pool",
                pool_address="0x4c2A8fDc8C46e66d2489d5F8526c1B48668483A6",
                apy=Decimal('0.145'),  # 14.5% APY
                tvl=Decimal('15000000'),  # $15M TVL
                risk_level=RiskLevel.HIGH,
                min_deposit=Decimal('1000'),
                max_deposit=Decimal('3000000'),
                lock_period=14,
                withdrawal_fee=Decimal('0.002'),
                performance_fee=Decimal('0.015'),
                supported_tokens=["USDC", "USDT", "DAI"]
            ),
            
            # Balancer Pools
            YieldPool(
                protocol=YieldProtocol.BALANCER,
                strategy_type=StrategyType.LIQUIDITY_PROVISION,
                pool_name="Balancer USDC/WETH Pool",
                pool_address="0x5c6ee304399dbdb9c8ef3ab87e5f6b8c0e4b8c0e",
                apy=Decimal('0.065'),  # 6.5% APY
                tvl=Decimal('20000000'),  # $20M TVL
                risk_level=RiskLevel.MEDIUM,
                min_deposit=Decimal('500'),
                max_deposit=Decimal('1000000'),
                lock_period=0,
                withdrawal_fee=Decimal('0.001'),
                performance_fee=Decimal('0.003'),
                supported_tokens=["USDC", "WETH"]
            )
        ]
    
    def _initialize_strategies(self) -> List[YieldStrategy]:
        """Initialize yield farming strategies."""
        return [
            YieldStrategy(
                name="Conservative Lending",
                description="Low-risk lending across Aave and Compound",
                target_apy=Decimal('0.04'),  # 4% target
                max_risk=RiskLevel.LOW,
                min_tvl=Decimal('10000000'),  # $10M minimum TVL
                max_allocation=Decimal('0.6'),  # 60% max allocation
                rebalance_frequency=30,  # 30 days
                protocols=[YieldProtocol.AAVE, YieldProtocol.COMPOUND],
                tokens=["USDC", "USDT", "DAI"]
            ),
            YieldStrategy(
                name="Balanced Yield",
                description="Medium-risk mix of lending and liquidity provision",
                target_apy=Decimal('0.08'),  # 8% target
                max_risk=RiskLevel.MEDIUM,
                min_tvl=Decimal('50000000'),  # $50M minimum TVL
                max_allocation=Decimal('0.8'),  # 80% max allocation
                rebalance_frequency=14,  # 14 days
                protocols=[YieldProtocol.AAVE, YieldProtocol.CURVE, YieldProtocol.BALANCER],
                tokens=["USDC", "USDT", "DAI", "WETH"]
            ),
            YieldStrategy(
                name="Aggressive Yield",
                description="High-risk yield aggregation strategies",
                target_apy=Decimal('0.12'),  # 12% target
                max_risk=RiskLevel.HIGH,
                min_tvl=Decimal('20000000'),  # $20M minimum TVL
                max_allocation=Decimal('0.9'),  # 90% max allocation
                rebalance_frequency=7,  # 7 days
                protocols=[YieldProtocol.YEARN, YieldProtocol.CONVEX, YieldProtocol.CURVE],
                tokens=["USDC", "USDT", "DAI", "WETH"]
            )
        ]
    
    async def scan_yield_opportunities(self, max_risk: RiskLevel = RiskLevel.HIGH) -> List[YieldOpportunity]:
        """Scan for profitable yield farming opportunities."""
        self.logger.info(f"🔍 Scanning yield opportunities with max risk: {max_risk.value}")
        
        opportunities = []
        
        for pool in self.pools:
            if not pool.is_active:
                continue
            
            # Check risk level
            if pool.risk_level.value > max_risk.value:
                continue
            
            # Calculate opportunity metrics
            opportunity = await self._analyze_yield_opportunity(pool)
            if opportunity:
                opportunities.append(opportunity)
        
        # Sort by expected APY descending
        opportunities.sort(key=lambda x: x.expected_apy, reverse=True)
        
        self.logger.info(f"📈 Found {len(opportunities)} yield opportunities")
        return opportunities[:10]  # Return top 10
    
    async def _analyze_yield_opportunity(self, pool: YieldPool) -> Optional[YieldOpportunity]:
        """Analyze individual yield farming opportunity."""
        
        # Calculate risk score (0-1)
        risk_score = self._calculate_risk_score(pool)
        
        # Calculate confidence based on TVL and APY stability
        confidence = self._calculate_confidence(pool)
        
        # Estimate gas cost
        gas_cost = self._estimate_gas_cost(pool.protocol)
        
        # Calculate liquidity score
        liquidity_score = min(1.0, float(pool.tvl) / 100000000)  # Normalize to $100M
        
        # Calculate estimated return (simplified)
        estimated_return = pool.apy * Decimal('0.95')  # Assume 95% of advertised APY
        
        return YieldOpportunity(
            pool=pool,
            expected_apy=pool.apy,
            risk_score=risk_score,
            confidence=confidence,
            estimated_return=estimated_return,
            gas_cost=gas_cost,
            lock_period=pool.lock_period,
            liquidity_score=liquidity_score
        )
    
    def _calculate_risk_score(self, pool: YieldPool) -> float:
        """Calculate risk score for a pool (0-1)."""
        base_risk = {
            RiskLevel.LOW: 0.2,
            RiskLevel.MEDIUM: 0.5,
            RiskLevel.HIGH: 0.8,
            RiskLevel.VERY_HIGH: 0.95
        }.get(pool.risk_level, 0.5)
        
        # Adjust based on TVL (higher TVL = lower risk)
        tvl_factor = min(1.0, float(pool.tvl) / 100000000)  # Normalize to $100M
        tvl_adjustment = (1 - tvl_factor) * 0.3  # Up to 30% risk reduction
        
        # Adjust based on lock period (longer lock = higher risk)
        lock_adjustment = min(0.2, pool.lock_period / 365 * 0.2)  # Up to 20% risk increase
        
        final_risk = base_risk - tvl_adjustment + lock_adjustment
        return max(0.0, min(1.0, final_risk))
    
    def _calculate_confidence(self, pool: YieldPool) -> float:
        """Calculate confidence score for a pool (0-1)."""
        # Base confidence on TVL and protocol reputation
        tvl_confidence = min(1.0, float(pool.tvl) / 50000000)  # $50M = 100% confidence
        
        # Protocol reputation scores
        protocol_confidence = {
            YieldProtocol.AAVE: 0.95,
            YieldProtocol.COMPOUND: 0.90,
            YieldProtocol.CURVE: 0.85,
            YieldProtocol.YEARN: 0.80,
            YieldProtocol.CONVEX: 0.75,
            YieldProtocol.BALANCER: 0.85,
            YieldProtocol.UNISWAP_V3: 0.90,
            YieldProtocol.SUSHISWAP: 0.80
        }.get(pool.protocol, 0.70)
        
        # Weighted average
        confidence = (tvl_confidence * 0.6) + (protocol_confidence * 0.4)
        return max(0.0, min(1.0, confidence))
    
    def _estimate_gas_cost(self, protocol: YieldProtocol) -> int:
        """Estimate gas cost for protocol interaction."""
        gas_costs = {
            YieldProtocol.AAVE: 150000,
            YieldProtocol.COMPOUND: 120000,
            YieldProtocol.CURVE: 200000,
            YieldProtocol.YEARN: 250000,
            YieldProtocol.CONVEX: 300000,
            YieldProtocol.BALANCER: 180000,
            YieldProtocol.UNISWAP_V3: 160000,
            YieldProtocol.SUSHISWAP: 140000
        }
        return gas_costs.get(protocol, 200000)
    
    async def optimize_portfolio(self, available_capital: Decimal, 
                               target_apy: Decimal, max_risk: RiskLevel) -> YieldPortfolio:
        """Optimize yield farming portfolio."""
        self.logger.info(f"🎯 Optimizing portfolio with ${available_capital} capital")
        
        # Scan opportunities
        opportunities = await self.scan_yield_opportunities(max_risk)
        
        if not opportunities:
            return YieldPortfolio(
                total_value=Decimal('0'),
                total_apy=Decimal('0'),
                weighted_risk=0.0,
                active_positions=[],
                performance_history=[]
            )
        
        # Select optimal allocation
        portfolio = await self._calculate_optimal_allocation(opportunities, available_capital, target_apy)
        
        # Update portfolio
        self.portfolio = portfolio
        
        return portfolio
    
    async def _calculate_optimal_allocation(self, opportunities: List[YieldOpportunity],
                                         available_capital: Decimal, target_apy: Decimal) -> YieldPortfolio:
        """Calculate optimal capital allocation across opportunities."""
        
        # Simple allocation strategy: allocate based on APY and risk
        allocations = []
        total_allocated = Decimal('0')
        
        for opp in opportunities:
            if total_allocated >= available_capital:
                break
            
            # Calculate allocation based on APY and confidence
            allocation_score = float(opp.expected_apy) * opp.confidence * (1 - opp.risk_score)
            
            # Allocate up to 20% of capital per opportunity
            max_allocation = available_capital * Decimal('0.2')
            allocation = min(max_allocation, available_capital - total_allocated)
            
            if allocation > Decimal('0'):
                allocations.append({
                    "opportunity": opp,
                    "allocation": allocation,
                    "expected_return": allocation * opp.expected_apy
                })
                total_allocated += allocation
        
        # Calculate portfolio metrics
        total_apy = sum(alloc["expected_return"] for alloc in allocations) / total_allocated if total_allocated > 0 else Decimal('0')
        weighted_risk = sum(alloc["opportunity"].risk_score * float(alloc["allocation"]) for alloc in allocations) / float(total_allocated) if total_allocated > 0 else 0.0
        
        return YieldPortfolio(
            total_value=total_allocated,
            total_apy=total_apy,
            weighted_risk=weighted_risk,
            active_positions=allocations,
            performance_history=[]
        )
    
    async def execute_yield_farming(self, portfolio: YieldPortfolio) -> Dict[str, Any]:
        """Execute yield farming strategy."""
        self.logger.info("🚀 Executing yield farming strategy")
        
        results = []
        total_gas_used = 0
        total_fees_paid = Decimal('0')
        
        for position in portfolio.active_positions:
            opp = position["opportunity"]
            allocation = position["allocation"]
            
            # Simulate execution
            result = await self._execute_single_position(opp, allocation)
            results.append(result)
            
            total_gas_used += result["gas_used"]
            total_fees_paid += result["fees_paid"]
        
        # Calculate performance
        total_invested = sum(pos["allocation"] for pos in portfolio.active_positions)
        total_expected_return = sum(pos["expected_return"] for pos in portfolio.active_positions)
        
        return {
            "total_invested": total_invested,
            "total_expected_return": total_expected_return,
            "total_gas_used": total_gas_used,
            "total_fees_paid": total_fees_paid,
            "positions": results,
            "portfolio_apy": portfolio.total_apy,
            "weighted_risk": portfolio.weighted_risk
        }
    
    async def _execute_single_position(self, opportunity: YieldOpportunity, 
                                     allocation: Decimal) -> Dict[str, Any]:
        """Execute single yield farming position."""
        
        # Simulate transaction execution
        await asyncio.sleep(0.5)  # Simulate network delay
        
        # Calculate fees
        protocol_config = self.protocols[opportunity.pool.protocol]
        performance_fee = allocation * protocol_config["performance_fee"]
        withdrawal_fee = allocation * opportunity.pool.withdrawal_fee
        
        # Simulate success/failure based on confidence
        import random
        success_probability = opportunity.confidence * (1 - opportunity.risk_score * 0.3)
        
        if random.random() < success_probability:
            status = "success"
            gas_used = opportunity.gas_cost
            fees_paid = performance_fee
        else:
            status = "failed"
            gas_used = opportunity.gas_cost // 2  # Partial execution
            fees_paid = Decimal('0')
        
        return {
            "pool_name": opportunity.pool.pool_name,
            "protocol": opportunity.pool.protocol.value,
            "allocation": allocation,
            "expected_apy": opportunity.expected_apy,
            "status": status,
            "gas_used": gas_used,
            "fees_paid": fees_paid,
            "lock_period": opportunity.lock_period
        }
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get yield farming performance statistics."""
        if not self.portfolio.active_positions:
            return {"total_positions": 0, "total_apy": 0, "total_risk": 0}
        
        total_positions = len(self.portfolio.active_positions)
        total_apy = float(self.portfolio.total_apy)
        total_risk = self.portfolio.weighted_risk
        
        return {
            "total_positions": total_positions,
            "total_apy": total_apy,
            "total_risk": total_risk,
            "total_value": float(self.portfolio.total_value),
            "portfolio_health": "good" if total_risk < 0.5 else "moderate" if total_risk < 0.7 else "high"
        }


class YieldRiskManager:
    """Risk management for yield farming operations."""
    
    def __init__(self):
        self.max_portfolio_risk = 0.8
        self.max_single_position = Decimal('0.3')  # 30% max per position
        self.min_diversification = 3  # Minimum 3 positions
    
    async def assess_portfolio_risk(self, portfolio: YieldPortfolio) -> Dict[str, Any]:
        """Assess portfolio risk."""
        
        # Check portfolio risk level
        risk_level = "LOW" if portfolio.weighted_risk < 0.3 else "MEDIUM" if portfolio.weighted_risk < 0.6 else "HIGH"
        
        # Check diversification
        diversification_score = len(portfolio.active_positions) / self.min_diversification
        diversification_ok = diversification_score >= 1.0
        
        # Check single position concentration
        max_position = max([pos["allocation"] for pos in portfolio.active_positions]) if portfolio.active_positions else Decimal('0')
        concentration_ok = max_position <= portfolio.total_value * self.max_single_position
        
        return {
            "risk_level": risk_level,
            "weighted_risk": portfolio.weighted_risk,
            "diversification_ok": diversification_ok,
            "concentration_ok": concentration_ok,
            "overall_safe": portfolio.weighted_risk <= self.max_portfolio_risk and diversification_ok and concentration_ok
        }


async def main():
    """Demo yield farming system."""
    print("🌾 Universal Faucet Yield Farming System")
    print("=" * 50)
    
    # Initialize yield farming engine
    engine = YieldFarmingEngine()
    
    # Scan for opportunities
    print("\n🔍 Scanning for yield opportunities...")
    opportunities = await engine.scan_yield_opportunities(RiskLevel.MEDIUM)
    
    if not opportunities:
        print("❌ No yield opportunities found")
        return
    
    print(f"\n📈 Found {len(opportunities)} opportunities:")
    for i, opp in enumerate(opportunities, 1):
        print(f"  {i}. {opp.pool.pool_name}: {opp.expected_apy:.1%} APY "
              f"(confidence: {opp.confidence:.1%}, risk: {opp.risk_score:.1%})")
    
    # Optimize portfolio
    available_capital = Decimal('50000')  # $50k
    target_apy = Decimal('0.08')  # 8% target
    max_risk = RiskLevel.MEDIUM
    
    print(f"\n🎯 Optimizing portfolio with ${available_capital} capital...")
    portfolio = await engine.optimize_portfolio(available_capital, target_apy, max_risk)
    
    print(f"\n📊 Portfolio Optimization Results:")
    print(f"   Total Allocated: ${portfolio.total_value:,.2f}")
    print(f"   Portfolio APY: {portfolio.total_apy:.1%}")
    print(f"   Weighted Risk: {portfolio.weighted_risk:.1%}")
    print(f"   Active Positions: {len(portfolio.active_positions)}")
    
    # Execute strategy
    if portfolio.active_positions:
        print(f"\n🚀 Executing yield farming strategy...")
        results = await engine.execute_yield_farming(portfolio)
        
        print(f"\n📈 Execution Results:")
        print(f"   Total Invested: ${results['total_invested']:,.2f}")
        print(f"   Expected Annual Return: ${results['total_expected_return']:,.2f}")
        print(f"   Total Gas Used: {results['total_gas_used']:,}")
        print(f"   Total Fees Paid: ${results['total_fees_paid']:,.2f}")
        
        print(f"\n📋 Position Details:")
        for i, pos in enumerate(results['positions'], 1):
            status_emoji = "✅" if pos['status'] == 'success' else "❌"
            print(f"  {i}. {status_emoji} {pos['pool_name']}: ${pos['allocation']:,.2f} "
                  f"({pos['expected_apy']:.1%} APY)")
    
    # Show performance stats
    stats = engine.get_performance_stats()
    print(f"\n📊 Performance Statistics:")
    print(f"   Total Positions: {stats['total_positions']}")
    print(f"   Portfolio APY: {stats['total_apy']:.1%}")
    print(f"   Risk Level: {stats['portfolio_health'].upper()}")
    
    print("\n✅ Yield farming system demonstration complete!")


if __name__ == "__main__":
    asyncio.run(main()) 