"""quantum_algebra — exact symbolic Pauli-string propagator package."""
from .pauli_core import (
    PauliTerm, PauliSum,
    PauliAlgebraError, DimensionMismatchError, VerificationError,
    multiply_single_qubit, VALID_PAULIS,
    NUMERIC_TOL, COEFF_ZERO_TOL, HERMITICITY_TOL, NORMALIZATION_TOL,
)
from .gates import (
    apply_H, apply_S, apply_X, apply_Y, apply_Z,
    apply_RX, apply_RY, apply_RZ,
    apply_CX, apply_CZ, apply_SWAP, apply_ISWAP,
    apply_CCX,
    apply_CRX, apply_CRY, apply_CRZ,
    GATE_DISPATCH,
)

__all__ = [
    "PauliTerm", "PauliSum",
    "PauliAlgebraError", "DimensionMismatchError", "VerificationError",
    "multiply_single_qubit", "VALID_PAULIS",
    "apply_H", "apply_S", "apply_X", "apply_Y", "apply_Z",
    "apply_RX", "apply_RY", "apply_RZ",
    "apply_CX", "apply_CZ", "apply_SWAP", "apply_ISWAP",
    "apply_CCX", "apply_CRX", "apply_CRY", "apply_CRZ",
    "GATE_DISPATCH",
]
