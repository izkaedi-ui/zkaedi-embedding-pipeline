"""
tenancy_guard.py — BOLA (API1) & BFLA (API5) Role-Based Tenancy Guard
======================================================================
Enforces strict customer tenancy isolation and Role-Based Access Control (RBAC).
"""

from enum import Enum
from typing import Dict, Set, Any


class UserRole(str, Enum):
    API_CLIENT = "API_CLIENT"
    ADMIN = "ADMIN"
    SUPERUSER = "SUPERUSER"


ROLE_HIERARCHY: Dict[UserRole, Set[str]] = {
    UserRole.API_CLIENT: {"read_own_usage", "track_own_usage"},
    UserRole.ADMIN: {"read_own_usage", "track_own_usage", "rotate_credentials", "revoke_credentials", "view_revenue_report"},
    UserRole.SUPERUSER: {"read_own_usage", "track_own_usage", "rotate_credentials", "revoke_credentials", "view_revenue_report", "manage_system_deployments", "emergency_halt"},
}


def verify_tenancy_boundary(requester_customer_id: str, target_customer_id: str) -> None:
    """API1:2023 — Broken Object Level Authorization (BOLA) Guard.
    Raises PermissionError if a tenant attempts to access another tenant's resources.
    """
    if not requester_customer_id or not target_customer_id:
        raise PermissionError("tenancy_verification_failed_missing_customer_id")

    if requester_customer_id != target_customer_id:
        raise PermissionError(f"tenancy_access_denied: tenant '{requester_customer_id}' cannot access resources belonging to tenant '{target_customer_id}'")


def verify_function_authorization(user_role: UserRole, required_action: str) -> None:
    """API5:2023 — Broken Function Level Authorization (BFLA) RBAC Guard.
    Raises PermissionError if a user role lacks permission for the required action.
    """
    allowed_actions = ROLE_HIERARCHY.get(user_role, set())
    if required_action not in allowed_actions:
        raise PermissionError(f"function_authorization_denied: role '{user_role.value}' is not authorized to perform '{required_action}'")
