"""
pauli_core.py
=============
Exact symbolic Pauli-string algebra for Heisenberg-picture stabilizer propagation.

Design goals (per user requirements):
  - Full error management: input validation, try/except, logging, mitigation
  - Syntax awareness: type/dimensionality checks, assertions, docstrings
  - Verification & correction: normalization checks, post-condition asserts
  - Quantum precision: exact tolerance thresholds, detailed logging

A PauliTerm is a (coefficient, tuple-of-single-qubit-Paulis) pair.
A PauliSum is a list of PauliTerms representing sum_i c_i * P_i.

Single-qubit Pauli algebra (exact, no approximation):
  I*P = P*I = P
  X*X = Y*Y = Z*Z = I
  X*Y = iZ,  Y*X = -iZ
  Y*Z = iX,  Z*Y = -iX
  Z*X = iY,  X*Z = -iY

All coefficients are sympy expressions (exact, symbolic-capable) so that
sin/cos of symbolic angles are carried exactly until numeric substitution.
"""

from __future__ import annotations
import logging
import itertools
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Union, Optional

import sympy as sp
from sympy import symbols, sin, cos, I as SYM_I, Rational, simplify, nsimplify, N, re, im

# ----------------------------------------------------------------------------
# Logging configuration
# ----------------------------------------------------------------------------
logger = logging.getLogger("pauli_core")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s",
                                   datefmt="%H:%M:%S")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

# ----------------------------------------------------------------------------
# Constants / tolerances (quantum-precision requirement)
# ----------------------------------------------------------------------------
NUMERIC_TOL = 1e-10          # tolerance for numeric equality / cleanup
COEFF_ZERO_TOL = 1e-12       # below this, treat coefficient as exactly zero
HERMITICITY_TOL = 1e-9       # tolerance for hermiticity post-condition checks
NORMALIZATION_TOL = 1e-9     # tolerance for stabilizer normalization checks

VALID_PAULIS = ("I", "X", "Y", "Z")

# ----------------------------------------------------------------------------
# Exceptions
# ----------------------------------------------------------------------------
class PauliAlgebraError(Exception):
    """Raised for invalid Pauli algebra operations or malformed operators."""


class DimensionMismatchError(PauliAlgebraError):
    """Raised when qubit-count dimensions disagree between operators/circuits."""


class VerificationError(PauliAlgebraError):
    """Raised when a post-condition (hermiticity, normalization, trace) fails."""


# ----------------------------------------------------------------------------
# Single-qubit Pauli multiplication table (exact)
# ----------------------------------------------------------------------------
# result[(A,B)] = (phase, resulting_pauli)
_PAULI_MULT_TABLE: Dict[Tuple[str, str], Tuple[sp.Expr, str]] = {}


def _build_mult_table() -> None:
    """Builds the exact single-qubit Pauli multiplication table with phases."""
    try:
        table = {
            ("I", "I"): (1, "I"), ("I", "X"): (1, "X"), ("I", "Y"): (1, "Y"), ("I", "Z"): (1, "Z"),
            ("X", "I"): (1, "X"), ("Y", "I"): (1, "Y"), ("Z", "I"): (1, "Z"),
            ("X", "X"): (1, "I"), ("Y", "Y"): (1, "I"), ("Z", "Z"): (1, "I"),
            ("X", "Y"): (SYM_I, "Z"), ("Y", "X"): (-SYM_I, "Z"),
            ("Y", "Z"): (SYM_I, "X"), ("Z", "Y"): (-SYM_I, "X"),
            ("Z", "X"): (SYM_I, "Y"), ("X", "Z"): (-SYM_I, "Y"),
        }
        for k, v in table.items():
            _PAULI_MULT_TABLE[k] = v
        logger.debug("Pauli multiplication table built with %d entries.", len(_PAULI_MULT_TABLE))
    except Exception as exc:
        logger.exception("Failed to build Pauli multiplication table.")
        raise PauliAlgebraError(f"Could not initialize multiplication table: {exc}") from exc


_build_mult_table()


def multiply_single_qubit(a: str, b: str) -> Tuple[sp.Expr, str]:
    """
    Multiply two single-qubit Pauli labels exactly.

    Parameters
    ----------
    a, b : str
        One of 'I', 'X', 'Y', 'Z'.

    Returns
    -------
    (phase, result_label) : Tuple[sympy.Expr, str]

    Raises
    ------
    PauliAlgebraError
        If a or b is not a valid Pauli label.
    """
    if a not in VALID_PAULIS or b not in VALID_PAULIS:
        raise PauliAlgebraError(f"Invalid Pauli label(s): a={a!r}, b={b!r}. Must be in {VALID_PAULIS}.")
    return _PAULI_MULT_TABLE[(a, b)]


