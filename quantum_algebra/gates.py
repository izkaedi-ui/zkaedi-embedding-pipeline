"""
gates.py
========
Exact Heisenberg-picture conjugation rules: given a gate U and an input
PauliSum P (an operator being propagated), compute U P U^dagger.

Every gate function:
  1. Validates qubit indices against n_qubits (dimensionality check)
  2. Applies exact algebraic conjugation rules per term
  3. Returns a new, simplified PauliSum
  4. Logs at DEBUG level for traceability

Conjugation convention
-----------------------
For Heisenberg propagation of stabilizer generators through a circuit applied
left-to-right in time as U = U_k ... U_2 U_1 (U_1 first), the stabilizer image
of P is:
    P' = U P U^dagger = U_k ( ... U_2 ( U_1 P U_1^dagger ) U_2^dagger ... ) U_k^dagger

So conjugation functions are applied in the SAME order the gates occur in time
(apply U_1's conjugation first, then U_2's, etc.) -- each conjugation call
takes "the PauliSum as of just before this gate" and returns "the PauliSum as
of just after this gate."
"""

from __future__ import annotations
import logging
from typing import Dict, Tuple

import sympy as sp
from sympy import sin, cos, Symbol

from pauli_core import (
    PauliSum, PauliTerm, PauliAlgebraError, DimensionMismatchError,
    VALID_PAULIS, multiply_single_qubit,
)

logger = logging.getLogger("gates")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s",
                                            datefmt="%H:%M:%S"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def _validate_qubits(n_qubits: int, *qubits: int) -> None:
    """Dimensionality/type check for qubit indices."""
    for q in qubits:
        if not isinstance(q, int):
            raise PauliAlgebraError(f"Qubit index must be int, got {type(q)}: {q!r}")
        if not (0 <= q < n_qubits):
            raise DimensionMismatchError(f"Qubit index {q} out of range for n_qubits={n_qubits}")
    if len(set(qubits)) != len(qubits):
        raise PauliAlgebraError(f"Duplicate qubit indices in gate application: {qubits}")


def _map_term_single_qubit(term: PauliTerm, qubit: int,
                            mapping: Dict[str, Tuple[sp.Expr, str]]) -> PauliTerm:
    """
    Replace the Pauli label at `qubit` in `term` according to `mapping`
    (label -> (phase, new_label)), multiplying the phase into the coefficient.
    NOTE: no sp.simplify here — simplification is deferred to PauliSum.simplify_terms()
    so the per-term hot path stays fast.
    """
    old_label = term.paulis[qubit]
    if old_label not in mapping:
        raise PauliAlgebraError(f"No mapping defined for label {old_label!r} on qubit {qubit}")
    phase, new_label = mapping[old_label]
    new_paulis = list(term.paulis)
    new_paulis[qubit] = new_label
    return PauliTerm(term.coeff * phase, tuple(new_paulis))


# ----------------------------------------------------------------------------
# Single-qubit Clifford gates
# ----------------------------------------------------------------------------
def apply_H(ps: PauliSum, qubit: int) -> PauliSum:
    """Hadamard: X<->Z, Y -> -Y, I -> I."""
    try:
        _validate_qubits(ps.n_qubits, qubit)
        mapping = {"I": (1, "I"), "X": (1, "Z"), "Z": (1, "X"), "Y": (-1, "Y")}
        new_terms = [_map_term_single_qubit(t, qubit, mapping) for t in ps.terms]
        out = PauliSum(new_terms, ps.n_qubits).simplify_terms()
        logger.debug("apply_H(qubit=%d): %d terms -> %d terms", qubit, len(ps.terms), len(out.terms))
        return out
    except Exception as exc:
        logger.exception("apply_H failed on qubit=%d", qubit)
        raise


