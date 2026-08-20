"""
test_all_circuits.py
====================
Runs the full generator-set Heisenberg propagation for all four benchmark
circuits with nice angles (multiples of pi/4, pi/8) so closed forms stay
human-readable.  Verifies Hilbert-Schmidt normalization and Hermiticity
for every generator, then writes a JSON results file.

Circuits
--------
  QAlgo-3 : 3 qubits, Clifford-only (angle-free).
  EC-1     : 6 qubits, 18 gates including CCX and 5 controlled rotations.
             Angles: pi/4, pi/4, pi/8, pi/4, pi/8  (all nice).
  EC-2     : 5 qubits, 12 gates. CRZ chain + Toffoli-free.
             Angles: pi/2, pi/4, pi/4, pi/8.
  ML-1     : 4 qubits, 8-gate variational layer.
             Angles: pi/4, pi/4, pi/2, pi/8, pi/4.

Usage
-----
  cd h:\\_embedding_pipeline\\quantum_algebra
  python test_all_circuits.py
"""

from __future__ import annotations
import sys, os, json, time, math, logging

sys.path.insert(0, os.path.dirname(__file__))

import sympy as sp

from pauli_core import PauliSum, PauliTerm, VerificationError
from gates import (
    apply_H, apply_S, apply_X, apply_Y, apply_Z,
    apply_RX, apply_RY, apply_RZ,
    apply_CX, apply_CZ, apply_SWAP,
    apply_CRX, apply_CRY, apply_CRZ,
    apply_CCX,
)

logging.getLogger("gates").setLevel(logging.WARNING)
logging.getLogger("pauli_core").setLevel(logging.WARNING)

NORM_TOL = 1e-9
PI4  = math.pi / 4
PI8  = math.pi / 8
PI2  = math.pi / 2


def make_gen(label: str, n_qubits: int, qubit: int) -> PauliSum:
    paulis = ["I"] * n_qubits
    paulis[qubit] = label
    return PauliSum([PauliTerm(sp.Integer(1), tuple(paulis))], n_qubits)


def run_circuit(ps: PauliSum, ops: list) -> PauliSum:
    for fn, *args in ops:
        ps = fn(ps, *args)
    return ps


def verify_generator(ps_out: PauliSum, gen_name: str) -> dict:
    result = {"generator": gen_name, "n_terms": len(ps_out.terms)}
    try:
        norm = ps_out.verify_normalization()
        result["norm"] = float(norm)
        result["norm_ok"] = abs(norm - 1.0) < NORM_TOL
    except VerificationError as e:
        result["norm"] = None; result["norm_ok"] = False; result["norm_err"] = str(e)
    except Exception as e:
        result["norm"] = None; result["norm_ok"] = False; result["norm_err"] = f"UNEXPECTED: {e}"
    try:
        result["hermitian"] = ps_out.is_hermitian()
    except Exception as e:
        result["hermitian"] = None; result["herm_err"] = str(e)
    result["pass"] = result["norm_ok"] and result.get("hermitian", False)
    return result


def run_benchmark(name: str, n_qubits: int, generators: list, circuit_fn) -> dict:
    t0 = time.perf_counter()
    results = []
    for gen_label, qubit in generators:
        gen_name = f"{gen_label}_{qubit}"
        ps_out = circuit_fn(make_gen(gen_label, n_qubits, qubit))
        r = verify_generator(ps_out, gen_name)
        status = "PASS" if r["pass"] else "FAIL"
        norm_str = f"{r['norm']:.10f}" if r["norm"] is not None else "ERROR"
        print(f"  [{status}]  {gen_name:8s}  norm={norm_str}  "
              f"hermitian={r.get('hermitian')}  terms={r['n_terms']}")
        results.append(r)
    elapsed = time.perf_counter() - t0
    n_pass = sum(1 for r in results if r["pass"])
    n_total = len(results)
    verdict = "ALL PASS" if n_pass == n_total else f"FAILURES: {n_total - n_pass}"
    print(f"  -- {name}: {n_pass}/{n_total}  {verdict}  ({elapsed:.2f}s)\n")
    return {"circuit": name, "n_qubits": n_qubits, "n_generators": n_total,
            "n_pass": n_pass, "elapsed_s": round(elapsed, 3),
            "verdict": verdict, "generators": results}


# -- CIRCUITS ------------------------------------------------------------------

