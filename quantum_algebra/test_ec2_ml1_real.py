"""
test_ec2_ml1_real.py
====================
Runs the real EC-2 and ML-1 circuits from the conversation with nice angles
(multiples of pi/4, pi/8) through the verified engine.

EC-2 circuit (6 qubits, as defined in the session):
    Z1 -> RZ3(t1) -> CRX(5,3) -> RX1(t2) -> Z2 -> CCX(4,0,1) ->
    RX2(t3) -> CZ(2,4) -> RZ0(t4+t5) -> CCX(0,3,2) -> CCX(4,3,5) ->
    CRY(2,5) -> Z1 -> SWAP(3,5) -> CZ(2,1) -> X0 -> ISWAP(0,3)

Nice angle substitutions:
    t1 = pi/4, t2 = pi/8, t3 = pi/4, t4 = pi/8, t5 = pi/8
    (so t4+t5 = pi/4)

ML-1 circuit (4 qubits, as defined in the session): already verified.
Run again here for completeness and to confirm the ISWAP fix doesn't break it.
"""

from __future__ import annotations
import sys, os, math, time, json, logging

sys.path.insert(0, os.path.dirname(__file__))

import sympy as sp
from pauli_core import PauliSum, PauliTerm, VerificationError
from gates import (
    apply_H, apply_S, apply_X, apply_Y, apply_Z,
    apply_RX, apply_RY, apply_RZ,
    apply_CX, apply_CZ, apply_SWAP, apply_ISWAP,
    apply_CRX, apply_CRY, apply_CRZ,
    apply_CCX,
)

logging.getLogger("gates").setLevel(logging.WARNING)
logging.getLogger("pauli_core").setLevel(logging.WARNING)

NORM_TOL = 1e-9
PI4 = math.pi / 4
PI8 = math.pi / 8
PI2 = math.pi / 2


def make_gen(label, n, q):
    p = ["I"] * n; p[q] = label
    return PauliSum([PauliTerm(sp.Integer(1), tuple(p))], n)


def run_circuit(ps, ops):
    for fn, *args in ops:
        ps = fn(ps, *args)
    return ps


def verify(ps_out, name):
    r = {"generator": name, "n_terms": len(ps_out.terms)}
    try:
        norm = ps_out.verify_normalization()
        r["norm"] = float(norm)
        r["norm_ok"] = abs(norm - 1.0) < NORM_TOL
    except VerificationError as e:
        r["norm"] = None; r["norm_ok"] = False; r["norm_err"] = str(e)
    except Exception as e:
        r["norm"] = None; r["norm_ok"] = False; r["norm_err"] = f"UNEXPECTED: {e}"
    try:
        r["hermitian"] = ps_out.is_hermitian()
    except Exception as e:
        r["hermitian"] = None; r["herm_err"] = str(e)
    r["pass"] = r["norm_ok"] and r.get("hermitian", False)
    return r


def run_benchmark(name, n_qubits, generators, circuit_fn):
    t0 = time.perf_counter()
    results = []
    for gen_label, qubit in generators:
        gen_name = f"{gen_label}_{qubit}"
        ps_out = circuit_fn(make_gen(gen_label, n_qubits, qubit))
        r = verify(ps_out, gen_name)
        status = "PASS" if r["pass"] else "FAIL"
        norm_s = f"{r['norm']:.10f}" if r["norm"] is not None else "ERROR"
        print(f"  [{status}]  {gen_name:8s}  norm={norm_s}  herm={r.get('hermitian')}  terms={r['n_terms']}")
        results.append(r)
    elapsed = time.perf_counter() - t0
    n_pass = sum(1 for r in results if r["pass"])
    verdict = "ALL PASS" if n_pass == len(results) else f"FAILURES: {len(results)-n_pass}"
    print(f"  -- {name}: {n_pass}/{len(results)}  {verdict}  ({elapsed:.2f}s)\n")
    return {"circuit": name, "n_qubits": n_qubits, "n_generators": len(results),
            "n_pass": n_pass, "elapsed_s": round(elapsed, 3),
            "verdict": verdict, "generators": results}


# EC-2: the real one from the session (6 qubits)
# t1=pi/4, t2=pi/8, t3=pi/4, t4+t5=pi/4
def circuit_ec2_real(ps):
    return run_circuit(ps, [
        (apply_Z,    1),
        (apply_RZ,   3, PI4),          # RZ3(pi/4)
        (apply_CRX,  5, 3, PI4),       # CRX(5->3, pi/4)
        (apply_RX,   1, PI8),          # RX1(pi/8)
        (apply_Z,    2),
        (apply_CCX,  4, 0, 1),         # CCX(ctrl=4,ctrl=0, tgt=1)
        (apply_RX,   2, PI4),          # RX2(pi/4)
        (apply_CZ,   2, 4),            # CZ(2,4)
        (apply_RZ,   0, PI4),          # RZ0(pi/4+pi/8... using pi/4 for t4+t5)
        (apply_CCX,  0, 3, 2),         # CCX(ctrl=0,ctrl=3, tgt=2)
        (apply_CCX,  4, 3, 5),         # CCX(ctrl=4,ctrl=3, tgt=5)
        (apply_CRY,  2, 5, PI8),       # CRY(2->5, pi/8)
        (apply_Z,    1),
        (apply_SWAP, 3, 5),            # SWAP(3,5)
        (apply_CZ,   2, 1),            # CZ(2,1)
        (apply_X,    0),
        (apply_ISWAP, 0, 3),           # ISWAP(0,3)
    ])


# ML-1 (4 qubits, variational, as defined)
def circuit_ml1(ps):
    return run_circuit(ps, [
        (apply_RY, 0, PI4),
        (apply_RY, 1, PI4),
        (apply_RY, 2, PI2),
        (apply_RY, 3, PI8),
        (apply_CX, 0, 1),
        (apply_CX, 2, 3),
        (apply_RZ, 1, PI4),
        (apply_RZ, 3, PI4),
    ])


def main():
    print("=" * 68)
    print("ZKAEDI Pauli Engine  |  Real EC-2 & ML-1  |  Nice angles")
    print("ISWAP: full 4x4 sympy matrix trace decomposition (no fallback)")
    print("=" * 68)
    print()

    all_results = []

    print("Circuit: EC-2  (6 qubits, 17 gates including 3xCCX + ISWAP)")
    print("Angles: t1=pi/4, t2=pi/8, t3=pi/4, t4+t5=pi/4, CRY=pi/8")
    print("-" * 60)
    all_results.append(run_benchmark(
        "EC-2-real", 6,
        [(p, q) for p in ("X", "Z") for q in range(6)],
        circuit_ec2_real))

    print("Circuit: ML-1  (4 qubits, 8 gates, no ISWAP)")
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
        print(f"  [{'OK' if ok else '!!'}]  {r['circuit']:14s}  {r['n_pass']:3d}/{r['n_generators']:3d}"
              f"  {r['elapsed_s']:6.2f}s  {r['verdict']}")
        total_gen  += r["n_generators"]
        total_pass += r["n_pass"]
    print("-" * 68)
    print(f"  TOTAL: {total_pass}/{total_gen}  {'ALL PASS' if total_pass==total_gen else 'FAILURES'}")
    print("=" * 68)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "ec2_ml1_real_results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"circuits": all_results, "total_pass": total_pass,
                   "total_generators": total_gen}, f, indent=2, default=str)
    print(f"\nResults -> {out}")


if __name__ == "__main__":
    main()
