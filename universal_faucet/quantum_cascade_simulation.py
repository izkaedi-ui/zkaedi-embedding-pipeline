#!/usr/bin/env python3
"""
Universal Faucet - Quantum Cascade Simulation
============================================

Quantum simulation of cascade control with Mirror₁, Mirror₂, and Paradox[∞] operators.
Implements quantum error injection, coherence metrics, and phase evolution.
"""

import sys
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import time
import uuid

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig


class QuantumState(Enum):
    """Quantum state types."""
    PURE = "pure"
    MIXED = "mixed"
    ENTANGLED = "entangled"
    DECOHERED = "decohered"


class NoiseModel(Enum):
    """Quantum noise models."""
    DEPOLARIZING = "depolarizing"
    AMPLITUDE_DAMPING = "amplitude_damping"
    PHASE_DAMPING = "phase_damping"
    PHASE_FLIP = "phase_flip"
    BIT_FLIP = "bit_flip"
    CORRELATED = "correlated"


@dataclass
class QuantumParameters:
    """Quantum simulation parameters."""
    # Mirror parameters
    mirror1_angle: float = np.pi / 4
    mirror2_angle: float = np.pi / 3
    
    # Paradox parameters
    paradox_depth: int = 4
    paradox_decay: float = 0.5
    paradox_base_angle: float = np.pi / 6
    
    # Error parameters
    error_rate: float = 0.1
    noise_model: NoiseModel = NoiseModel.DEPOLARIZING
    
    # Evolution parameters
    time_steps: int = 100
    time_range: Tuple[float, float] = (0.0, 10.0)
    
    # Cascade parameters
    cascade_amplitude: float = 1.0
    cascade_frequency: float = 2.0
    cascade_phase: float = 0.0
    cascade_decay: float = 0.3
    
    # Coherence parameters
    coherence_threshold: float = 0.5
    decoherence_rate: float = 0.05


class MirrorOperator:
    """Mirror₁ and Mirror₂ operators as unitary reflection-like operators."""
    
    def __init__(self, angle: float, name: str = "Mirror"):
        self.angle = angle
        self.name = name
        self.operator = self._construct_operator()
        
    def _construct_operator(self) -> np.ndarray:
        """Construct mirror operator as rotation matrix."""
        cos_theta = np.cos(self.angle)
        sin_theta = np.sin(self.angle)
        
        return np.array([
            [cos_theta, -sin_theta],
            [sin_theta, cos_theta]
        ])
    
    def apply(self, state: np.ndarray) -> np.ndarray:
        """Apply mirror operator to quantum state."""
        return self.operator @ state
    
    def get_matrix(self) -> np.ndarray:
        """Get operator matrix."""
        return self.operator.copy()
    
    def __str__(self) -> str:
        return f"{self.name}(θ={self.angle:.3f})"


class ParadoxOperator:
    """Paradox[∞] as iterative deepening transformation."""
    
    def __init__(self, depth: int, decay: float, base_angle: float):
        self.depth = depth
        self.decay = decay
        self.base_angle = base_angle
        self.operator = self._construct_operator()
        
    def _construct_operator(self) -> np.ndarray:
        """Construct paradox operator as iterative deepening transformation."""
        # Base unitary (mirror-like rotation)
        cos_base = np.cos(self.base_angle)
        sin_base = np.sin(self.base_angle)
        base_unitary = np.array([
            [cos_base, -sin_base],
            [sin_base, cos_base]
        ])
        
        # Identity matrix
        identity = np.eye(2)
        
        # Iterative deepening: ∏(I + λ^i (U - I))
        paradox_operator = identity.copy()
        
        for i in range(self.depth):
            lambda_factor = self.decay ** i
            increment = lambda_factor * (base_unitary - identity)
            paradox_operator = paradox_operator @ (identity + increment)
        
        return paradox_operator
    
    def apply(self, state: np.ndarray) -> np.ndarray:
        """Apply paradox operator to quantum state."""
        return self.operator @ state
    
    def get_matrix(self) -> np.ndarray:
        """Get operator matrix."""
        return self.operator.copy()
    
    def __str__(self) -> str:
        return f"Paradox[∞](depth={self.depth}, decay={self.decay:.3f})"