def circuit_qalgo3(ps):
    return run_circuit(ps, [
        (apply_H,  0), (apply_H, 1), (apply_CX, 0, 1),
        (apply_H,  2), (apply_CX, 1, 2), (apply_S, 0),
        (apply_S,  2), (apply_CX, 0, 2), (apply_H, 1),
    ])


def circuit_ec1(ps):
    return run_circuit(ps, [
        (apply_H,   0), (apply_H,   3),
        (apply_CX,  0, 1), (apply_CX, 3, 4),
        (apply_H,   1), (apply_CX,  1, 2),
        (apply_CRZ, 2, 5, PI4),
        (apply_H,   2),
        (apply_CRX, 0, 3, PI4),
        (apply_CZ,  1, 4),
        (apply_CRZ, 4, 5, PI8),
        (apply_H,   5),
        (apply_CCX, 0, 1, 2),
        (apply_CRY, 3, 5, PI4),
        (apply_H,   4),
        (apply_CRX, 1, 5, PI8),
        (apply_CX,  2, 3), (apply_H, 0),
    ])


def circuit_ec2(ps):
    return run_circuit(ps, [
        (apply_H,    0), (apply_CX,   0, 1),
        (apply_CRZ,  0, 2, PI2),
        (apply_H,    2), (apply_CX,   2, 3),
        (apply_CRZ,  1, 4, PI4),
        (apply_CRX,  3, 4, PI4),
        (apply_H,    4),
        (apply_SWAP, 0, 2),
        (apply_CRY,  1, 3, PI8),
        (apply_CX,   0, 4), (apply_H, 1),
    ])


def circuit_ml1(ps):
    return run_circuit(ps, [
        (apply_RY, 0, PI4), (apply_RY, 1, PI4),
        (apply_RY, 2, PI2), (apply_RY, 3, PI8),
        (apply_CX, 0, 1),  (apply_CX, 2, 3),
        (apply_RZ, 1, PI4), (apply_RZ, 3, PI4),
    ])


# -- MAIN ----------------------------------------------------------------------

def main():
    print("=" * 68)
    print("ZKAEDI PRIME  |  Pauli Engine Full Verification")
    print("Nice angles (pi/4, pi/8, pi/2)  --  closed forms stay readable")
    print("=" * 68)
    print()

    all_results = []

    print("Circuit: QAlgo-3  (3 qubits, Clifford, 9 gates)")
    print("-" * 60)
    all_results.append(run_benchmark(
        "QAlgo-3", 3,
        [(p, q) for p in ("X", "Y", "Z") for q in (0, 1, 2)],
        circuit_qalgo3))

    print("Circuit: EC-1  (6 qubits, 18 gates, CCX + 5xCR)")
    print("-" * 60)
    all_results.append(run_benchmark(
        "EC-1", 6,
        [(p, q) for p in ("X", "Z") for q in range(6)],
        circuit_ec1))

    print("Circuit: EC-2  (5 qubits, 12 gates, no Toffoli)")
    print("-" * 60)
    all_results.append(run_benchmark(
        "EC-2", 5,
        [(p, q) for p in ("X", "Z") for q in range(5)],
        circuit_ec2))

    print("Circuit: ML-1  (4 qubits, 8-gate variational layer)")
    print("-" * 60)
    all_results.append(run_benchmark(
        "ML-1", 4,
        [(p, q) for p in ("X", "Y", "Z") for q in range(4)],
        circuit_ml1))

    print("=" * 68)
    print("SUMMARY")
    print("-" * 68)
    total_gen = total_pass = 0
    for r in all_results:
        ok = r["n_pass"] == r["n_generators"]
        icon = "OK" if ok else "!!"
        print(f"  [{icon}]  {r['circuit']:12s}  {r['n_pass']:3d}/{r['n_generators']:3d}"
              f"  {r['elapsed_s']:6.2f}s  {r['verdict']}")
        total_gen  += r["n_generators"]
        total_pass += r["n_pass"]
    print("-" * 68)
    overall = "ALL PASS" if total_pass == total_gen else f"FAILURES ({total_gen-total_pass} failing)"
    print(f"  TOTAL: {total_pass}/{total_gen}  {overall}")
    print("=" * 68)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "verification_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"circuits": all_results, "total_pass": total_pass,
                   "total_generators": total_gen}, f, indent=2, default=str)
    print(f"\nResults -> {out_path}")


if __name__ == "__main__":
    main()
