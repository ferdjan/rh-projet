from __future__ import annotations

from sap_usermgmt.db.repository import AppUserRecord


def has_permission(user: AppUserRecord | None, code: str) -> bool:
    if user is None:
        return False
    return code in user.permission_codes
