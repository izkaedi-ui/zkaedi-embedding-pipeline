# Zkaedi Prime & Coupled Multiverse — Verified Experimental Report

**Status:** `VERIFIED AGAINST BITWISE AND PORTABLE NUMERICAL REPLAY CONTRACTS`  
**Verification Date:** 2026-07-04  
**Workspace Root:** `h:/_embedding_pipeline`

This document records the results of the dynamic simulations and verification benchmarks executed on **2026-07-04**:
1. The **Zkaedi Prime Solver Gauntlet** (statistical ledger of 9 variants over 60 mazes).
2. The **Coupled Numerical Field Model Simulation** (a synthetic 2D coupled-field model with deterministic SeedSequence replay).
3. The **Interactive Prime Experiment Lab** (visual diagnostics).

---

## 1. Zkaedi Prime Solver Gauntlet Results

The core verification gauntlet was run on 60 BFS-solvable $25 \times 25$ mazes. The cohort of 60 solvable mazes was scanned sequentially starting from seed 0 (scanned up to seed 144 to establish 60 solvable test cases). The optimal path length median is 48 steps. The solver seed for trial $i$ is exactly `7000 + i` (deterministic).

### Exact Pass Predicates & Gate Status
The gauntlet verification checks the following predicates:
- `v2_res["solved"] == n_mazes` (100% solve rate for scarred pathfinder) -> **PASS** (60/60)
- `v2_res["ratio_opt"] <= 2.0` (median ratio of actual/optimal steps $\le 2.0$) -> **PASS** (1.60)
- `neg_res["solved"] <= 2` (negative control recursion-only solve rate $\le 2/60$) -> **PASS** (0/60)
- `v4_res["solved"] == n_mazes` (100% solve rate for momentum pathfinder with eta=0.4) -> **PASS** (60/60)
- `v4_res["ratio_opt"] <= 2.0` (median ratio of actual/optimal steps $\le 2.0$) -> **PASS** (1.50)
- `v4_res0["solved"] == n_mazes` (100% solve rate for momentum pathfinder with eta=0) -> **PASS** (60/60)
- `v4_res0["ratio_opt"] <= 2.0` (median ratio of actual/optimal steps $\le 2.0$) -> **PASS** (1.49)

> [!NOTE]
> The gate predicate checks the **median ratio** of actual/optimal steps over the cohort. While individual trial runs can exceed the 2.0x threshold (as seen in the upper quartile distributions), the median cohort performance conforms to the `<= 2.0x` optimal steps limit.

### Statistical Ledger

*Note: All ratios and mean/std metrics represent the unitless ratio of actual path steps to BFS optimal path steps.*

| Solver Variant | Solved Rate | Median Steps [1] | Ratio (p25-p75) [1] | Mean $\pm$ Std [1] | Median per-trial path/optimal ratio |
|---|---|---|---|---|---|
| **v1 full PRIME (baseline)** | 9/60 | 72.0 | (1.33-1.92) | $13.01 \pm 34.39$ | 1.50x |
| **NEG CONTROL (recursion-only)** | 0/60 | — | (—) | — | — |
| **v2 scar-only (eta=0, eps=0)** | 60/60 | 90.0 | (1.25-2.36) | $2.33 \pm 1.83$ | 1.82x |
| **v2 scar+noise (eta=0, eps=.05)** | 60/60 | 79.0 | (1.26-2.10) | $2.34 \pm 2.45$ | 1.60x |
| **v2 scar+PRIME (eta=.4, eps=.05)** | 60/60 | 83.0 | (1.28-2.50) | $2.83 \pm 2.99$ | 1.63x |
| **v3 Q-Inspired (eta=0, eps=.05)** | 60/60 | 76.0 | (1.29-2.11) | $2.37 \pm 2.99$ | 1.52x |
| **v3 Q-Inspired (eta=.4, eps=.05)** | 60/60 | 81.0 | (1.31-2.22) | $2.59 \pm 3.14$ | 1.61x |
| **v4 Momentum (eta=0, eps=.05)** | 60/60 | 75.0 | (1.27-1.96) | $2.45 \pm 2.71$ | 1.49x |
| **v4 Momentum (eta=.4, eps=.05)** | 60/60 | 72.0 | (1.29-2.12) | $2.73 \pm 4.17$ | 1.50x |