class QuantumErrorChannel:
    """Quantum error injection via various noise models."""
    
    def __init__(self, error_rate: float, noise_model: NoiseModel):
        self.error_rate = error_rate
        self.noise_model = noise_model
        
    def apply_depolarizing(self, rho: np.ndarray) -> np.ndarray:
        """Apply depolarizing channel."""
        d = rho.shape[0]
        identity = np.eye(d)
        
        return (1 - self.error_rate) * rho + self.error_rate * identity / d
    
    def apply_amplitude_damping(self, rho: np.ndarray) -> np.ndarray:
        """Apply amplitude damping channel."""
        gamma = self.error_rate
        
        # Amplitude damping operators
        E0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]])
        E1 = np.array([[0, np.sqrt(gamma)], [0, 0]])
        
        # Apply Kraus operators
        rho_damped = E0 @ rho @ E0.conj().T + E1 @ rho @ E1.conj().T
        
        return rho_damped
    
    def apply_phase_damping(self, rho: np.ndarray) -> np.ndarray:
        """Apply phase damping channel."""
        gamma = self.error_rate
        
        # Phase damping operators
        E0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]])
        E1 = np.array([[1, 0], [0, 0]])
        
        # Apply Kraus operators
        rho_damped = E0 @ rho @ E0.conj().T + E1 @ rho @ E1.conj().T
        
        return rho_damped
    
    def apply_phase_flip(self, rho: np.ndarray) -> np.ndarray:
        """Apply phase flip channel."""
        p = self.error_rate
        
        # Phase flip operator (Pauli Z)
        Z = np.array([[1, 0], [0, -1]])
        
        return (1 - p) * rho + p * Z @ rho @ Z
    
    def apply_bit_flip(self, rho: np.ndarray) -> np.ndarray:
        """Apply bit flip channel."""
        p = self.error_rate
        
        # Bit flip operator (Pauli X)
        X = np.array([[0, 1], [1, 0]])
        
        return (1 - p) * rho + p * X @ rho @ X
    
    def apply_correlated_noise(self, rho: np.ndarray) -> np.ndarray:
        """Apply correlated noise channel."""
        # Simplified correlated noise model
        p = self.error_rate
        
        # Random phase shift
        phase = np.random.uniform(0, 2 * np.pi)
        phase_op = np.array([[1, 0], [0, np.exp(1j * phase)]])
        
        return (1 - p) * rho + p * phase_op @ rho @ phase_op.conj().T
    
    def apply_error(self, rho: np.ndarray) -> np.ndarray:
        """Apply quantum error based on noise model."""
        if self.noise_model == NoiseModel.DEPOLARIZING:
            return self.apply_depolarizing(rho)
        elif self.noise_model == NoiseModel.AMPLITUDE_DAMPING:
            return self.apply_amplitude_damping(rho)
        elif self.noise_model == NoiseModel.PHASE_DAMPING:
            return self.apply_phase_damping(rho)
        elif self.noise_model == NoiseModel.PHASE_FLIP:
            return self.apply_phase_flip(rho)
        elif self.noise_model == NoiseModel.BIT_FLIP:
            return self.apply_bit_flip(rho)
        elif self.noise_model == NoiseModel.CORRELATED:
            return self.apply_correlated_noise(rho)
        else:
            raise ValueError(f"Unknown noise model: {self.noise_model}")


