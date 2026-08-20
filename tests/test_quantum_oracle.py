"""
tests/test_quantum_oracle.py
============================
Pytest-integrated, fully independent oracle verification harness for quantum_algebra.
Exercises symbolic engine propagation against exact 2^N matrix representations.

Includes:
  1. Circuit sweeps with randomized angle assignments and random multi-qubit Pauli generator strings.
  2. Single-gate fuzz sweeps covering all 16/64 joint Pauli inputs, specifically exercising Toffoli off-diagonal control paths and controlled rotations.
"""

import pytest
import numpy as np
import itertools
import math
import random
from functools import reduce

import sys
import os

# Add package root to sys.path for importing gates and pauli_core
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "quantum_algebra"))

import sympy as sp
from quantum_algebra.pauli_core import PauliSum, PauliTerm
import quantum_algebra.gates as G

# Unitary representations
I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = (X + Z) / math.sqrt(2)
S = np.array([[1, 0], [0, 1j]], dtype=complex)
P0 = np.array([[1, 0], [0, 0]], dtype=complex)
P1 = np.array([[0, 0], [0, 1]], dtype=complex)

RX = lambda t: math.cos(t/2)*I2 - 1j*math.sin(t/2)*X
RY = lambda t: math.cos(t/2)*I2 - 1j*math.sin(t/2)*Y
RZ = lambda t: math.cos(t/2)*I2 - 1j*math.sin(t/2)*Z

def embed(n, wires, M):
    k = len(wires)
    big = np.kron(M, np.eye(2**(n-k), dtype=complex)) if n > k else M.astype(complex)
    order = list(wires) + [q for q in range(n) if q not in wires]
    pos = {a: p for p, a in enumerate(order)}
    src = [pos[d] for d in range(n)]
    T = big.reshape((2,)*(2*n))
    return np.transpose(T, src + [n+s for s in src]).reshape(2**n, 2**n)

cx = lambda n, c, t: embed(n, [c], P0) + embed(n, [c, t], np.kron(P1, X))
cz = lambda n, c, t: embed(n, [c], P0) + embed(n, [c, t], np.kron(P1, Z))
swap = lambda n, a, b: 0.5 * (embed(n, [a], I2) + embed(n, [a, b], np.kron(X, X)) + embed(n, [a, b], np.kron(Y, Y)) + embed(n, [a, b], np.kron(Z, Z)))
iswap = lambda n, a, b: embed(n, [a, b], np.array([[1, 0, 0, 0], [0, 0, 1j, 0], [0, 1j, 0, 0], [0, 0, 0, 1]], dtype=complex))

def ccx(n, c1, c2, t):
    M = np.eye(8, dtype=complex)
    M[6, 6] = 0; M[6, 7] = 1
    M[7, 7] = 0; M[7, 6] = 1
    return embed(n, [c1, c2, t], M)

def cru(n, c, t, U):
    M = np.zeros((4, 4), dtype=complex)
    M[0, 0] = M[1, 1] = 1
    M[2, 2], M[2, 3], M[3, 2], M[3, 3] = U[0, 0], U[0, 1], U[1, 0], U[1, 1]
    return embed(n, [c, t], M)

def build_U(n, circ, angles_dict):
    U = np.eye(2**n, dtype=complex)
    tbl = {
        "H": lambda w, t: embed(n, [w[0]], H),
        "S": lambda w, t: embed(n, [w[0]], S),
        "X": lambda w, t: embed(n, [w[0]], X),
        "Y": lambda w, t: embed(n, [w[0]], Y),
        "Z": lambda w, t: embed(n, [w[0]], Z),
        "RX": lambda w, t: embed(n, [w[0]], RX(angles_dict.get(t, t))),
        "RY": lambda w, t: embed(n, [w[0]], RY(angles_dict.get(t, t))),
        "RZ": lambda w, t: embed(n, [w[0]], RZ(angles_dict.get(t, t))),
        "CX": lambda w, t: cx(n, w[0], w[1]),
        "CZ": lambda w, t: cz(n, w[0], w[1]),
        "SWAP": lambda w, t: swap(n, w[0], w[1]),
        "ISWAP": lambda w, t: iswap(n, w[0], w[1]),
        "CCX": lambda w, t: ccx(n, w[0], w[1], w[2]),
        "CRX": lambda w, t: cru(n, w[0], w[1], RX(angles_dict.get(t, t))),
        "CRY": lambda w, t: cru(n, w[0], w[1], RY(angles_dict.get(t, t))),
        "CRZ": lambda w, t: cru(n, w[0], w[1], RZ(angles_dict.get(t, t)))
    }
    for name, w, th in circ:
        U = tbl[name](w, th) @ U
    return U