**[1] Statistical Footnote:** For partially solved variants, all statistics (median, percentiles, mean, and standard deviation) are calculated **exclusively over successfully solved trials**. Failed trials (such as 51/60 for v1 and 60/60 for NEG CONTROL) are omitted from the statistical summaries rather than being censored at `max_steps`.

### Paired Comparison Analysis (A vs B)
- **v2 scar+PRIME ($\eta=0.4$) vs v2 scar+noise ($\eta=0$):** Paired (60): Improved: 16, Equal: 13, Worsened: 31.
- **v4 Momentum ($\eta=0.4$) vs v4 Momentum ($\eta=0$):** Paired (60): Improved: 25, Equal: 9, Worsened: 26.
- **v3 Q-Inspired ($\eta=0.4$) vs v3 Q-Inspired ($\eta=0$):** Paired (60): Improved: 19, Equal: 12, Worsened: 29.

> [!IMPORTANT]
> **Defensible Finding:**
> Across these 60-maze experiments, $\eta=0.4$ shows no robust navigation benefit. v2 and v3 worsen under paired comparison; v4 is mixed despite a lower median. The supported conclusion is that $\eta$ should not be enabled for the default pathfinder absent a field-generation objective. Its role is field shaping, not pathfinding.

---

## 2. Coupled Numerical Field Model Simulation

A synthetic 2D numerical coupled-field model simulation containing coupled FHN wave equations, complex Ginzburg-Landau (CGL) vortices, dynamic potential fields, and advecting particles.

### Methodology & Numerical Scheme
- **Mesh & Boundary Conditions:** $120 \times 74$ uniform rectangular grid with spatial step sizes $\Delta x = \Delta y = 1.0$. Periodic boundaries are applied to all fields. Active particles are modeled via $N=1000$ Lagrangian coordinate arrays subject to toroidal boundary wrap-around.
- **Time Integration:** Forward Euler finite-difference scheme with a timestep $\Delta t = 0.05$. Laplacians are computed using a 5-point discrete stencil.
- **Lyapunov Divergence Rate Estimation:** Estimated using dual-trajectory integration in tangent space. To avoid measuring noise-driven divergence, both the primary and shadow systems use the **exact same random noise realization** at each step. An identical shadow system is initialized with a localized perturbation of $\delta = 10^{-4}$ in the $H$ field. At each step, the local divergence is measured, the exponent is accumulated as $\ln(\delta_t / \delta_0)$ normalized to simulated time units (seconds, where $t = step \times \Delta t$), and the shadow trajectory is rescaled back to the $10^{-4}$ sphere along the perturbation vector. Transients are discarded for the first $1,000$ steps ($50$ seconds of simulated time) to allow settling onto the chaotic attractor.

### Master RNG Seed & Streams
- **Master RNG Seeding:** Configured deterministically using a CLI `--seed <seed>` constraint. The root seed spawns three independent pseudorandom streams using `np.random.SeedSequence` to prevent initialization array structures from cross-contaminating step-wise perturbations:
  - `init_rng`: Governs initial particle placement ($px_0, py_0$), Gaussian potential well properties, and Initial CGL components.
  - `field_noise_rng`: Governs the step-wise spatial Gaussian noise added to the potential field $H$.
  - `diagnostics_rng`: Reserves a dedicated stream for spectral and topological diagnostics.
