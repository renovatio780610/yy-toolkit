"""Local user account management."""

from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Any, List

from backend.i18n_helpers import t
from backend.powershell import powershell_window_kwargs, run_powershell

_PROTECTED_LOCAL_USERS = frozenset(
    {
        "Administrator",
        "DefaultAccount",
        "Guest",
        "WDAGUtilityAccount",
        "krbtgt",
    }
)
_LOCAL_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,20}$")
_EXCLUDED_USER_NAME_PATTERNS = (
    re.compile(r"sandbox", re.I),
    re.compile(r"^WDAG", re.I),
    re.compile(r"^HealthChecker", re.I),
    re.compile(r"^UMFD-\d+", re.I),
    re.compile(r"^DWM-\d+", re.I),
    re.compile(r"^DDVMAccount", re.I),
)


def get_logged_in_username() -> str:
    try:
        name = run_powershell("(Get-CimInstance Win32_ComputerSystem).UserName").strip()
        if name:
            return name.split("\\")[-1]
    except RuntimeError:
        pass
    return os.environ.get("USERNAME", "")


def _is_hidden_service_account(name: str) -> bool:
    if name.endswith("$"):
        return True
    return any(pattern.search(name) for pattern in _EXCLUDED_USER_NAME_PATTERNS)


def _load_local_users_from_wmi() -> list[dict[str, Any]]:
    try:
        raw = run_powershell(
            "Get-CimInstance Win32_UserAccount -Filter \"LocalAccount='True'\" | "
            "Select-Object Name, Disabled | ConvertTo-Json -Compress"
        )
        if not raw:
            return []
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            parsed = [parsed]
        users: list[dict[str, Any]] = []
        for item in parsed:
            name = str(item.get("Name", "")).strip()
            if not name:
                continue
            disabled = item.get("Disabled")
            users.append(
                {
                    "name": name,
                    "enabled": not bool(disabled) if disabled is not None else True,
                    "description": "",
                    "protected": name in _PROTECTED_LOCAL_USERS,
                    "current": False,
                }
            )
        return users
    except (RuntimeError, json.JSONDecodeError, TypeError, ValueError):
        return []


def _merge_local_user_records(
    primary: list[dict[str, Any]],
    extra: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_name = {user["name"].lower(): user for user in primary}
    for user in extra:
        key = user["name"].lower()
        if key not in by_name:
            by_name[key] = user
    merged = list(by_name.values())
    merged.sort(key=lambda item: item["name"].lower())
    return merged


def _filter_manageable_users(users: list[dict[str, Any]], current: str) -> list[dict[str, Any]]:
    filtered: list[dict[str, Any]] = []
    seen: set[str] = set()
    for user in users:
        name = user["name"]
        if name in seen:
            continue
        if _is_hidden_service_account(name):
            continue
        if name in _PROTECTED_LOCAL_USERS:
            continue
        seen.add(name)
        user["protected"] = False
        user["current"] = bool(current) and name.lower() == current.lower()
        filtered.append(user)
    filtered.sort(key=lambda item: item["name"].lower())
    return filtered


def _parse_net_user_list_output(output: str, current: str) -> list[dict[str, Any]]:
    users: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line in output.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        if not stripped or stripped.startswith("-") or "command completed" in lower:
            continue
        if "user accounts for" in lower or "使用者帳戶" in stripped:
            continue
        for token in stripped.split():
            if not token or token in seen:
                continue
            seen.add(token)
            users.append(
                {
                    "name": token,
                    "enabled": True,
                    "description": "",
                    "protected": token in _PROTECTED_LOCAL_USERS,
                    "current": bool(current) and token.lower() == current.lower(),
                }
            )
    users.sort(key=lambda item: item["name"].lower())
    return users


def list_local_users() -> dict[str, Any]:
    current = get_logged_in_username()
    users: list[dict[str, Any]] = []
    try:
        raw = run_powershell(
            "Get-LocalUser | Select-Object Name, Enabled, Description | ConvertTo-Json -Compress"
        )
        if raw:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                parsed = [parsed]
            for item in parsed:
                name = str(item.get("Name", "")).strip()
                if not name:
                    continue
                users.append(
                    {
                        "name": name,
                        "enabled": bool(item.get("Enabled", True)),
                        "description": str(item.get("Description") or ""),
                        "protected": name in _PROTECTED_LOCAL_USERS,
                        "current": bool(current) and name.lower() == current.lower(),
                    }
                )
    except (RuntimeError, json.JSONDecodeError, TypeError, ValueError):
        users = []
    if not users:
        try:
            users = _parse_net_user_list_output(run_powershell("net user"), current)
        except RuntimeError:
            users = []
    else:
        users = _merge_local_user_records(users, _load_local_users_from_wmi())
    users = _filter_manageable_users(users, current)
    return {"current": current, "users": users}


def _validate_new_username(username: str) -> str | None:
    name = username.strip()
    if not name:
        return t("errors.user_name_empty")
    if len(name) > 20:
        return t("errors.user_name_too_long")
    if not _LOCAL_USERNAME_RE.match(name):
        return t("errors.user_name_invalid")
    if name in _PROTECTED_LOCAL_USERS:
        return t("errors.user_name_reserved")
    return None


def add_local_user(username: str, password: str) -> List[str]:
    errors: List[str] = []
    name = username.strip()
    pwd = password or ""
    validation = _validate_new_username(name)
    if validation:
        errors.append(validation)
        return errors
    try:
        cmd = ["net", "user", name, "/add"] if not pwd else ["net", "user", name, pwd, "/add"]
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            **powershell_window_kwargs(),
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            errors.append(t("errors.user_add_failed", detail=detail))
    except subprocess.TimeoutExpired as exc:
        errors.append(t("errors.user_add_failed", detail=exc))
    except OSError as exc:
        errors.append(t("errors.user_add_failed", detail=exc))
    return errors


def delete_local_user(username: str) -> List[str]:
    errors: List[str] = []
    name = username.strip()
    if not name:
        errors.append(t("errors.user_name_empty"))
        return errors
    if name in _PROTECTED_LOCAL_USERS:
        errors.append(t("errors.user_delete_protected"))
        return errors
    current = get_logged_in_username()
    if current and name.lower() == current.lower():
        errors.append(t("errors.user_delete_current"))
        return errors
    try:
        completed = subprocess.run(
            ["net", "user", name, "/delete"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            **powershell_window_kwargs(),
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            errors.append(t("errors.user_delete_failed", detail=detail))
    except subprocess.TimeoutExpired as exc:
        errors.append(t("errors.user_delete_failed", detail=exc))
    except OSError as exc:
        errors.append(t("errors.user_delete_failed", detail=exc))
    return errors