# ----------------------------------------------------------------------------
# PauliTerm / PauliSum
# ----------------------------------------------------------------------------
@dataclass
class PauliTerm:
    """
    A single weighted Pauli string: coeff * P_0 x P_1 x ... x P_{n-1}.

    Attributes
    ----------
    coeff : sympy.Expr
        Exact (possibly symbolic) coefficient.
    paulis : Tuple[str, ...]
        Length-n tuple of single-qubit Pauli labels, one per qubit index 0..n-1.
    """
    coeff: sp.Expr
    paulis: Tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.paulis, tuple):
            raise PauliAlgebraError(f"paulis must be a tuple, got {type(self.paulis)}")
        for p in self.paulis:
            if p not in VALID_PAULIS:
                raise PauliAlgebraError(f"Invalid Pauli label {p!r} in {self.paulis}")
        if not isinstance(self.coeff, sp.Expr):
            self.coeff = sp.sympify(self.coeff)

    @property
    def n_qubits(self) -> int:
        return len(self.paulis)

    def label(self) -> str:
        """Human-readable label, e.g. 'X0 Y1 Z3' (identity qubits omitted)."""
        parts = [f"{p}{i}" for i, p in enumerate(self.paulis) if p != "I"]
        return " ".join(parts) if parts else "I"

    def copy(self) -> "PauliTerm":
        return PauliTerm(self.coeff, tuple(self.paulis))