- **Initial Conditions:**
  - $u_0(x, y) = -1.2$ uniformly across all grid points.
  - $v_0(x, y) = -0.62$ uniformly across all grid points.
  - $A_0(x, y) = A_{r,0} + i A_{i,0}$ where $A_{r,0}, A_{i,0}$ are sampled independently from a zero-mean normal distribution $\mathcal{N}(0, 0.1^2)$ via `init_rng`.
  - $px_0, py_0$ (particle coordinates) are sampled uniformly over $[0, NX) \times [0, NY)$ via `init_rng`.
  - $H_0(x, y)$ is initialized as the sum of 5 gaussian potential wells:
    $$H_0(x, y) = \sum_{k=1}^5 d_k \exp\left(-\frac{(x - cx_k)^2 + (y - cy_k)^2}{2 s_k^2}\right)$$
    where well centers $cx_k, cy_k$ are sampled uniformly over the grid dimensions, widths $s_k \in [5.0, 15.0]$, and depths $d_k \in [-2.0, 2.0]$ via `init_rng`.

### Coupled Field Equations
1. **FitzHugh-Nagumo (FHN) Waves:**
   $$\frac{\partial u}{\partial t} = u - \frac{u^3}{3} - v + D \nabla^2 u + \lambda_1 (1 - |A|^2)$$
   $$\frac{\partial v}{\partial t} = \kappa (u + a - b v)$$
   *Parameters:* $D = 0.9$, $\kappa = 0.08$ (slow recovery parameter, inverse time units $s^{-1}$), $a = 0.7$, $b = 0.8$, $\lambda_1 = 0.2$.

2. **Complex Ginzburg-Landau (CGL) Vortices:**
   $$\frac{\partial A}{\partial t} = A + (1 + i b)\nabla^2 A - |A|^2 (1 + i c) A + \lambda_3 H$$
   *Parameters:* $b = 0.1$, $c = 1.2$, $\lambda_3 = 0.15$, complex amplitude $A = A_r + i A_i$.

3. **Algorithmic Potential Field ($H$):**
   $$H_t = H_{0, \text{dynamic}} + \eta H_{t-1} \sigma(\gamma H_{t-1}) + \epsilon \mathcal{N}(0, 1 + \beta |H_{t-1}|)$$
   *Parameters:* $H_{0, \text{dynamic}} = H_0 - \lambda_2 \rho_{\text{particles}}$, $\eta = 0.4$, $\gamma = 0.6$, $\lambda_2 = 0.1$, $\epsilon = 0.05$, $\beta = 0.1$. $\sigma(x) = (1 + e^{-x})^{-1}$ represents the logistic sigmoid function.

4. **Particle Advection:**
   Advection velocity is driven by the gradients of the wave field $u$:
   $$v_x = \frac{\partial u}{\partial y} \cdot 2.4 - \frac{\partial u}{\partial x} \cdot 0.25$$
   $$v_y = -\frac{\partial u}{\partial x} \cdot 2.4 - \frac{\partial u}{\partial y} \cdot 0.25$$
   Particle density $\rho_{\text{particles}}$ is mapped to the grid using nearest-grid-point (NGP) interpolation (each particle coordinate is rounded to the nearest integer grid cell), followed by a 5-point spatial smoothing stencil (weights: center $4/8$, and the four orthogonal neighbors at $1/8$ each, sum equal to 1.0).

### Defect Counting Criteria
Defects are defined as phase singularities in the CGL field. Winding numbers are calculated for every $2 \times 2$ pixel loop:
$$\mathcal{W} = \frac{1}{2\pi} \oint \nabla \theta \cdot d\mathbf{s}$$
Singularities are registered when the local winding number magnitude is $|\mathcal{W}| \ge 0.5$.

### Simulation Metrics (For Seed 42)
- **Total Steps:** 20,000 completed in **34.76 seconds**.
- **Vortex Decay:** Initial defect count collapsed from **2,564** to **10** by step 2,000; the defect count stabilized between 9 and 10 checkpoints.
- **Coined Discrete Quantum Walk Diagnostic:** A 30-step coined quantum walk (Hadamard coin, phase shifts driven by $\arctan(|\nabla H|)$ gradients) was simulated on the final $H$ field. It mapped the peak probability density at coordinate: **(29, 50)**.
- **Topological Acoustic Features Diagnostic:** STFT-spectrogram projection onto CGL field phase-space embedding matrix (512 dimensions) yields **486** active topological coordinates.

