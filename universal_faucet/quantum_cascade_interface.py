#!/usr/bin/env python3
"""
Universal Faucet - Quantum Cascade Interface
===========================================

Interactive interface for quantum cascade simulation with parameter tuning
and real-time visualization.
"""

import sys
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button, RadioButtons
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass

# Add current directory to path for imports
sys.path.append('.')

from quantum_cascade_simulation import (
    QuantumCascadeSimulation, QuantumParameters, NoiseModel
)


@dataclass
class InterfaceParameters:
    """Interface parameters for real-time tuning."""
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
    
    # Cascade parameters
    cascade_amplitude: float = 1.0
    cascade_frequency: float = 2.0
    cascade_phase: float = 0.0
    cascade_decay: float = 0.3
    
    # Simulation parameters
    time_steps: int = 100
    time_range: tuple = (0.0, 10.0)


class QuantumCascadeInterface:
    """Interactive quantum cascade interface."""
    
    def __init__(self):
        self.params = InterfaceParameters()
        self.simulation = None
        self.fig = None
        self.axes = None
        self.sliders = {}
        self.buttons = {}
        self.radio_buttons = None
        
    def create_interface(self):
        """Create interactive interface."""
        # Create figure with subplots
        self.fig, self.axes = plt.subplots(2, 3, figsize=(18, 12))
        self.fig.suptitle('Quantum Cascade Interactive Simulation', fontsize=16)
        
        # Initialize simulation
        self._update_simulation()
        
        # Create plots
        self._create_plots()
        
        # Create controls
        self._create_controls()
        
        # Initial simulation
        self._run_simulation()
        
        plt.tight_layout()
        plt.show()
        
    def _update_simulation(self):
        """Update simulation with current parameters."""
        quantum_params = QuantumParameters(
            mirror1_angle=self.params.mirror1_angle,
            mirror2_angle=self.params.mirror2_angle,
            paradox_depth=self.params.paradox_depth,
            paradox_decay=self.params.paradox_decay,
            paradox_base_angle=self.params.paradox_base_angle,
            error_rate=self.params.error_rate,
            noise_model=self.params.noise_model,
            time_steps=self.params.time_steps,
            time_range=self.params.time_range,
            cascade_amplitude=self.params.cascade_amplitude,
            cascade_frequency=self.params.cascade_frequency,
            cascade_phase=self.params.cascade_phase,
            cascade_decay=self.params.cascade_decay
        )
        
        self.simulation = QuantumCascadeSimulation(quantum_params)
        
    def _create_plots(self):
        """Create initial plots."""
        # Clear all axes
        for ax in self.axes.flat:
            ax.clear()
        
        # Plot titles
        titles = [
            'Phase Coherence vs Time',
            'State Purity vs Time',
            'Entropy vs Time',
            'Fidelity vs Time',
            'Operator Matrices',
            'Parameter Summary'
        ]
        
        for i, (ax, title) in enumerate(zip(self.axes.flat, titles)):
            ax.set_title(title)
            ax.grid(True, alpha=0.3)
            
            if i < 4:  # Time series plots
                ax.set_xlabel('Time')
                if i == 0:
                    ax.set_ylabel('Phase Coherence')
                elif i == 1:
                    ax.set_ylabel('Purity')
                elif i == 2:
                    ax.set_ylabel('Von Neumann Entropy')
                elif i == 3:
                    ax.set_ylabel('Fidelity')
        
    def _create_controls(self):
        """Create interactive controls."""
        # Adjust layout to make room for controls
        plt.subplots_adjust(bottom=0.3, left=0.1, right=0.9)
        
        # Create control panel
        control_ax = plt.axes([0.1, 0.05, 0.8, 0.2])
        control_ax.axis('off')
        
        # Mirror controls
        self._create_mirror_controls(control_ax)
        
        # Paradox controls
        self._create_paradox_controls(control_ax)
        
        # Error controls
        self._create_error_controls(control_ax)
        
        # Cascade controls
        self._create_cascade_controls(control_ax)
        
        # Action buttons
        self._create_action_buttons(control_ax)
        
    def _create_mirror_controls(self, parent_ax):
        """Create mirror parameter controls."""
        # Mirror 1 angle slider
        ax_mirror1 = plt.axes([0.1, 0.15, 0.15, 0.03])
        self.sliders['mirror1_angle'] = Slider(
            ax_mirror1, 'Mirror₁ Angle', 0, 2*np.pi, 
            valinit=self.params.mirror1_angle
        )
        self.sliders['mirror1_angle'].on_changed(self._on_mirror1_changed)
        
        # Mirror 2 angle slider
        ax_mirror2 = plt.axes([0.3, 0.15, 0.15, 0.03])
        self.sliders['mirror2_angle'] = Slider(
            ax_mirror2, 'Mirror₂ Angle', 0, 2*np.pi, 
            valinit=self.params.mirror2_angle
        )
        self.sliders['mirror2_angle'].on_changed(self._on_mirror2_changed)
        
    def _create_paradox_controls(self, parent_ax):
        """Create paradox parameter controls."""
        # Paradox depth slider
        ax_depth = plt.axes([0.1, 0.11, 0.15, 0.03])
        self.sliders['paradox_depth'] = Slider(
            ax_depth, 'Paradox Depth', 1, 10, 
            valinit=self.params.paradox_depth, valstep=1
        )
        self.sliders['paradox_depth'].on_changed(self._on_paradox_depth_changed)
        
        # Paradox decay slider
        ax_decay = plt.axes([0.3, 0.11, 0.15, 0.03])
        self.sliders['paradox_decay'] = Slider(
            ax_decay, 'Paradox Decay', 0.1, 0.9, 
            valinit=self.params.paradox_decay
        )
        self.sliders['paradox_decay'].on_changed(self._on_paradox_decay_changed)
        
        # Paradox base angle slider
        ax_base = plt.axes([0.5, 0.11, 0.15, 0.03])
        self.sliders['paradox_base_angle'] = Slider(
            ax_base, 'Paradox Base Angle', 0, 2*np.pi, 
            valinit=self.params.paradox_base_angle
        )
        self.sliders['paradox_base_angle'].on_changed(self._on_paradox_base_changed)
        
    def _create_error_controls(self, parent_ax):
        """Create error parameter controls."""
        # Error rate slider
        ax_error = plt.axes([0.1, 0.07, 0.15, 0.03])
        self.sliders['error_rate'] = Slider(
            ax_error, 'Error Rate', 0.0, 0.5, 
            valinit=self.params.error_rate
        )
        self.sliders['error_rate'].on_changed(self._on_error_rate_changed)
        
        # Noise model radio buttons
        ax_radio = plt.axes([0.3, 0.07, 0.3, 0.03])
        self.radio_buttons = RadioButtons(
            ax_radio, 
            [model.value for model in NoiseModel],
            active=0
        )
        self.radio_buttons.on_clicked(self._on_noise_model_changed)
        
    def _create_cascade_controls(self, parent_ax):
        """Create cascade parameter controls."""
        # Cascade amplitude slider
        ax_amp = plt.axes([0.1, 0.03, 0.15, 0.03])
        self.sliders['cascade_amplitude'] = Slider(
            ax_amp, 'Cascade Amplitude', 0.1, 3.0, 
            valinit=self.params.cascade_amplitude
        )
        self.sliders['cascade_amplitude'].on_changed(self._on_cascade_amp_changed)
        
        # Cascade frequency slider
        ax_freq = plt.axes([0.3, 0.03, 0.15, 0.03])
        self.sliders['cascade_frequency'] = Slider(
            ax_freq, 'Cascade Frequency', 0.1, 5.0, 
            valinit=self.params.cascade_frequency
        )
        self.sliders['cascade_frequency'].on_changed(self._on_cascade_freq_changed)
        
        # Cascade decay slider
        ax_decay = plt.axes([0.5, 0.03, 0.15, 0.03])
        self.sliders['cascade_decay'] = Slider(
            ax_decay, 'Cascade Decay', 0.1, 1.0, 
            valinit=self.params.cascade_decay
        )
        self.sliders['cascade_decay'].on_changed(self._on_cascade_decay_changed)
        
    def _create_action_buttons(self, parent_ax):
        """Create action buttons."""
        # Run simulation button
        ax_run = plt.axes([0.7, 0.15, 0.1, 0.03])
        self.buttons['run'] = Button(ax_run, 'Run Simulation')
        self.buttons['run'].on_clicked(self._on_run_clicked)
        
        # Reset button
        ax_reset = plt.axes([0.7, 0.11, 0.1, 0.03])
        self.buttons['reset'] = Button(ax_reset, 'Reset')
        self.buttons['reset'].on_clicked(self._on_reset_clicked)
        
        # Save button
        ax_save = plt.axes([0.7, 0.07, 0.1, 0.03])
        self.buttons['save'] = Button(ax_save, 'Save Plot')
        self.buttons['save'].on_clicked(self._on_save_clicked)
        
        # Info button
        ax_info = plt.axes([0.7, 0.03, 0.1, 0.03])
        self.buttons['info'] = Button(ax_info, 'Info')
        self.buttons['info'].on_clicked(self._on_info_clicked)
        
    def _run_simulation(self):
        """Run simulation and update plots."""
        if self.simulation is None:
            return
            
        # Initial state (|0⟩ + |1⟩)/√2
        initial_state = np.array([1.0, 1.0]) / np.sqrt(2)
        
        # Run simulation
        results = self.simulation.simulate_quantum_cascade(initial_state)
        
        # Update plots
        self._update_plots(results)
        
    def _update_plots(self, results):
        """Update all plots with simulation results."""
        times = np.array(results['times'])
        
        # Clear all axes
        for ax in self.axes.flat:
            ax.clear()
        
        # Coherence plot
        ax = self.axes[0, 0]
        ax.plot(times, results['coherence_clean'], 
                label='Clean', linewidth=2, color='blue')
        ax.plot(times, results['coherence_noisy'], 
                label='Noisy', linewidth=2, color='red')
        ax.axhline(y=0.5, color='gray', linestyle='--', alpha=0.7)
        ax.set_xlabel('Time')
        ax.set_ylabel('Phase Coherence')
        ax.set_title('Phase Coherence vs Time')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Purity plot
        ax = self.axes[0, 1]
        ax.plot(times, results['purity_clean'], 
                label='Clean', linewidth=2, color='blue')
        ax.plot(times, results['purity_noisy'], 
                label='Noisy', linewidth=2, color='red')
        ax.set_xlabel('Time')
        ax.set_ylabel('Purity')
        ax.set_title('State Purity vs Time')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Entropy plot
        ax = self.axes[0, 2]
        ax.plot(times, results['entropy_clean'], 
                label='Clean', linewidth=2, color='blue')
        ax.plot(times, results['entropy_noisy'], 
                label='Noisy', linewidth=2, color='red')
        ax.set_xlabel('Time')
        ax.set_ylabel('Von Neumann Entropy')
        ax.set_title('Entropy vs Time')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Fidelity plot
        ax = self.axes[1, 0]
        ax.plot(times, results['fidelity'], 
                linewidth=2, color='green')
        ax.set_xlabel('Time')
        ax.set_ylabel('Fidelity')
        ax.set_title('Fidelity (Clean vs Noisy)')
        ax.grid(True, alpha=0.3)
        
        # Operator matrices plot
        ax = self.axes[1, 1]
        self._plot_operator_matrices(ax)
        
        # Parameter summary plot
        ax = self.axes[1, 2]
        self._plot_parameter_summary(ax)
        
        # Update display
        self.fig.canvas.draw_idle()
        
    def _plot_operator_matrices(self, ax):
        """Plot operator matrices."""
        ax.clear()
        
        # Get operator matrices
        mirror1_matrix = self.simulation.mirror1.get_matrix()
        mirror2_matrix = self.simulation.mirror2.get_matrix()
        paradox_matrix = self.simulation.paradox.get_matrix()
        
        # Create combined visualization
        matrices = [mirror1_matrix, mirror2_matrix, paradox_matrix]
        names = ['Mirror₁', 'Mirror₂', 'Paradox[∞]']
        
        for i, (matrix, name) in enumerate(zip(matrices, names)):
            ax.text(0.2, 0.8 - i*0.25, f'{name}:', fontsize=10, 
                   transform=ax.transAxes, fontweight='bold')
            ax.text(0.2, 0.7 - i*0.25, f'{matrix[0, 0]:.3f} {matrix[0, 1]:.3f}', 
                   fontsize=8, transform=ax.transAxes)
            ax.text(0.2, 0.65 - i*0.25, f'{matrix[1, 0]:.3f} {matrix[1, 1]:.3f}', 
                   fontsize=8, transform=ax.transAxes)
        
        ax.set_title('Operator Matrices')
        ax.axis('off')
        
    def _plot_parameter_summary(self, ax):
        """Plot parameter summary."""
        ax.clear()
        
        # Get metrics summary
        metrics = self.simulation.get_metrics_summary()
        
        # Display key metrics
        metrics_text = f"""
Coherence Degradation: {metrics['coherence_degradation']:.4f}
Purity Degradation: {metrics['purity_degradation']:.4f}
Entropy Increase: {metrics['entropy_increase']:.4f}
Average Fidelity: {metrics['fidelity_avg']:.4f}

Parameters:
Mirror₁: {self.params.mirror1_angle:.3f}
Mirror₂: {self.params.mirror2_angle:.3f}
Paradox Depth: {self.params.paradox_depth}
Error Rate: {self.params.error_rate:.3f}
Noise: {self.params.noise_model.value}
        """
        
        ax.text(0.05, 0.95, metrics_text, fontsize=9, 
               transform=ax.transAxes, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.8))
        
        ax.set_title('Simulation Summary')
        ax.axis('off')
        
    # Event handlers
    def _on_mirror1_changed(self, val):
        """Handle mirror 1 angle change."""
        self.params.mirror1_angle = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_mirror2_changed(self, val):
        """Handle mirror 2 angle change."""
        self.params.mirror2_angle = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_paradox_depth_changed(self, val):
        """Handle paradox depth change."""
        self.params.paradox_depth = int(val)
        self._update_simulation()
        self._run_simulation()
        
    def _on_paradox_decay_changed(self, val):
        """Handle paradox decay change."""
        self.params.paradox_decay = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_paradox_base_changed(self, val):
        """Handle paradox base angle change."""
        self.params.paradox_base_angle = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_error_rate_changed(self, val):
        """Handle error rate change."""
        self.params.error_rate = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_noise_model_changed(self, label):
        """Handle noise model change."""
        self.params.noise_model = NoiseModel(label)
        self._update_simulation()
        self._run_simulation()
        
    def _on_cascade_amp_changed(self, val):
        """Handle cascade amplitude change."""
        self.params.cascade_amplitude = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_cascade_freq_changed(self, val):
        """Handle cascade frequency change."""
        self.params.cascade_frequency = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_cascade_decay_changed(self, val):
        """Handle cascade decay change."""
        self.params.cascade_decay = val
        self._update_simulation()
        self._run_simulation()
        
    def _on_run_clicked(self, event):
        """Handle run button click."""
        print("🔄 Running simulation...")
        self._run_simulation()
        print("✅ Simulation completed!")
        
    def _on_reset_clicked(self, event):
        """Handle reset button click."""
        print("🔄 Resetting parameters...")
        self.params = InterfaceParameters()
        
        # Update sliders
        for name, slider in self.sliders.items():
            if hasattr(self.params, name):
                slider.set_val(getattr(self.params, name))
        
        # Update radio buttons
        if self.radio_buttons:
            self.radio_buttons.set_active(0)
        
        self._update_simulation()
        self._run_simulation()
        print("✅ Parameters reset!")
        
    def _on_save_clicked(self, event):
        """Handle save button click."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"quantum_cascade_simulation_{timestamp}.png"
        self.fig.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"💾 Plot saved as {filename}")
        
    def _on_info_clicked(self, event):
        """Handle info button click."""
        print("\n🔬 Quantum Cascade Simulation Info")
        print("=" * 50)
        print(f"Mirror₁ Angle: {self.params.mirror1_angle:.3f}")
        print(f"Mirror₂ Angle: {self.params.mirror2_angle:.3f}")
        print(f"Paradox Depth: {self.params.paradox_depth}")
        print(f"Paradox Decay: {self.params.paradox_decay:.3f}")
        print(f"Paradox Base Angle: {self.params.paradox_base_angle:.3f}")
        print(f"Error Rate: {self.params.error_rate:.3f}")
        print(f"Noise Model: {self.params.noise_model.value}")
        print(f"Cascade Amplitude: {self.params.cascade_amplitude:.3f}")
        print(f"Cascade Frequency: {self.params.cascade_frequency:.3f}")
        print(f"Cascade Decay: {self.params.cascade_decay:.3f}")
        
        if self.simulation:
            metrics = self.simulation.get_metrics_summary()
            print(f"\n📊 Simulation Results:")
            print(f"   Coherence Degradation: {metrics['coherence_degradation']:.4f}")
            print(f"   Purity Degradation: {metrics['purity_degradation']:.4f}")
            print(f"   Entropy Increase: {metrics['entropy_increase']:.4f}")
            print(f"   Average Fidelity: {metrics['fidelity_avg']:.4f}")


def run_interactive_interface():
    """Run the interactive quantum cascade interface."""
    print("🎛️ Quantum Cascade Interactive Interface")
    print("=" * 50)
    print("Creating interactive interface...")
    
    interface = QuantumCascadeInterface()
    interface.create_interface()
    
    print("✅ Interface created successfully!")
    print("\n🎮 Usage:")
    print("   - Use sliders to adjust parameters")
    print("   - Click radio buttons to change noise models")
    print("   - Use buttons to run, reset, save, or get info")
    print("   - Plots update automatically when parameters change")


if __name__ == "__main__":
    run_interactive_interface() 