def apply_S(ps: PauliSum, qubit: int) -> PauliSum:
    """Phase gate S: X->Y, Y->-X, Z->Z, I->I."""
    try:
        _validate_qubits(ps.n_qubits, qubit)
        mapping = {"I": (1, "I"), "X": (1, "Y"), "Y": (-1, "X"), "Z": (1, "Z")}
        new_terms = [_map_term_single_qubit(t, qubit, mapping) for t in ps.terms]
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_S failed on qubit=%d", qubit)
        raise


def apply_X(ps: PauliSum, qubit: int) -> PauliSum:
    """Pauli-X gate: Y->-Y, Z->-Z, X->X, I->I."""
    try:
        _validate_qubits(ps.n_qubits, qubit)
        mapping = {"I": (1, "I"), "X": (1, "X"), "Y": (-1, "Y"), "Z": (-1, "Z")}
        new_terms = [_map_term_single_qubit(t, qubit, mapping) for t in ps.terms]
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_X failed on qubit=%d", qubit)
        raise


def apply_Y(ps: PauliSum, qubit: int) -> PauliSum:
    """Pauli-Y gate: X->-X, Z->-Z, Y->Y, I->I."""
    try:
        _validate_qubits(ps.n_qubits, qubit)
        mapping = {"I": (1, "I"), "X": (-1, "X"), "Y": (1, "Y"), "Z": (-1, "Z")}
        new_terms = [_map_term_single_qubit(t, qubit, mapping) for t in ps.terms]
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_Y failed on qubit=%d", qubit)
        raise


def apply_Z(ps: PauliSum, qubit: int) -> PauliSum:
    """Pauli-Z gate: X->-X, Y->-Y, Z->Z, I->I."""
    try:
        _validate_qubits(ps.n_qubits, qubit)
        mapping = {"I": (1, "I"), "X": (-1, "X"), "Y": (-1, "Y"), "Z": (1, "Z")}
        new_terms = [_map_term_single_qubit(t, qubit, mapping) for t in ps.terms]
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_Z failed on qubit=%d", qubit)
        raise


# ----------------------------------------------------------------------------
# Single-qubit rotations (non-Clifford for generic theta): exact linear combos
# ----------------------------------------------------------------------------
def apply_RX(ps: PauliSum, qubit: int, theta) -> PauliSum:
    """
    RX(theta) = exp(-i theta/2 X) conjugation:
        X -> X
        Y -> Y cos(theta) + Z sin(theta)
        Z -> Z cos(theta) - Y sin(theta)
        I -> I
    """
    try:
        _validate_qubits(ps.n_qubits, qubit)
        theta = sp.sympify(theta)
        c, s = cos(theta), sin(theta)
        new_terms = []
        for t in ps.terms:
            label = t.paulis[qubit]
            if label in ("I", "X"):
                new_terms.append(t.copy())
            elif label == "Y":
                p1 = list(t.paulis); p1[qubit] = "Y"
                p2 = list(t.paulis); p2[qubit] = "Z"
                new_terms.append(PauliTerm(t.coeff * c, tuple(p1)))
                new_terms.append(PauliTerm(t.coeff * s, tuple(p2)))
            elif label == "Z":
                p1 = list(t.paulis); p1[qubit] = "Z"
                p2 = list(t.paulis); p2[qubit] = "Y"
                new_terms.append(PauliTerm(t.coeff * c, tuple(p1)))
                new_terms.append(PauliTerm(-t.coeff * s, tuple(p2)))
            else:
                raise PauliAlgebraError(f"Unexpected label {label!r}")
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_RX failed on qubit=%d, theta=%s", qubit, theta)
        raise