_PB = {"I": I2, "X": X, "Y": Y, "Z": Z}
pauli_mat = lambda n, s: reduce(np.kron, [_PB[c] for c in s])

def decompose(n, M, tol=1e-9):
    out = {}
    for c in itertools.product("IXYZ", repeat=n):
        s = "".join(c)
        v = np.trace(pauli_mat(n, s).conj().T @ M) / (2**n)
        if abs(v) > tol:
            out[s] = v
    return out

def engine_image(n, circ, gen, angles_dict):
    ps = PauliSum([PauliTerm(1, tuple(gen))], n)
    for name, w, th in circ:
        fn = G.GATE_DISPATCH[name]
        angle = angles_dict.get(th, th)
        if name in ("H", "S", "X", "Y", "Z"):
            ps = fn(ps, w[0])
        elif name in ("RX", "RY", "RZ"):
            ps = fn(ps, w[0], angle)
        elif name in ("CX", "CZ", "SWAP", "ISWAP"):
            ps = fn(ps, w[0], w[1])
        elif name == "CCX":
            ps = fn(ps, w[0], w[1], w[2])
        else:
            ps = fn(ps, w[0], w[1], angle)
            
    # Decompose PauliSum to dict of floats
    d = {}
    for t in ps.terms:
        coeff_val = complex(sp.N(t.coeff.subs(angles_dict) if hasattr(t.coeff, 'subs') else t.coeff))
        label = "".join(t.paulis)
        d[label] = d.get(label, 0) + coeff_val
    return {k: v for k, v in d.items() if abs(v) > 1e-9}

def diff(a, b, tol=1e-6):
    ks = set(a) | set(b)
    return [(k, a.get(k, 0), b.get(k, 0)) for k in ks if abs(a.get(k, 0) - b.get(k, 0)) > tol]

CIRCUITS = {
    "QAlgo-3": (4, [
        ("H", [0], None), ("H", [1], None), ("H", [2], None), ("H", [3], None),
        ("CX", [3, 2], None), ("CX", [1, 3], None), ("H", [3], None),
        ("H", [0], None), ("H", [1], None), ("CX", [2, 3], None), ("RZ", [3], "theta")
    ]),
    "EC-1": (6, [
        ("H", [0], None), ("H", [3], None), ("CX", [0, 1], None), ("CX", [3, 4], None),
        ("H", [1], None), ("CX", [1, 2], None), ("CRZ", [2, 5], "alpha"), ("H", [2], None),
        ("CRX", [0, 3], "alpha"), ("CZ", [1, 4], None), ("CRZ", [4, 5], "beta"), ("H", [5], None),
        ("CCX", [0, 1, 2], None), ("CRY", [3, 5], "alpha"), ("H", [4], None),
        ("CRX", [1, 5], "beta"), ("CX", [2, 3], None), ("H", [0], None)
    ]),
    "EC-2": (5, [
        ("H", [0], None), ("CX", [0, 1], None), ("CRZ", [0, 2], "gamma"), ("H", [2], None),
        ("CX", [2, 3], None), ("CRZ", [1, 4], "alpha"), ("CRX", [3, 4], "alpha"), ("H", [4], None),
        ("SWAP", [0, 2], None), ("CRY", [1, 3], "beta"), ("CX", [0, 4], None), ("H", [1], None)
    ]),
    "EC-2-Real": (6, [
        ("Z", [1], None), ("RZ", [3], "alpha"), ("CRX", [5, 3], "alpha"), ("RX", [1], "beta"),
        ("Z", [2], None), ("CCX", [4, 0, 1], None), ("RX", [2], "alpha"), ("CZ", [2, 4], None),
        ("RZ", [0], "alpha"), ("CCX", [0, 3, 2], None), ("CCX", [4, 3, 5], None),
        ("CRY", [2, 5], "beta"), ("Z", [1], None), ("SWAP", [3, 5], None), ("CZ", [2, 1], None),
        ("X", [0], None), ("ISWAP", [0, 3], None)
    ]),
    "ML-1": (4, [
        ("RY", [0], "alpha"), ("RY", [1], "alpha"), ("RY", [2], "gamma"), ("RY", [3], "beta"),
        ("CX", [0, 1], None), ("CX", [2, 3], None), ("RZ", [1], "alpha"), ("RZ", [3], "alpha")
    ]),
}