class CoherenceMetrics:
    """Coherence and entropy metrics for quantum states."""
    
    @staticmethod
    def phase_coherence(rho: np.ndarray) -> float:
        """Compute phase coherence proxy."""
        # Normalized sum of off-diagonal magnitudes
        off_diagonal_sum = np.sum(np.abs(rho - np.diag(np.diag(rho))))
        total_sum = np.sum(np.abs(rho))
        
        if total_sum == 0:
            return 0.0
        
        return off_diagonal_sum / total_sum
    
    @staticmethod
    def purity(rho: np.ndarray) -> float:
        """Compute state purity."""
        return np.trace(rho @ rho).real
    
    @staticmethod
    def von_neumann_entropy(rho: np.ndarray) -> float:
        """Compute von Neumann entropy."""
        eigenvalues = np.linalg.eigvalsh(rho)
        # Remove negative eigenvalues due to numerical errors
        eigenvalues = np.maximum(eigenvalues, 0)
        
        entropy = 0.0
        for eig in eigenvalues:
            if eig > 0:
                entropy -= eig * np.log2(eig)
        
        return entropy
    
    @staticmethod
    def fidelity(rho1: np.ndarray, rho2: np.ndarray) -> float:
        """Compute fidelity between two states."""
        # Use eigendecomposition for matrix square root
        eigenvals, eigenvecs = np.linalg.eigh(rho1)
        eigenvals = np.maximum(eigenvals, 0)  # Ensure non-negative
        sqrt_eigenvals = np.sqrt(eigenvals)
        sqrt_rho1 = eigenvecs @ np.diag(sqrt_eigenvals) @ eigenvecs.T
        
        fidelity_matrix = sqrt_rho1 @ rho2 @ sqrt_rho1
        eigenvalues = np.linalg.eigvalsh(fidelity_matrix)
        eigenvalues = np.maximum(eigenvalues, 0)
        
        return np.sqrt(np.sum(eigenvalues)).real