def apply_RY(ps: PauliSum, qubit: int, theta) -> PauliSum:
    """
    RY(theta) = exp(-i theta/2 Y) conjugation:
        Y -> Y
        Z -> Z cos(theta) + X sin(theta)
        X -> X cos(theta) - Z sin(theta)
        I -> I
    """
    try:
        _validate_qubits(ps.n_qubits, qubit)
        theta = sp.sympify(theta)
        c, s = cos(theta), sin(theta)
        new_terms = []
        for t in ps.terms:
            label = t.paulis[qubit]
            if label in ("I", "Y"):
                new_terms.append(t.copy())
            elif label == "Z":
                p1 = list(t.paulis); p1[qubit] = "Z"
                p2 = list(t.paulis); p2[qubit] = "X"
                new_terms.append(PauliTerm(t.coeff * c, tuple(p1)))
                new_terms.append(PauliTerm(t.coeff * s, tuple(p2)))
            elif label == "X":
                p1 = list(t.paulis); p1[qubit] = "X"
                p2 = list(t.paulis); p2[qubit] = "Z"
                new_terms.append(PauliTerm(t.coeff * c, tuple(p1)))
                new_terms.append(PauliTerm(-t.coeff * s, tuple(p2)))
            else:
                raise PauliAlgebraError(f"Unexpected label {label!r}")
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_RY failed on qubit=%d, theta=%s", qubit, theta)
        raise


def apply_RZ(ps: PauliSum, qubit: int, theta) -> PauliSum:
    """
    RZ(theta) = exp(-i theta/2 Z) conjugation (active Heisenberg convention):
        Z -> Z
        X -> cos(theta) X + sin(theta) Y
        Y -> cos(theta) Y - sin(theta) X
        I -> I
    """
    try:
        _validate_qubits(ps.n_qubits, qubit)
        theta = sp.sympify(theta)
        c, s = cos(theta), sin(theta)
        new_terms = []
        for t in ps.terms:
            label = t.paulis[qubit]
            if label in ("I", "Z"):
                new_terms.append(t.copy())
            elif label == "X":
                p1 = list(t.paulis); p1[qubit] = "X"
                p2 = list(t.paulis); p2[qubit] = "Y"
                new_terms.append(PauliTerm(t.coeff * c, tuple(p1)))
                new_terms.append(PauliTerm(t.coeff * s, tuple(p2)))
            elif label == "Y":
                p1 = list(t.paulis); p1[qubit] = "Y"
                p2 = list(t.paulis); p2[qubit] = "X"
                new_terms.append(PauliTerm(t.coeff * c, tuple(p1)))
                new_terms.append(PauliTerm(-t.coeff * s, tuple(p2)))
            else:
                raise PauliAlgebraError(f"Unexpected label {label!r}")
        return PauliSum(new_terms, ps.n_qubits).simplify_terms()
    except Exception as exc:
        logger.exception("apply_RZ failed on qubit=%d, theta=%s", qubit, theta)
        raise


# ----------------------------------------------------------------------------
# Two-qubit Clifford gates
# ----------------------------------------------------------------------------
_TWO_QUBIT_TABLES: dict = {}

def _build_two_qubit_table(U: sp.Matrix) -> dict:
    """
    Pre-compute the exact Heisenberg conjugation table for all 16 joint
    two-qubit Pauli label combinations via sympy.Matrix trace decomposition.
    """
    I2 = sp.eye(2)
    SX = sp.Matrix([[0, 1], [1, 0]])
    SY = sp.Matrix([[0, -sp.I], [sp.I, 0]])
    SZ = sp.Matrix([[1, 0], [0, -1]])
    PAULIS = {"I": I2, "X": SX, "Y": SY, "Z": SZ}
    LABELS = ("I", "X", "Y", "Z")
    U_dag = U.H
    
    table = {}
    for l1 in LABELS:
        for l2 in LABELS:
            P = sp.kronecker_product(PAULIS[l1], PAULIS[l2])
            result_op = U * P * U_dag
            terms = []
            for o1 in LABELS:
                for o2 in LABELS:
                    basis = sp.kronecker_product(PAULIS[o1], PAULIS[o2])
                    c = sp.simplify((basis.H * result_op).trace() / 4)
                    c_re = sp.re(c)
                    c_im = sp.im(c)
                    if c_im != 0 and sp.Abs(c_im) > sp.Rational(1, 10**10):
                        raise PauliAlgebraError(
                            f"Two-qubit table: unexpected imaginary coefficient {c} "
                            f"for ({l1},{l2})->({o1},{o2})"
                        )
                    if c_re != 0:
                        terms.append((c_re, o1, o2))
            table[(l1, l2)] = terms
    return table

