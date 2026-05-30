"""
Rank-Logic Algorithm for Universal Faucet
=========================================

Adaptive control system using hierarchical response functions for intelligent
token distribution and abuse prevention.
"""

import numpy as np
import time
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class RankCategory(Enum):
    """Rank categories for different user behaviors."""
    TRUSTED = "trusted"
    NORMAL = "normal"
    SUSPICIOUS = "suspicious"
    ABUSIVE = "abusive"


@dataclass
class RankConfig:
    """Configuration for rank-logic algorithm."""
    n_components: int = 32
    logic_depth: int = 6
    cooldown_base: int = 3600  # 1 hour
    success_threshold: float = 0.7
    abuse_threshold: float = 0.9
    decay_factor: float = 0.95
    noise_amplitude: float = 0.1
    memory_depth: int = 100


class RankLogicCorrelatedAlgorithm:
    """
    Rank-Logic Correlated Algorithm for adaptive faucet control.
    
    Implements the hierarchical response function:
    Ĥ(t) = Σᵢ₌₁ᴺ αᵢ(t) * σ(βᵢ(t) * Ĥ(t-τᵢ)) + ηĤ(t-τ)σ(γĤ(t-τ)) + ε(t)
    """
    
    def __init__(self, config: RankConfig):
        self.config = config
        self.history: Dict[str, List[Dict]] = {}
        self.component_weights = np.random.randn(config.n_components)
        self.component_biases = np.random.randn(config.n_components)
        self.component_delays = np.random.randint(1, config.logic_depth + 1, config.n_components)
        
        # Adaptive parameters
        self.eta = 0.1  # Feedback strength
        self.gamma = 0.5  # Nonlinear scaling
        self.tau = 1  # Memory delay
        
        # Initialize hierarchical state
        self.hierarchical_state = np.zeros(config.n_components)
        self.last_update = time.time()
        
        logger.info(f"Initialized RankLogic with {config.n_components} components")
    
    def softplus(self, x: np.ndarray) -> np.ndarray:
        """Softplus activation function."""
        return np.log1p(np.exp(np.clip(x, -500, 500)))
    
    def sigmoid(self, x: np.ndarray) -> np.ndarray:
        """Sigmoid activation function."""
        return 1 / (1 + np.exp(-np.clip(x, -500, 500)))
    
    def compute_hierarchical_response(self, t: float, wallet: str = None) -> Tuple[float, float]:
        """
        Compute the hierarchical response function Ĥ(t).
        
        Args:
            t: Current time
            wallet: Wallet address for user-specific computation
            
        Returns:
            Tuple of (hierarchical_response, dynamic_rank)
        """
        # Get historical data for this wallet
        wallet_history = self.history.get(wallet, []) if wallet else []
        
        # Component-wise computation
        component_responses = np.zeros(self.config.n_components)
        
        for i in range(self.config.n_components):
            # Time-delayed input
            delay = self.component_delays[i]
            delayed_t = t - delay
            
            # Historical response at delayed time
            if wallet_history:
                # Find closest historical entry
                closest_entry = min(wallet_history, 
                                 key=lambda x: abs(x['timestamp'] - delayed_t))
                delayed_response = closest_entry.get('hierarchical_response', 0.0)
            else:
                delayed_response = 0.0
            
            # Component computation: αᵢ(t) * σ(βᵢ(t) * Ĥ(t-τᵢ))
            alpha = self.component_weights[i] * np.exp(-self.config.decay_factor * (t - self.last_update))
            beta = self.component_biases[i]
            
            component_response = alpha * self.sigmoid(beta * delayed_response)
            component_responses[i] = component_response
        
        # Sum of components
        component_sum = np.sum(component_responses)
        
        # Feedback term: ηĤ(t-τ)σ(γĤ(t-τ))
        if wallet_history:
            feedback_response = wallet_history[-1].get('hierarchical_response', 0.0)
        else:
            feedback_response = 0.0
        
        feedback_term = self.eta * feedback_response * self.sigmoid(self.gamma * feedback_response)
        
        # Noise term: ε(t)
        noise = np.random.normal(0, self.config.noise_amplitude)
        
        # Final hierarchical response
        hierarchical_response = component_sum + feedback_term + noise
        
        # Compute dynamic rank (0-100)
        dynamic_rank = self._compute_dynamic_rank(hierarchical_response, wallet_history)
        
        return hierarchical_response, dynamic_rank
    
    def _compute_dynamic_rank(self, hierarchical_response: float, 
                            wallet_history: List[Dict]) -> float:
        """
        Compute dynamic rank based on hierarchical response and history.
        
        Args:
            hierarchical_response: Current hierarchical response
            wallet_history: User's claim history
            
        Returns:
            Dynamic rank (0-100)
        """
        if not wallet_history:
            return 50.0  # Default rank for new users
        
        # Recent success rate
        recent_claims = wallet_history[-10:] if len(wallet_history) >= 10 else wallet_history
        success_rate = sum(1 for claim in recent_claims if claim.get('success', False)) / len(recent_claims)
        
        # Time-based decay
        time_decay = np.exp(-self.config.decay_factor * (time.time() - self.last_update))
        
        # Abuse detection
        abuse_score = self._detect_abuse_patterns(wallet_history)
        
        # Combine factors
        base_rank = 50.0  # Neutral starting point
        
        # Adjust based on hierarchical response
        response_adjustment = (hierarchical_response - 0.5) * 20  # ±20 points
        
        # Adjust based on success rate
        success_adjustment = (success_rate - 0.5) * 30  # ±30 points
        
        # Adjust based on abuse patterns
        abuse_adjustment = -abuse_score * 40  # Penalty for abuse
        
        # Apply time decay
        total_rank = base_rank + response_adjustment + success_adjustment + abuse_adjustment
        final_rank = total_rank * time_decay
        
        # Clamp to 0-100 range
        return np.clip(final_rank, 0.0, 100.0)
    
    def _detect_abuse_patterns(self, wallet_history: List[Dict]) -> float:
        """
        Detect abuse patterns in user history.
        
        Args:
            wallet_history: User's claim history
            
        Returns:
            Abuse score (0-1)
        """
        if not wallet_history:
            return 0.0
        
        abuse_score = 0.0
        
        # Check claim frequency
        recent_claims = wallet_history[-24:]  # Last 24 claims
        if len(recent_claims) > 10:
            time_span = recent_claims[-1]['timestamp'] - recent_claims[0]['timestamp']
            if time_span < 3600:  # Less than 1 hour
                abuse_score += 0.3
        
        # Check failure rate
        failure_rate = 1 - sum(1 for claim in recent_claims if claim.get('success', False)) / len(recent_claims)
        abuse_score += failure_rate * 0.2
        
        # Check for rapid successive claims
        for i in range(1, len(recent_claims)):
            time_diff = recent_claims[i]['timestamp'] - recent_claims[i-1]['timestamp']
            if time_diff < 60:  # Less than 1 minute between claims
                abuse_score += 0.1
        
        return min(abuse_score, 1.0)
    
    def record_feedback(self, wallet: str, success: bool, 
                       hierarchical_response: float, dynamic_rank: float,
                       additional_info: Dict = None):
        """
        Record feedback for a claim attempt.
        
        Args:
            wallet: Wallet address
            success: Whether the claim was successful
            hierarchical_response: Computed hierarchical response
            dynamic_rank: Computed dynamic rank
            additional_info: Additional information about the claim
        """
        if wallet not in self.history:
            self.history[wallet] = []
        
        feedback_entry = {
            'timestamp': time.time(),
            'success': success,
            'hierarchical_response': hierarchical_response,
            'dynamic_rank': dynamic_rank,
            'additional_info': additional_info or {}
        }
        
        self.history[wallet].append(feedback_entry)
        
        # Limit history size
        if len(self.history[wallet]) > self.config.memory_depth:
            self.history[wallet] = self.history[wallet][-self.config.memory_depth:]
        
        # Update component weights based on feedback
        self._update_weights(wallet, success, hierarchical_response)
        
        logger.info(f"Recorded feedback for {wallet}: success={success}, rank={dynamic_rank:.2f}")
    
    def _update_weights(self, wallet: str, success: bool, hierarchical_response: float):
        """
        Update component weights based on feedback.
        
        Args:
            wallet: Wallet address
            success: Whether the claim was successful
            hierarchical_response: Computed hierarchical response
        """
        # Simple reinforcement learning update
        learning_rate = 0.01
        target = 1.0 if success else 0.0
        error = target - hierarchical_response
        
        # Update weights
        self.component_weights += learning_rate * error * np.random.randn(self.config.n_components)
        self.component_biases += learning_rate * error * np.random.randn(self.config.n_components)
        
        # Normalize weights
        self.component_weights = np.clip(self.component_weights, -1.0, 1.0)
        self.component_biases = np.clip(self.component_biases, -1.0, 1.0)
    
    def should_allow_claim(self, wallet: str, network: str = "sepolia") -> Tuple[bool, str, float]:
        """
        Determine if a claim should be allowed.
        
        Args:
            wallet: Wallet address
            network: Network identifier
            
        Returns:
            Tuple of (should_allow, reason, dynamic_rank)
        """
        current_time = time.time()
        hierarchical_response, dynamic_rank = self.compute_hierarchical_response(current_time, wallet)
        
        # Get user history
        wallet_history = self.history.get(wallet, [])
        
        # Check basic conditions
        if not wallet_history:
            # New user - allow with default rank
            return True, "new_user", dynamic_rank
        
        # Check cooldown
        last_claim = wallet_history[-1]['timestamp']
        cooldown = self._get_adaptive_cooldown(dynamic_rank)
        
        if current_time - last_claim < cooldown:
            remaining_time = cooldown - (current_time - last_claim)
            return False, f"cooldown_active_{remaining_time:.0f}s", dynamic_rank
        
        # Check abuse patterns
        abuse_score = self._detect_abuse_patterns(wallet_history)
        if abuse_score > self.config.abuse_threshold:
            return False, "abuse_detected", dynamic_rank
        
        # Check success rate
        recent_claims = wallet_history[-10:] if len(wallet_history) >= 10 else wallet_history
        success_rate = sum(1 for claim in recent_claims if claim.get('success', False)) / len(recent_claims)
        
        if success_rate < self.config.success_threshold:
            return False, "low_success_rate", dynamic_rank
        
        # Allow claim
        return True, "allowed", dynamic_rank
    
    def _get_adaptive_cooldown(self, dynamic_rank: float) -> float:
        """
        Get adaptive cooldown based on dynamic rank.
        
        Args:
            dynamic_rank: User's dynamic rank
            
        Returns:
            Cooldown period in seconds
        """
        # Higher rank = shorter cooldown
        rank_factor = 1.0 - (dynamic_rank / 100.0) * 0.5  # 0.5x to 1.0x
        return self.config.cooldown_base * rank_factor
    
    def get_user_stats(self, wallet: str) -> Dict:
        """
        Get comprehensive user statistics.
        
        Args:
            wallet: Wallet address
            
        Returns:
            Dictionary with user statistics
        """
        wallet_history = self.history.get(wallet, [])
        
        if not wallet_history:
            return {
                'total_claims': 0,
                'success_rate': 0.0,
                'average_rank': 50.0,
                'last_claim': None,
                'abuse_score': 0.0,
                'category': RankCategory.NORMAL.value
            }
        
        # Basic stats
        total_claims = len(wallet_history)
        success_rate = sum(1 for claim in wallet_history if claim.get('success', False)) / total_claims
        average_rank = np.mean([claim.get('dynamic_rank', 50.0) for claim in wallet_history])
        last_claim = wallet_history[-1]['timestamp'] if wallet_history else None
        abuse_score = self._detect_abuse_patterns(wallet_history)
        
        # Determine category
        if abuse_score > 0.8:
            category = RankCategory.ABUSIVE
        elif abuse_score > 0.5:
            category = RankCategory.SUSPICIOUS
        elif success_rate > 0.8 and average_rank > 70:
            category = RankCategory.TRUSTED
        else:
            category = RankCategory.NORMAL
        
        return {
            'total_claims': total_claims,
            'success_rate': success_rate,
            'average_rank': average_rank,
            'last_claim': last_claim,
            'abuse_score': abuse_score,
            'category': category.value
        }
    
    def get_system_stats(self) -> Dict:
        """
        Get system-wide statistics.
        
        Returns:
            Dictionary with system statistics
        """
        total_users = len(self.history)
        total_claims = sum(len(history) for history in self.history.values())
        
        if total_claims == 0:
            return {
                'total_users': total_users,
                'total_claims': total_claims,
                'average_success_rate': 0.0,
                'average_rank': 50.0,
                'category_distribution': {}
            }
        
        # Calculate averages
        all_claims = []
        for history in self.history.values():
            all_claims.extend(history)
        
        success_rate = sum(1 for claim in all_claims if claim.get('success', False)) / len(all_claims)
        average_rank = np.mean([claim.get('dynamic_rank', 50.0) for claim in all_claims])
        
        # Category distribution
        category_counts = {}
        for wallet in self.history:
            stats = self.get_user_stats(wallet)
            category = stats['category']
            category_counts[category] = category_counts.get(category, 0) + 1
        
        return {
            'total_users': total_users,
            'total_claims': total_claims,
            'average_success_rate': success_rate,
            'average_rank': average_rank,
            'category_distribution': category_counts
        } 