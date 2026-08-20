"""
test_qalgo3.py — smoke test for QAlgo-Cryptography-3 circuit.
4-qubit circuit: H(0),H(1),H(2),H(3) -> CX(3,2) -> CX(1,3) -> H(3) -> H(0),H(1) -> CX(2,3) -> RZ(3,theta)
Verified results (from prior exact engine run):
  Z2' = cos(t) X2 X3 + sin(t) X2 Y3
  X2' = cos(t) X1 Z2 X3 + sin(t) X1 Z2 Y3
  etc.
All 8 generators must pass normalization at theta=0.7.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import sympy as sp
from pauli_core import PauliSum, NORMALIZATION_TOL
from gates import apply_H, apply_CX, apply_RZ

theta_sym = sp.Symbol("theta", real=True)
N = 4
subs = {theta_sym: 0.7}

def make_gen(qubit, pauli):
    return PauliSum.single(N, qubit, pauli)

def propagate(ps):
    # H on all 4
    for q in range(N): ps = apply_H(ps, q)
    # CX(3,2), CX(1,3)
    ps = apply_CX(ps, 3, 2)
    ps = apply_CX(ps, 1, 3)
    # H(3), then H(0), H(1)
    ps = apply_H(ps, 3)
    ps = apply_H(ps, 0)
    ps = apply_H(ps, 1)
    # CX(2,3)
    ps = apply_CX(ps, 2, 3)
    # RZ(3, theta)
    ps = apply_RZ(ps, 3, theta_sym)
    return ps

generators = [(q, p) for q in range(N) for p in ("X", "Z")]
all_pass = True
for (q, p) in generators:
    gen = make_gen(q, p)
    out = propagate(gen)
    ok = out.verify_normalization(subs)
    print(f"  {p}{q}' norm={'PASS' if ok else 'FAIL'}  terms={len(out.terms)}  {out.substitute(subs)}")
    if not ok:
        all_pass = False

print()
# Spot-check Z2'
z2 = propagate(make_gen(2, "Z")).substitute(subs)
print(f"Z2' = {z2}")
assert len(z2.terms) == 2, f"Expected 2 terms for Z2', got {len(z2.terms)}"

print()
print("ALL PASS" if all_pass else "SOME FAILED")
sys.exit(0 if all_pass else 1)