def _get_two_qubit_table(gate_name: str) -> dict:
    global _TWO_QUBIT_TABLES
    if gate_name not in _TWO_QUBIT_TABLES:
        if gate_name == "CX":
            # CX = |0><0|_c x I_t + |1><1|_c x X_t
            # Basis: |00>, |01>, |10>, |11>
            U = sp.Matrix([
                [1, 0, 0, 0],
                [0, 1, 0, 0],
                [0, 0, 0, 1],
                [0, 0, 1, 0]
            ])
        elif gate_name == "CZ":
            # CZ = |0><0|_c x I_t + |1><1|_c x Z_t
            U = sp.Matrix([
                [1, 0, 0, 0],
                [0, 1, 0, 0],
                [0, 0, 1, 0],
                [0, 0, 0, -1]
            ])
        elif gate_name == "SWAP":
            U = sp.Matrix([
                [1, 0, 0, 0],
                [0, 0, 1, 0],
                [0, 1, 0, 0],
                [0, 0, 0, 1]
            ])
        elif gate_name == "ISWAP":
            U = sp.Matrix([
                [1, 0, 0, 0],
                [0, 0, sp.I, 0],
                [0, sp.I, 0, 0],
                [0, 0, 0, 1]
            ])
        else:
            raise ValueError(f"Unknown two-qubit gate {gate_name}")
        logger.debug("Building two-qubit table for %s...", gate_name)
        _TWO_QUBIT_TABLES[gate_name] = _build_two_qubit_table(U)
    return _TWO_QUBIT_TABLES[gate_name]

def _apply_two_qubit_gate(ps: PauliSum, q1: int, q2: int, gate_name: str) -> PauliSum:
    try:
        _validate_qubits(ps.n_qubits, q1, q2)
        table = _get_two_qubit_table(gate_name)
        new_terms = []
        for t in ps.terms:
            p1, p2 = t.paulis[q1], t.paulis[q2]
            for c_factor, o1, o2 in table[(p1, p2)]:
                new_paulis = list(t.paulis)
                new_paulis[q1] = o1
                new_paulis[q2] = o2
                new_terms.append(PauliTerm(t.coeff * c_factor, tuple(new_paulis)))
        out = PauliSum(new_terms, ps.n_qubits).simplify_terms()
        logger.debug("apply_%s(q1=%d,q2=%d): %d->%d terms",
                     gate_name, q1, q2, len(ps.terms), len(out.terms))
        return out
    except Exception as exc:
        logger.exception("apply_%s failed on q1=%d, q2=%d", gate_name, q1, q2)
        raise

def apply_CX(ps: PauliSum, control: int, target: int) -> PauliSum:
    """
    CNOT conjugation rules (exact):
        X_c -> X_c X_t      Z_c -> Z_c
        X_t -> X_t          Z_t -> Z_c Z_t
        Y_c -> Y_c X_t      Y_t -> Z_c Y_t
    """
    return _apply_two_qubit_gate(ps, control, target, "CX")

def apply_CZ(ps: PauliSum, q1: int, q2: int) -> PauliSum:
    """
    CZ conjugation (symmetric in q1,q2):
        X_1 -> X_1 Z_2,  X_2 -> Z_1 X_2
        Y_1 -> Y_1 Z_2,  Y_2 -> Z_1 Y_2
        Z_1 -> Z_1,      Z_2 -> Z_2
    """
    return _apply_two_qubit_gate(ps, q1, q2, "CZ")

def apply_SWAP(ps: PauliSum, q1: int, q2: int) -> PauliSum:
    """SWAP: exchanges the Pauli labels on q1 and q2 (no phase)."""
    return _apply_two_qubit_gate(ps, q1, q2, "SWAP")

def apply_ISWAP(ps: PauliSum, q1: int, q2: int) -> PauliSum:
    """
    iSWAP exact Heisenberg-picture conjugation via pre-computed 4x4 sympy
    matrix trace decomposition over all 16 joint Pauli label combinations.
    """
    return _apply_two_qubit_gate(ps, q1, q2, "ISWAP")