class QuantumCascadeSimulation:
    """Main quantum cascade simulation."""
    
    def __init__(self, params: QuantumParameters):
        self.params = params
        
        # Initialize operators
        self.mirror1 = MirrorOperator(params.mirror1_angle, "Mirror₁")
        self.mirror2 = MirrorOperator(params.mirror2_angle, "Mirror₂")
        self.paradox = ParadoxOperator(
            params.paradox_depth,
            params.paradox_decay,
            params.paradox_base_angle
        )
        
        # Initialize error channel
        self.error_channel = QuantumErrorChannel(
            params.error_rate,
            params.noise_model
        )
        
        # Initialize metrics
        self.metrics = CoherenceMetrics()
        
        # Simulation results
        self.results = {
            'times': [],
            'coherence_clean': [],
            'coherence_noisy': [],
            'purity_clean': [],
            'purity_noisy': [],
            'entropy_clean': [],
            'entropy_noisy': [],
            'fidelity': []
        }
        
    def scalar_surrogate_H(self, t: float) -> float:
        """Construct scalar surrogate H(t) from cascade terms."""
        # Sinusoidal sum
        sin_term = self.params.cascade_amplitude * np.sin(
            self.params.cascade_frequency * t + self.params.cascade_phase
        )
        
        # Exponential decay
        exp_term = np.exp(-self.params.cascade_decay * t)
        
        # Softplus coupling integral (simplified)
        softplus_term = np.log(1 + np.exp(t))
        
        # Deterministic time term
        time_term = t
        
        # Combine terms
        H_t = sin_term + exp_term + softplus_term + time_term
        
        return H_t
    
    def phase_evolution_operator(self, t: float) -> np.ndarray:
        """Generate phase evolution operator from H(t)."""
        H_t = self.scalar_surrogate_H(t)
        phase = H_t / 2  # Scale for qubit evolution
        
        # Phase evolution: e^(-iθ/2) applied to both basis components
        evolution = np.array([
            [np.exp(-1j * phase), 0],
            [0, np.exp(-1j * phase)]
        ])
        
        return evolution
    
    def simulate_quantum_cascade(self, initial_state: np.ndarray) -> Dict[str, Any]:
        """Simulate quantum cascade evolution."""
        times = np.linspace(
            self.params.time_range[0],
            self.params.time_range[1],
            self.params.time_steps
        )
        
        for t in times:
            # 1. Apply phase evolution
            evolution_op = self.phase_evolution_operator(t)
            state_evolved = evolution_op @ initial_state
            
            # 2. Apply Mirror₁
            state_mirror1 = self.mirror1.apply(state_evolved)
            
            # 3. Apply Mirror₂
            state_mirror2 = self.mirror2.apply(state_mirror1)
            
            # 4. Apply Paradox[∞]
            state_paradox = self.paradox.apply(state_mirror2)
            
            # 5. Compute density matrix
            rho_clean = np.outer(state_paradox, state_paradox.conj())
            
            # 6. Apply quantum error
            rho_noisy = self.error_channel.apply_error(rho_clean)
            
            # 7. Compute metrics
            coherence_clean = self.metrics.phase_coherence(rho_clean)
            coherence_noisy = self.metrics.phase_coherence(rho_noisy)
            
            purity_clean = self.metrics.purity(rho_clean)
            purity_noisy = self.metrics.purity(rho_noisy)
            
            entropy_clean = self.metrics.von_neumann_entropy(rho_clean)
            entropy_noisy = self.metrics.von_neumann_entropy(rho_noisy)
            
            fidelity = self.metrics.fidelity(rho_clean, rho_noisy)
            
            # 8. Store results
            self.results['times'].append(t)
            self.results['coherence_clean'].append(coherence_clean)
            self.results['coherence_noisy'].append(coherence_noisy)
            self.results['purity_clean'].append(purity_clean)
            self.results['purity_noisy'].append(purity_noisy)
            self.results['entropy_clean'].append(entropy_clean)
            self.results['entropy_noisy'].append(entropy_noisy)
            self.results['fidelity'].append(fidelity)
        
        return self.results
    
    def plot_results(self, save_path: Optional[str] = None):
        """Plot simulation results."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Quantum Cascade Simulation Results', fontsize=16)
        
        times = np.array(self.results['times'])
        
        # Coherence plot
        axes[0, 0].plot(times, self.results['coherence_clean'], 
                        label='Clean', linewidth=2, color='blue')
        axes[0, 0].plot(times, self.results['coherence_noisy'], 
                        label='Noisy', linewidth=2, color='red')
        axes[0, 0].axhline(y=self.params.coherence_threshold, 
                           color='gray', linestyle='--', alpha=0.7)
        axes[0, 0].set_xlabel('Time')
        axes[0, 0].set_ylabel('Phase Coherence')
        axes[0, 0].set_title('Phase Coherence vs Time')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Purity plot
        axes[0, 1].plot(times, self.results['purity_clean'], 
                        label='Clean', linewidth=2, color='blue')
        axes[0, 1].plot(times, self.results['purity_noisy'], 
                        label='Noisy', linewidth=2, color='red')
        axes[0, 1].set_xlabel('Time')
        axes[0, 1].set_ylabel('Purity')
        axes[0, 1].set_title('State Purity vs Time')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Entropy plot
        axes[1, 0].plot(times, self.results['entropy_clean'], 
                        label='Clean', linewidth=2, color='blue')
        axes[1, 0].plot(times, self.results['entropy_noisy'], 
                        label='Noisy', linewidth=2, color='red')
        axes[1, 0].set_xlabel('Time')
        axes[1, 0].set_ylabel('Von Neumann Entropy')
        axes[1, 0].set_title('Entropy vs Time')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
        
        # Fidelity plot
        axes[1, 1].plot(times, self.results['fidelity'], 
                        linewidth=2, color='green')
        axes[1, 1].set_xlabel('Time')
        axes[1, 1].set_ylabel('Fidelity')
        axes[1, 1].set_title('Fidelity (Clean vs Noisy)')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        plt.show()
    
    def print_operator_info(self):
        """Print information about quantum operators."""
        print("🔬 Quantum Cascade Simulation Operators")
        print("=" * 50)
        
        print(f"\n📐 {self.mirror1}")
        print(f"Matrix:\n{self.mirror1.get_matrix()}")
        
        print(f"\n📐 {self.mirror2}")
        print(f"Matrix:\n{self.mirror2.get_matrix()}")
        
        print(f"\n🔄 {self.paradox}")
        print(f"Matrix:\n{self.paradox.get_matrix()}")
        
        print(f"\n⚡ Error Channel: {self.error_channel.noise_model.value}")
        print(f"Error Rate: {self.error_channel.error_rate:.3f}")
        
        print(f"\n📊 Simulation Parameters:")
        print(f"   Time Steps: {self.params.time_steps}")
        print(f"   Time Range: {self.params.time_range}")
        print(f"   Cascade Amplitude: {self.params.cascade_amplitude}")
        print(f"   Cascade Frequency: {self.params.cascade_frequency}")
        print(f"   Cascade Decay: {self.params.cascade_decay}")
    
    def get_metrics_summary(self) -> Dict[str, float]:
        """Get summary of simulation metrics."""
        coherence_clean_avg = np.mean(self.results['coherence_clean'])
        coherence_noisy_avg = np.mean(self.results['coherence_noisy'])
        coherence_degradation = coherence_clean_avg - coherence_noisy_avg
        
        purity_clean_avg = np.mean(self.results['purity_clean'])
        purity_noisy_avg = np.mean(self.results['purity_noisy'])
        purity_degradation = purity_clean_avg - purity_noisy_avg
        
        entropy_clean_avg = np.mean(self.results['entropy_clean'])
        entropy_noisy_avg = np.mean(self.results['entropy_noisy'])
        entropy_increase = entropy_noisy_avg - entropy_clean_avg
        
        fidelity_avg = np.mean(self.results['fidelity'])
        
        return {
            'coherence_clean_avg': coherence_clean_avg,
            'coherence_noisy_avg': coherence_noisy_avg,
            'coherence_degradation': coherence_degradation,
            'purity_clean_avg': purity_clean_avg,
            'purity_noisy_avg': purity_noisy_avg,
            'purity_degradation': purity_degradation,
            'entropy_clean_avg': entropy_clean_avg,
            'entropy_noisy_avg': entropy_noisy_avg,
            'entropy_increase': entropy_increase,
            'fidelity_avg': fidelity_avg
        }


def run_quantum_simulation():
    """Run quantum cascade simulation."""
    print("🔬 Quantum Cascade Simulation")
    print("=" * 50)
    
    # Initialize parameters
    params = QuantumParameters(
        mirror1_angle=np.pi / 4,
        mirror2_angle=np.pi / 3,
        paradox_depth=4,
        paradox_decay=0.5,
        paradox_base_angle=np.pi / 6,
        error_rate=0.1,
        noise_model=NoiseModel.DEPOLARIZING,
        time_steps=100,
        time_range=(0.0, 10.0),
        cascade_amplitude=1.0,
        cascade_frequency=2.0,
        cascade_phase=0.0,
        cascade_decay=0.3,
        coherence_threshold=0.5,
        decoherence_rate=0.05
    )
    
    # Initialize simulation
    simulation = QuantumCascadeSimulation(params)
    
    # Print operator information
    simulation.print_operator_info()
    
    # Initial state (|0⟩ + |1⟩)/√2
    initial_state = np.array([1.0, 1.0]) / np.sqrt(2)
    
    print(f"\n🚀 Running simulation...")
    start_time = time.time()
    
    # Run simulation
    results = simulation.simulate_quantum_cascade(initial_state)
    
    end_time = time.time()
    print(f"✅ Simulation completed in {end_time - start_time:.3f} seconds")
    
    # Get metrics summary
    metrics_summary = simulation.get_metrics_summary()
    
    print(f"\n📊 Simulation Results Summary:")
    print(f"   Average Clean Coherence: {metrics_summary['coherence_clean_avg']:.4f}")
    print(f"   Average Noisy Coherence: {metrics_summary['coherence_noisy_avg']:.4f}")
    print(f"   Coherence Degradation: {metrics_summary['coherence_degradation']:.4f}")
    print(f"   Average Clean Purity: {metrics_summary['purity_clean_avg']:.4f}")
    print(f"   Average Noisy Purity: {metrics_summary['purity_noisy_avg']:.4f}")
    print(f"   Purity Degradation: {metrics_summary['purity_degradation']:.4f}")
    print(f"   Average Clean Entropy: {metrics_summary['entropy_clean_avg']:.4f}")
    print(f"   Average Noisy Entropy: {metrics_summary['entropy_noisy_avg']:.4f}")
    print(f"   Entropy Increase: {metrics_summary['entropy_increase']:.4f}")
    print(f"   Average Fidelity: {metrics_summary['fidelity_avg']:.4f}")
    
    # Plot results
    simulation.plot_results()
    
    return simulation, results, metrics_summary


if __name__ == "__main__":
    simulation, results, metrics_summary = run_quantum_simulation() 