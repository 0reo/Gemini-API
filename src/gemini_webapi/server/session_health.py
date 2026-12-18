from __future__ import annotations

from typing import Any

from ..constants import AccountStatus

NOT_READY_ACCOUNT_STATUSES: frozenset[AccountStatus] = frozenset(
    {
        AccountStatus.UNAUTHENTICATED,
        AccountStatus.ACCOUNT_REJECTED,
        AccountStatus.ACCESS_TEMPORARILY_UNAVAILABLE,
        AccountStatus.ACCOUNT_REJECTED_BY_GUARDIAN,
        AccountStatus.GUARDIAN_APPROVAL_REQUIRED,
        AccountStatus.LOCATION_REJECTED,
    }
)


def account_state_name(status: AccountStatus) -> str:
    if status == AccountStatus.UNAUTHENTICATED:
        return "unauthenticated"
    if status in NOT_READY_ACCOUNT_STATUSES:
        return "degraded"
    return "ready"


def is_account_ready(status: AccountStatus) -> bool:
    return status == AccountStatus.AVAILABLE


def readiness_http_code(state: str) -> int:
    if state in {
        "ready",
        "generating",
    }:
        return 200
    return 503


def merge_session_health(
    gate_status: dict[str, Any],
    *,
    client_running: bool,
    account_status: AccountStatus,
    stuck: bool,
) -> dict[str, Any]:
    status = {
        **gate_status,
        "client_running": client_running,
        "account_status": account_status.name,
        "account_message": account_status.description,
    }
    if stuck:
        status["state"] = "stuck"
    elif gate_status.get("state") == "generating":
        status["state"] = "generating"
    elif not client_running:
        status["state"] = (
            account_state_name(account_status)
            if not is_account_ready(account_status)
            else "unavailable"
        )
    elif not is_account_ready(account_status):
        status["state"] = account_state_name(account_status)
    else:
        status["state"] = "ready"
    return status