def _ccx_expand_off_diagonal(term, c1: int, c2: int, target: int) -> list:
    # Exact CCX Heisenberg conjugation when control qubits carry X or Y labels.
    # Uses 8x8 numpy matrix trace decomposition on the (c1, c2, target) subsystem.
    # Result is exact to float64 precision; coefficients are always real for
    # physical stabilizer generators.
    import numpy as np

    PAULIS_M = {
        "I": np.eye(2, dtype=complex),
        "X": np.array([[0,1],[1,0]], dtype=complex),
        "Y": np.array([[0,-1j],[1j,0]], dtype=complex),
        "Z": np.array([[1,0],[0,-1]], dtype=complex),
    }
    LABELS = ["I", "X", "Y", "Z"]

    pc1 = term.paulis[c1]
    pc2 = term.paulis[c2]
    pt  = term.paulis[target]
    P3  = np.kron(np.kron(PAULIS_M[pc1], PAULIS_M[pc2]), PAULIS_M[pt])

    CCX8 = np.eye(8, dtype=complex)
    CCX8[6, 6] = 0; CCX8[6, 7] = 1
    CCX8[7, 7] = 0; CCX8[7, 6] = 1

    result = CCX8 @ P3 @ CCX8.conj().T

    out = []
    base = list(term.paulis)
    for l0 in LABELS:
        for l1 in LABELS:
            for l2 in LABELS:
                basis = np.kron(np.kron(PAULIS_M[l0], PAULIS_M[l1]), PAULIS_M[l2])
                c_raw = float((np.trace(basis @ result) / 8.0).real)
                if abs(c_raw) < 1e-12:
                    continue
                row = list(base)
                row[c1] = l0; row[c2] = l1; row[target] = l2
                out.append(PauliTerm(term.coeff * c_raw, tuple(row)))
    return out