def test_circuit_oracle_sweeps():
    """
    Independent verification of circuits with randomized angles and random Pauli input strings.
    """
    random.seed(42)
    np.random.seed(42)
    
    # 5 runs per circuit, each with distinct randomized angles and generator strings
    for run_idx in range(5):
        # Generate random angle values
        angles_dict = {
            "theta": random.uniform(0.1, 2.5),
            "alpha": random.uniform(0.1, 2.5),
            "beta": random.uniform(0.1, 2.5),
            "gamma": random.uniform(0.1, 2.5),
        }
        
        for name, (n, circ) in CIRCUITS.items():
            U = build_U(n, circ, angles_dict)
            
            # Select 3 random generators per circuit per run
            for _ in range(3):
                gen_labels = [random.choice(["I", "X", "Y", "Z"]) for _ in range(n)]
                # Ensure it's not all identity
                if all(g == "I" for g in gen_labels):
                    gen_labels[0] = "X"
                gen_str = "".join(gen_labels)
                
                # Independent unitary result
                uni_res = decompose(n, U @ pauli_mat(n, gen_str) @ U.conj().T)
                
                # Engine result
                eng_res = engine_image(n, circ, gen_labels, angles_dict)
                
                mismatches = diff(uni_res, eng_res)
                assert not mismatches, f"Mismatch in {name} run {run_idx} on generator {gen_str}: {mismatches}"

def test_single_gate_fuzz():
    """
    Exhaustive single-gate fuzz testing over every joint Pauli input configuration.
    """
    np.random.seed(123)
    th = 0.8719
    
    # Fuzz helper
    def assert_fuzz_match(n, Umat, fn, args, k):
        for combo in itertools.product("IXYZ", repeat=k):
            gen = "".join(combo)
            uni_res = decompose(n, Umat @ pauli_mat(n, gen) @ Umat.conj().T)
            
            ps = PauliSum([PauliTerm(1, tuple(gen))], n)
            ps_out = fn(ps, *args)
            
            # Decompose algebraic sum to dict
            eng_res = {}
            for t in ps_out.terms:
                val = complex(sp.N(t.coeff))
                label = "".join(t.paulis)
                eng_res[label] = eng_res.get(label, 0) + val
            eng_res = {k: v for k, v in eng_res.items() if abs(v) > 1e-9}
            
            mismatches = diff(uni_res, eng_res)
            assert not mismatches, f"Single-gate mismatch on gate {fn.__name__} for generator {gen}: {mismatches}"

    # Fuzz Toffoli (CCX) on 3 and 4 qubits (covers control logic and projector branches)
    assert_fuzz_match(3, ccx(3, 0, 1, 2), G.apply_CCX, (0, 1, 2), 3)
    assert_fuzz_match(4, ccx(4, 3, 1, 2), G.apply_CCX, (3, 1, 2), 4)
    
    # Fuzz Controlled Rotations
    assert_fuzz_match(2, cru(2, 0, 1, RZ(th)), G.apply_CRZ, (0, 1, th), 2)
    assert_fuzz_match(2, cru(2, 0, 1, RX(th)), G.apply_CRX, (0, 1, th), 2)
    assert_fuzz_match(2, cru(2, 0, 1, RY(th)), G.apply_CRY, (0, 1, th), 2)
    
    # Fuzz standard 2-qubit gates
    two_qubit_gates = [
        (G.apply_CX, cx(2, 0, 1)),
        (G.apply_CZ, cz(2, 0, 1)),
        (G.apply_SWAP, swap(2, 0, 1)),
        (G.apply_ISWAP, iswap(2, 0, 1))
    ]
    for f, U in two_qubit_gates:
        assert_fuzz_match(2, U, f, (0, 1), 2)