---

## 3. Interactive Prime Experiment Lab Visual Autopsy

- **Interactive Lab FHN variant:** This is a separate parameterization from the coupled-field simulation. In the lab wave equations, the diffusion coupling coefficient is `kappa = 0.40`, which scales the spatial laplacian term in $\frac{\partial u}{\partial t}$. The slow recovery coefficient is `ε_fhn = 0.040` (with units of $s^{-1}$), which dictates the rate of restoration under:
  $$\frac{\partial v}{\partial t} = \epsilon_{fhn} (u + 0.5 - 0.5 v)$$
  These parameters are distinct and not interchangeable.
- **FitzHugh-Nagumo Dynamics:** Under parameters $\kappa=0.40$, $\epsilon_{fhn}=0.040$, the system exhibits a positive finite-time, seed-specific Lyapunov estimate of $+8.98445\text{ s}^{-1}$ over the evaluated window.
  - *Note on Chaos Claim:* Confirming stabilization on a chaotic attractor in a rigorous mathematical sense would require repeated seed runs, much longer integration windows, and estimation of error bars.
- **Negative Control Verification:** Setting $kick=0$ and $\epsilon=0$ forces the agent into localized two-cell oscillation traps, verifying that feedback coupling ($\eta$) alone provides zero escape velocity.

![FitzHugh-Nagumo Chaotic Waves](../../../assets/prime/fhn_simulation_20260704.png)

*Figure 1: Numerical simulation showing FHN spatial wave bifurcation and spiral defect cores.*

![Interactive Session](../../../assets/prime/prime_experiment_suite_20260704.webp)

*Visual Record: Benchmark execution bar chart generation showing median step statistics (A/B Race).*

---

## 4. Replication and Reproducibility Metadata
- **Repository Commit SHA:** `1927a35abae479cfa84cd39d6f92b766a208a7b2`
- **Gauntlet Executable SHA-256:** `63c6c18bd616c7ba881d42829e24a8932ec76d634df2d2088889264f47caa2f5` (run on `H:\agents\solvers\zkaedi_prime.py`)
- **Python Version:** `Python 3.14.3 (amd64, Windows)`
- **Gauntlet Command:** `python H:\agents\solvers\zkaedi_prime.py --gauntlet --csv`
- **Maze Cohort Raw Ledger:** [v4_freeze_packet.csv](./v4_freeze_packet.csv) (SHA-256: `be16f9f68bfb100c67c9593921a9e03be6f6b951c5199d205130e1ea271193ec`)
  - **Canonical Sorted Hash:** `a409a8dd16e50d0dd1dc6da1167ba29d17548d5f5ccc2a0dbaf0adfd6ccba596`
- **Multiverse Results JSON:** [experiment_results.json](./experiment_results.json) (SHA-256: `a287991daa5a0d61a2a9a797e2c3ea5e2183119f64a065391b8379538f70deeb`)
- **Replay Manifest File:** [replay_manifest.json](./replay_manifest.json) (SHA-256: `3c115f96e56220a450d4b03d721d5095c4398067926f8462cdaad726736c8070`)
- **Initial State NPZ:** [initial_state.npz](./initial_state.npz) (SHA-256: `6fab1a8ecce06469142ce1abd00f35fa2a21694e1e89433e65e0db13aaaae334`)
- **Final State NPZ:** [final_state.npz](./final_state.npz) (SHA-256: `d852248039365c00653e54a1d540c41da6ef4f7850bafcf27e073b3d6a1d9215`)
- **Verify Baseline Script:** [verify_baseline.py](../../../scratch/verify_baseline.py) (SHA-256: `a4c4b768b7a61311f5a28aaf4ecd8e004d6cfa942a3bb9b4c3d688fd594311bc`)
- **Execution Command for Coupled-Field Run:** `python h:\_embedding_pipeline\scratch\run_experiment.py --seed 42`
- **Verification Command (CI Regression Gate):** `python h:\_embedding_pipeline\scratch\verify_baseline.py --mode bitwise`