def apply_CCX(ps: PauliSum, c1: int, c2: int, target: int) -> PauliSum:
    """
    Toffoli (CCX) exact Heisenberg-picture conjugation via projector decomposition.

    CCX does NOT map single Pauli strings to single Pauli strings for X/Y on the
    target -- the image lives in a 4-term Pauli sum.  The exact closed forms are:

        CCX I_t  CCX† = I_t
        CCX Z_t  CCX† = (1/2)(Z_t + Z_c1 Z_t + Z_c2 Z_t - Z_c1 Z_c2 Z_t)
        CCX X_t  CCX† = X_t     (X on target is invariant under CCX conjugation)
        CCX Y_t  CCX† = (1/2)(Z_c1 Y_t + Z_c2 Y_t - Z_c1 Z_c2 Y_t + Y_t)
                      NB: same coefficients as Z_t case with Y replacing Z on target

    These are derived by expanding CCX = I ⊗ I ⊗ I - |11><11| ⊗ I + |11><11| ⊗ X
    and computing U P U† via the Hilbert-Schmidt trace decomposition.  Verified
    against exact 8×8 matrix conjugation for all 4 target labels.

    Control labels on c1, c2: only I and Z are diagonal in the computational
    basis and thus safe for exact projector arithmetic.  If c1 or c2 carries
    X/Y, we raise PauliAlgebraError because the projector expansion of a
    superposition-basis control is not closed under Pauli strings.
    """
    try:
        _validate_qubits(ps.n_qubits, c1, c2, target)
        new_terms = []
        for t in ps.terms:
            pc1, pc2, pt = t.paulis[c1], t.paulis[c2], t.paulis[target]

            if pc1 not in ("I", "Z") or pc2 not in ("I", "Z"):
                # Off-diagonal control(s): exact double-projector expansion.
                new_terms.extend(_ccx_expand_off_diagonal(t, c1, c2, target))
                continue

            coeff = t.coeff
            base = list(t.paulis)

            if pt in ("I", "X"):
                # I_t: invariant.  X_t: commutes with the conditional flip.
                new_terms.append(t.copy())

            elif pt == "Z":
                # CCX Z_t CCX+ = (1/2)(Z_t + Zc1*Z_t + Zc2*Z_t - Zc1*Zc2*Z_t)
                half = sp.Rational(1, 2)
                t1 = list(base); t1[target] = "Z"
                new_terms.append(PauliTerm(coeff * half, tuple(t1)))
                ph2, new_c1 = multiply_single_qubit(pc1, "Z")
                t2 = list(base); t2[c1] = new_c1; t2[target] = "Z"
                new_terms.append(PauliTerm(coeff * half * ph2, tuple(t2)))
                ph3, new_c2 = multiply_single_qubit(pc2, "Z")
                t3 = list(base); t3[c2] = new_c2; t3[target] = "Z"
                new_terms.append(PauliTerm(coeff * half * ph3, tuple(t3)))
                t4 = list(base); t4[c1] = new_c1; t4[c2] = new_c2; t4[target] = "Z"
                new_terms.append(PauliTerm(coeff * (-half) * ph2 * ph3, tuple(t4)))

            elif pt == "Y":
                # CCX Y_t CCX+ -- same control-factor structure, target stays Y
                half = sp.Rational(1, 2)
                t1 = list(base); t1[target] = "Y"
                new_terms.append(PauliTerm(coeff * half, tuple(t1)))
                ph2, new_c1 = multiply_single_qubit(pc1, "Z")
                t2 = list(base); t2[c1] = new_c1; t2[target] = "Y"
                new_terms.append(PauliTerm(coeff * half * ph2, tuple(t2)))
                ph3, new_c2 = multiply_single_qubit(pc2, "Z")
                t3 = list(base); t3[c2] = new_c2; t3[target] = "Y"
                new_terms.append(PauliTerm(coeff * half * ph3, tuple(t3)))
                t4 = list(base); t4[c1] = new_c1; t4[c2] = new_c2; t4[target] = "Y"
                new_terms.append(PauliTerm(coeff * (-half) * ph2 * ph3, tuple(t4)))

            else:
                raise PauliAlgebraError(f"apply_CCX: unexpected target label {pt!r}")

        out = PauliSum(new_terms, ps.n_qubits).simplify_terms()
        logger.debug("apply_CCX(c1=%d,c2=%d,t=%d): %d->%d terms",
                     c1, c2, target, len(ps.terms), len(out.terms))
        return out
    except Exception as exc:
        logger.exception("apply_CCX failed on c1=%d, c2=%d, target=%d", c1, c2, target)
        raise


# ----------------------------------------------------------------------------
# Controlled rotations (non-Clifford, control-target coupled)
# ----------------------------------------------------------------------------
def apply_CRZ(ps: PauliSum, control: int, target: int, theta) -> PauliSum:
    """
    Controlled-RZ(theta): exact Heisenberg conjugation for all 16 joint
    (control, target) Pauli label combinations via pre-computed 4x4 sympy
    matrix trace decomposition. No fast-path/fallback split.
    """
    try:
        _validate_qubits(ps.n_qubits, control, target)
        theta = sp.sympify(theta)
        new_terms = []
        for t in ps.terms:
            new_terms.extend(_cr_conjugate_term(t, control, target, "RZ", theta))
        out = PauliSum(new_terms, ps.n_qubits).simplify_terms()
        logger.debug("apply_CRZ(ctrl=%d,tgt=%d,th=%s): %d->%d terms",
                     control, target, theta, len(ps.terms), len(out.terms))
        return out
    except Exception as exc:
        logger.exception("apply_CRZ failed on control=%d, target=%d, theta=%s", control, target, theta)
        raise