class PauliSum:
    """
    A sum of PauliTerms: sum_i coeff_i * P_i, acting on a fixed number of qubits.

    Automatically combines like terms and drops (near-)zero coefficients.
    """

    def __init__(self, terms: Optional[List[PauliTerm]] = None, n_qubits: Optional[int] = None):
        self.n_qubits = n_qubits
        self.terms: List[PauliTerm] = []
        try:
            if terms:
                for t in terms:
                    self._add_term(t)
        except Exception as exc:
            logger.exception("Failed to initialize PauliSum.")
            raise PauliAlgebraError(f"PauliSum construction failed: {exc}") from exc

    # -- construction helpers -------------------------------------------------
    def _add_term(self, term: PauliTerm) -> None:
        if self.n_qubits is None:
            self.n_qubits = term.n_qubits
        elif term.n_qubits != self.n_qubits:
            raise DimensionMismatchError(
                f"Term has {term.n_qubits} qubits, expected {self.n_qubits}."
            )
        self.terms.append(term.copy())

    @classmethod
    def single(cls, n_qubits: int, qubit: int, pauli: str, coeff: sp.Expr = 1) -> "PauliSum":
        """Construct a PauliSum representing coeff * P on `qubit`, identity elsewhere."""
        if not (0 <= qubit < n_qubits):
            raise DimensionMismatchError(f"qubit index {qubit} out of range for n_qubits={n_qubits}")
        if pauli not in VALID_PAULIS:
            raise PauliAlgebraError(f"Invalid pauli label {pauli!r}")
        labels = ["I"] * n_qubits
        labels[qubit] = pauli
        return cls([PauliTerm(sp.sympify(coeff), tuple(labels))], n_qubits=n_qubits)

    # -- normalization ---------------------------------------------------------
    def simplify_terms(self, numeric_tol: float = COEFF_ZERO_TOL) -> "PauliSum":
        """
        Combine like Pauli strings, simplify coefficients symbolically,
        and drop terms whose coefficient is numerically (or symbolically) zero.
        """
        try:
            merged: Dict[Tuple[str, ...], sp.Expr] = {}
            for t in self.terms:
                key = t.paulis
                merged[key] = merged.get(key, sp.Integer(0)) + t.coeff

            new_terms = []
            for key, c in merged.items():
                c_simpl = sp.simplify(c)
                is_zero = False
                try:
                    if c_simpl.is_number:
                        is_zero = abs(complex(N(c_simpl))) < numeric_tol
                    else:
                        is_zero = c_simpl == 0
                except Exception:
                    is_zero = (c_simpl == 0)
                if not is_zero:
                    new_terms.append(PauliTerm(c_simpl, key))

            result = PauliSum(new_terms, n_qubits=self.n_qubits)
            logger.debug("simplify_terms: %d raw -> %d simplified terms", len(self.terms), len(new_terms))
            return result
        except Exception as exc:
            logger.exception("simplify_terms failed.")
            raise PauliAlgebraError(f"Simplification failed: {exc}") from exc

    # -- arithmetic --------------------------------------------------------
    def __add__(self, other: "PauliSum") -> "PauliSum":
        if not isinstance(other, PauliSum):
            raise PauliAlgebraError(f"Cannot add PauliSum and {type(other)}")
        if self.n_qubits != other.n_qubits:
            raise DimensionMismatchError(
                f"Cannot add PauliSums with n_qubits {self.n_qubits} vs {other.n_qubits}"
            )
        return PauliSum(self.terms + other.terms, n_qubits=self.n_qubits).simplify_terms()

    def scale(self, factor: sp.Expr) -> "PauliSum":
        factor = sp.sympify(factor)
        return PauliSum([PauliTerm(t.coeff * factor, t.paulis) for t in self.terms],
                         n_qubits=self.n_qubits)

    def __mul__(self, other: "PauliSum") -> "PauliSum":
        """Tensor-wise (operator) multiplication of two PauliSums on the same register."""
        if not isinstance(other, PauliSum):
            raise PauliAlgebraError(f"Cannot multiply PauliSum and {type(other)}")
        if self.n_qubits != other.n_qubits:
            raise DimensionMismatchError(
                f"Cannot multiply PauliSums with n_qubits {self.n_qubits} vs {other.n_qubits}"
            )
        out_terms: List[PauliTerm] = []
        try:
            for t1 in self.terms:
                for t2 in other.terms:
                    coeff = t1.coeff * t2.coeff
                    labels = []
                    for p1, p2 in zip(t1.paulis, t2.paulis):
                        phase, res = multiply_single_qubit(p1, p2)
                        coeff *= phase
                        labels.append(res)
                    out_terms.append(PauliTerm(sp.simplify(coeff), tuple(labels)))
            return PauliSum(out_terms, n_qubits=self.n_qubits).simplify_terms()
        except Exception as exc:
            logger.exception("PauliSum multiplication failed.")
            raise PauliAlgebraError(f"Multiplication failed: {exc}") from exc

    # -- string / repr -------------------------------------------------------
    def __repr__(self) -> str:
        if not self.terms:
            return "0"
        parts = []
        for t in self.terms:
            c = sp.nsimplify(t.coeff) if not t.coeff.free_symbols else t.coeff
            parts.append(f"({c})*{t.label()}")
        return " + ".join(parts)

    def pretty(self) -> str:
        return self.__repr__()

    def substitute(self, subs: Dict[sp.Symbol, float]) -> "PauliSum":
        """Substitute numeric values for symbolic angles; returns a new PauliSum."""
        try:
            new_terms = [PauliTerm(sp.simplify(t.coeff.subs(subs)), t.paulis) for t in self.terms]
            return PauliSum(new_terms, n_qubits=self.n_qubits).simplify_terms()
        except Exception as exc:
            logger.exception("substitute failed for subs=%s", subs)
            raise PauliAlgebraError(f"Substitution failed: {exc}") from exc

    # -- verification ----------------------------------------------------------
    def is_hermitian(self, subs: Optional[Dict[sp.Symbol, float]] = None,
                      tol: float = HERMITICITY_TOL) -> bool:
        """
        Verify Hermiticity: sum is Hermitian iff all coefficients are real
        (after any numeric substitution; each Pauli string is individually Hermitian).
        """
        try:
            ps = self.substitute(subs) if subs else self
            for t in ps.terms:
                c = complex(N(t.coeff)) if t.coeff.is_number else None
                if c is None:
                    logger.warning("Cannot numerically verify hermiticity for symbolic coeff %s", t.coeff)
                    continue
                if abs(c.imag) > tol:
                    logger.error("Hermiticity check failed on term %s: coeff=%s", t.label(), c)
                    return False
            return True
        except Exception as exc:
            logger.exception("is_hermitian check raised an exception.")
            raise VerificationError(f"Hermiticity verification failed: {exc}") from exc

    def sum_of_squares_coeff(self, subs: Optional[Dict[sp.Symbol, float]] = None) -> float:
        """
        Sum of |coeff_i|^2 across orthogonal Pauli strings.
        For a unitarily-conjugated single Pauli operator, this MUST equal 1
        (within NORMALIZATION_TOL) by Hilbert-Schmidt norm preservation.
        """
        try:
            ps = self.substitute(subs).simplify_terms() if subs else self.simplify_terms()
            total = 0.0
            for t in ps.terms:
                c = complex(N(t.coeff))
                total += abs(c) ** 2
            return total
        except Exception as exc:
            logger.exception("sum_of_squares_coeff failed.")
            raise VerificationError(f"Normalization computation failed: {exc}") from exc

    def verify_normalization(self, subs: Optional[Dict[sp.Symbol, float]] = None,
                              tol: float = NORMALIZATION_TOL) -> bool:
        """
        Post-condition assertion: unitary conjugation preserves Hilbert-Schmidt norm,
        so the propagated image of a single Pauli generator must satisfy
        sum_i |c_i|^2 = 1 exactly (up to tol).
        """
        try:
            total = self.sum_of_squares_coeff(subs)
            ok = abs(total - 1.0) < tol
            if not ok:
                logger.error("Normalization FAILED: sum|c_i|^2 = %.12f (expected 1.0, tol=%.1e)",
                             total, tol)
            else:
                logger.info("Normalization OK: sum|c_i|^2 = %.12f", total)
            return ok
        except Exception as exc:
            logger.exception("verify_normalization raised an exception.")
            raise VerificationError(f"Normalization verification failed: {exc}") from exc
