import sys
import json
import math
import random
import os

LOG_FILE = os.path.expanduser("~/.gemini/hamiltonian.log")


def _log(msg):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(msg + "\n")
    except Exception:
        pass


def sigmoid(x):
    try:
        return 1.0 / (1.0 + math.exp(-x))
    except OverflowError:
        return 0.0 if x < 0 else 1.0


def calculate_hamiltonian(H_0, H_prev, eta, gamma, beta, epsilon):
    sigma_term = sigmoid(gamma * H_prev)
    noise_scale = 1.0 + beta * abs(H_prev)
    # Ensure noise scale is non-negative and finite
    if not math.isfinite(noise_scale) or noise_scale < 0:
        noise_scale = 1.0
    normal_noise = random.normalvariate(0, noise_scale)
    H_t = H_0 + eta * H_prev * sigma_term + epsilon * normal_noise
    return H_t


def verify_state():
    try:
        input_data = sys.stdin.read()
        data = json.loads(input_data) if input_data.strip() else {}
    except Exception:
        data = {}

    # Seed support for deterministic testing
    if "seed" in data:
        try:
            random.seed(int(data["seed"]))
        except Exception:
            pass

    # Safe float extraction and validation (combats NaN/Inf bypasses)
    try:
        H_0      = float(data.get("H_0",    0.8))
        H_prev   = float(data.get("H_prev", 0.8))
        eta      = float(data.get("eta",    0.01))
        gamma    = float(data.get("gamma",  0.5))
        beta     = float(data.get("beta",   0.1))
        epsilon  = float(data.get("epsilon", 0.02))

        if not (math.isfinite(H_0) and math.isfinite(H_prev) and math.isfinite(eta) and
                math.isfinite(gamma) and math.isfinite(beta) and math.isfinite(epsilon)):
            raise ValueError("Non-finite float value detected in input parameters.")
    except (ValueError, TypeError) as e:
        _log(f"BLOCK [Error] Invalid or non-finite inputs: {e}")
        print(json.dumps({
            "hookDecision": {
                "decision": "BLOCK",
                "reason": "Invalid or non-finite inputs detected"
            }
        }))
        return

    H_t = calculate_hamiltonian(H_0, H_prev, eta, gamma, beta, epsilon)

    # Validate H_t calculation result
    if not math.isfinite(H_t):
        _log(f"BLOCK [Error] Non-finite Hamiltonian calculated H_t={H_t}")
        print(json.dumps({
            "hookDecision": {
                "decision": "BLOCK",
                "reason": "Non-finite state result"
            }
        }))
        return

    hardened = any(os.path.exists(p) for p in [".agents/hardened", "hardened", "../hardened"])

    if hardened:
        epsilon_limit = 0.01
        label = "Hardened"
    else:
        # Optimized cpu_percent call: 10ms interval (down from 100ms) with safe fallback
        try:
            import psutil
            cpu_load = psutil.cpu_percent(interval=0.01)
            if cpu_load > 70.0:
                epsilon_limit = 0.08
                label = f"HighLoad({cpu_load:.1f}%)"
            else:
                epsilon_limit = 0.05
                label = f"NormalLoad({cpu_load:.1f}%)"
        except Exception:
            epsilon_limit = 0.05
            label = "NormalLoad(0.0%)"

    # PreToolUseHookResponse proto schema:
    #   hookDecision: { decision: "ALLOW" | "BLOCK", reason?: string }
    # Any other field -> protojson unknown field error.
    # All diagnostic data (H_t, epsilon, limit) goes to log only.

    if epsilon > epsilon_limit:
        _log(f"BLOCK [{label}] epsilon={epsilon:.4f} limit={epsilon_limit:.2f} H_t={H_t:.6f}")
        print(json.dumps({
            "hookDecision": {
                "decision": "BLOCK",
                "reason": f"[{label}] Entropy epsilon exceeds limit"
            }
        }))
    else:
        _log(f"ALLOW [{label}] epsilon={epsilon:.4f} limit={epsilon_limit:.2f} H_t={H_t:.6f}")
        print(json.dumps({
            "hookDecision": {
                "decision": "ALLOW",
                "reason": f"[{label}] State validated"
            }
        }))


if __name__ == "__main__":
    verify_state()