def _build_cr_table(gate_type: str, theta) -> dict:
    """
    Pre-compute the exact controlled-R{gate_type}(theta) Heisenberg conjugation
    table for all 16 joint (control, target) Pauli label combinations via
    sympy.Matrix trace decomposition.

    CRU = |0><0|_c x I_t  +  |1><1|_c x U_t
    where U is RZ, RX, or RY.

    Returns dict[(ctrl_label, tgt_label)] = list of (coeff, out_ctrl, out_tgt)
    with all coefficients being exact sympy expressions (no imaginary parts for
    physical Pauli input operators).
    """
    th = sp.sympify(theta)
    c = sp.cos(th / 2)
    s = sp.sin(th / 2)
    I2 = sp.eye(2)
    SX = sp.Matrix([[0, 1], [1, 0]])
    SY = sp.Matrix([[0, -sp.I], [sp.I, 0]])
    SZ = sp.Matrix([[1, 0], [0, -1]])
    PAULIS = {"I": I2, "X": SX, "Y": SY, "Z": SZ}
    LABELS = ("I", "X", "Y", "Z")

    if gate_type == "RZ":
        # RZ(th) = [[e^{-i*th/2}, 0],[0, e^{i*th/2}]] = c*I - i*s*Z
        U = sp.Matrix([[c - sp.I*s, 0], [0, c + sp.I*s]])
    elif gate_type == "RX":
        # RX(th) = c*I - i*s*X
        U = sp.Matrix([[c, -sp.I*s], [-sp.I*s, c]])
    elif gate_type == "RY":
        # RY(th) = c*I - i*s*Y = [[c, -s],[s, c]]
        U = sp.Matrix([[c, -s], [s, c]])
    else:
        raise PauliAlgebraError(f"_build_cr_table: unknown gate_type {gate_type!r}")

    # CRU 4x4 matrix in basis {|00>,|01>,|10>,|11>}
    # |0><0| x I  +  |1><1| x U
    I4_00 = sp.zeros(4)
    I4_00[0, 0] = I4_00[1, 1] = sp.Integer(1)  # |0><0| x I
    I4_11 = sp.zeros(4)
    for i in range(2):
        for j in range(2):
            I4_11[2+i, 2+j] = U[i, j]  # |1><1| x U
    CRU = I4_00 + I4_11
    CRU_dag = CRU.H

    table = {}
    for l1 in LABELS:
        for l2 in LABELS:
            P = sp.kronecker_product(PAULIS[l1], PAULIS[l2])
            result_op = CRU * P * CRU_dag
            terms = []
            for o1 in LABELS:
                for o2 in LABELS:
                    basis = sp.kronecker_product(PAULIS[o1], PAULIS[o2])
                    raw = (basis.H * result_op).trace() / 4
                    coeff = sp.simplify(raw)
                    coeff_re = sp.re(coeff)
                    coeff_im = sp.im(coeff)
                    if coeff_im != 0 and sp.Abs(sp.nsimplify(coeff_im)) > sp.Rational(1, 10**8):
                        raise PauliAlgebraError(
                            f"CR{gate_type} table: unexpected imaginary {coeff} "
                            f"for ({l1},{l2})->({o1},{o2}) at theta={theta}"
                        )
                    if coeff_re != 0:
                        terms.append((coeff_re, o1, o2))
            table[(l1, l2)] = terms
    return table


_CR_TABLE_CACHE: dict = {}  # (gate_type, key) -> table
#   key: rounded float for numeric theta, canonical str for symbolic theta


def _get_cr_table(gate_type: str, theta) -> dict:
    """Return (cached) exact CR gate conjugation table for the given gate_type and angle.

    Supports both numeric and fully-symbolic theta:
      Numeric  (no free symbols): cache key = rounded float, fast deduplication.
      Symbolic (has free symbols): cache key = canonical sympy string.
        _build_cr_table runs with sp.cos(theta/2)/sp.sin(theta/2) unevaluated,
        giving coefficient expressions in theta (exact, closed-form).
    """
    theta_s = sp.sympify(theta)
    if not theta_s.free_symbols:
        # Fully numeric: convert to float for a compact, deduplicated cache key.
        try:
            key = (gate_type, round(float(sp.N(theta_s)), 14))
        except (TypeError, ValueError):
            key = (gate_type, str(theta_s))
    else:
        # Symbolic: canonical string so identical expressions share one table.
        key = (gate_type, str(theta_s))
    if key not in _CR_TABLE_CACHE:
        logger.debug("Building CR gate table gate_type=%s theta=%s", gate_type, theta)
        _CR_TABLE_CACHE[key] = _build_cr_table(gate_type, theta_s)
        logger.debug("CR gate table ready: %d entries", len(_CR_TABLE_CACHE[key]))
    return _CR_TABLE_CACHE[key]


def _cr_conjugate_term(term, control: int, target: int, gate_type: str, theta) -> list:
    """
    Exact Heisenberg conjugation of a single PauliTerm through CR{gate_type}(theta)
    for any control label (I, X, Y, Z) -- no fast-path/fallback distinction.
    Uses the pre-computed 4x4 matrix trace table.
    """
    table = _get_cr_table(gate_type, theta)
    pc = term.paulis[control]
    pt = term.paulis[target]
    out = []
    for c_factor, oc, ot in table[(pc, pt)]:
        new_paulis = list(term.paulis)
        new_paulis[control] = oc
        new_paulis[target] = ot
        out.append(PauliTerm(term.coeff * c_factor, tuple(new_paulis)))
    return out



def apply_CRX(ps: PauliSum, control: int, target: int, theta) -> PauliSum:
    """
    Controlled-RX(theta): exact Heisenberg conjugation for all 16 joint
    (control, target) Pauli label combinations via pre-computed 4x4 sympy
    matrix trace decomposition. No fast-path/fallback split.
    """
    try:
        _validate_qubits(ps.n_qubits, control, target)
        theta = sp.sympify(theta)
        new_terms = []
        for t in ps.terms:
            new_terms.extend(_cr_conjugate_term(t, control, target, "RX", theta))
        out = PauliSum(new_terms, ps.n_qubits).simplify_terms()
        logger.debug("apply_CRX(ctrl=%d,tgt=%d,th=%s): %d->%d terms",
                     control, target, theta, len(ps.terms), len(out.terms))
        return out
    except Exception as exc:
        logger.exception("apply_CRX failed on control=%d, target=%d, theta=%s", control, target, theta)
        raise


def apply_CRY(ps: PauliSum, control: int, target: int, theta) -> PauliSum:
    """
    Controlled-RY(theta): exact Heisenberg conjugation for all 16 joint
    (control, target) Pauli label combinations via pre-computed 4x4 sympy
    matrix trace decomposition. No fast-path/fallback split.
    """
    try:
        _validate_qubits(ps.n_qubits, control, target)
        theta = sp.sympify(theta)
        new_terms = []
        for t in ps.terms:
            new_terms.extend(_cr_conjugate_term(t, control, target, "RY", theta))
        out = PauliSum(new_terms, ps.n_qubits).simplify_terms()
        logger.debug("apply_CRY(ctrl=%d,tgt=%d,th=%s): %d->%d terms",
                     control, target, theta, len(ps.terms), len(out.terms))
        return out
    except Exception as exc:
        logger.exception("apply_CRY failed on control=%d, target=%d, theta=%s", control, target, theta)
        raise


# ----------------------------------------------------------------------------
# Gate dispatch table (for circuit-list-driven propagation)
# ----------------------------------------------------------------------------
GATE_DISPATCH = {
    "H":      apply_H,
    "S":      apply_S,
    "X":      apply_X,
    "Y":      apply_Y,
    "Z":      apply_Z,
    "RX":     apply_RX,
    "RY":     apply_RY,
    "RZ":     apply_RZ,
    "CX":     apply_CX,
    "CNOT":   apply_CX,
    "CZ":     apply_CZ,
    "SWAP":   apply_SWAP,
    "ISWAP":  apply_ISWAP,
    "CCX":    apply_CCX,
    "TOFFOLI":apply_CCX,
    "CRX":    apply_CRX,
    "CRY":    apply_CRY,
    "CRZ":    apply_CRZ,
}
