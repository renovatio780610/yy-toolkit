"""WaaSMedicSvc ACL lock/unlock with automatic rollback on failure."""

from __future__ import annotations

import platform
from dataclasses import dataclass
from typing import List

import winreg

from backend.constants import (
    WAASMEDIC_ACL_MAX_BUILD,
    WAASMEDIC_FAILURE_ACTIONS_DISABLED,
    WAASMEDIC_SERVICE_KEY,
)
from backend.i18n_helpers import humanize_error_detail, service_label, t
from backend.powershell import run_powershell
from backend.access import is_access_denied_message
from backend.registry import (
    REGISTRY_ACCESS,
    read_reg_dword,
    set_service_start_value,
)

_WAASMEDIC_PS_KEY = "HKLM:\\SYSTEM\\CurrentControlSet\\Services\\WaaSMedicSvc"


@dataclass
class _WaaSMedicLockSnapshot:
    start_value: int | None = None
    acl_denied: bool = False
    failure_actions_changed: bool = False
    start_set_to_disabled: bool = False


def windows_build_number() -> int:
    try:
        return int(platform.version().split(".")[-1])
    except (AttributeError, IndexError, ValueError):
        return 0


def should_apply_waasmedic_acl_lock() -> bool:
    """ACL lock is skipped on Win11 24H2+ where registry/sc config is usually enough."""
    return windows_build_number() <= WAASMEDIC_ACL_MAX_BUILD


def _set_waasmedic_failure_actions_disabled() -> bool:
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            WAASMEDIC_SERVICE_KEY,
            0,
            REGISTRY_ACCESS,
        ) as key:
            winreg.SetValueEx(
                key,
                "FailureActions",
                0,
                winreg.REG_BINARY,
                WAASMEDIC_FAILURE_ACTIONS_DISABLED,
            )
        return True
    except OSError:
        return False


def _restore_waasmedic_failure_actions() -> None:
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            WAASMEDIC_SERVICE_KEY,
            0,
            REGISTRY_ACCESS,
        ) as key:
            try:
                winreg.DeleteValue(key, "FailureActions")
            except FileNotFoundError:
                pass
    except OSError:
        pass


def _apply_waasmedic_acl_deny() -> None:
    script = (
        f"$key = '{_WAASMEDIC_PS_KEY}';"
        "if (-not (Test-Path $key)) { return };"
        "$acl = Get-Acl $key;"
        "$rule = New-Object System.Security.AccessControl.RegistryAccessRule("
        " 'SYSTEM','SetValue,CreateSubKey,Delete','Deny');"
        "$acl.AddAccessRule($rule);"
        "Set-Acl $key $acl -ErrorAction Stop"
    )
    run_powershell(script)


def _remove_waasmedic_acl_deny() -> None:
    script = (
        f"$key = '{_WAASMEDIC_PS_KEY}';"
        "if (-not (Test-Path $key)) { return };"
        "$acl = Get-Acl $key;"
        "$deny = $acl.Access | Where-Object {"
        " $_.IdentityReference -eq 'NT AUTHORITY\\SYSTEM' -and "
        " $_.AccessControlType -eq 'Deny'"
        "};"
        "foreach ($entry in $deny) { [void]$acl.RemoveAccessRule($entry) };"
        "Set-Acl $key $acl -ErrorAction Stop"
    )
    run_powershell(script)


def _rollback_waasmedic_lock(snapshot: _WaaSMedicLockSnapshot) -> None:
    if snapshot.acl_denied:
        try:
            _remove_waasmedic_acl_deny()
        except RuntimeError:
            pass
    if snapshot.failure_actions_changed:
        _restore_waasmedic_failure_actions()
    if snapshot.start_set_to_disabled and snapshot.start_value is not None:
        try:
            set_service_start_value("WaaSMedicSvc", snapshot.start_value)
        except (RuntimeError, OSError):
            pass


def lock_waasmedic_service() -> List[str]:
    """Block WaaSMedicSvc from rewriting update settings (best-effort)."""
    from backend.services import run_sc_config

    errors: List[str] = []
    snapshot = _WaaSMedicLockSnapshot(
        start_value=read_reg_dword(WAASMEDIC_SERVICE_KEY, "Start"),
    )

    try:
        script = (
            f"$key = '{_WAASMEDIC_PS_KEY}';"
            "if (-not (Test-Path $key)) { return };"
            "Set-ItemProperty -Path $key -Name Start -Type DWord -Value 4 -Force "
            "-ErrorAction SilentlyContinue"
        )
        try:
            run_powershell(script)
            snapshot.start_set_to_disabled = True
        except RuntimeError as exc:
            if not is_access_denied_message(str(exc)):
                errors.append(
                    t(
                        "errors.service_failed",
                        service=service_label("WaaSMedicSvc"),
                        detail=humanize_error_detail(str(exc)),
                    )
                )

        if should_apply_waasmedic_acl_lock():
            try:
                _apply_waasmedic_acl_deny()
                snapshot.acl_denied = True
            except RuntimeError as exc:
                if not is_access_denied_message(str(exc)):
                    errors.append(
                        t(
                        "errors.service_failed",
                        service=service_label("WaaSMedicSvc"),
                        detail=humanize_error_detail(str(exc)),
                    )
                    )
                _rollback_waasmedic_lock(snapshot)
                return errors

        if _set_waasmedic_failure_actions_disabled():
            snapshot.failure_actions_changed = True

        detail = run_sc_config("WaaSMedicSvc", True)
        if detail and not is_access_denied_message(detail):
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label("WaaSMedicSvc"),
                    detail=humanize_error_detail(detail),
                )
            )
            if snapshot.acl_denied or snapshot.failure_actions_changed:
                _rollback_waasmedic_lock(snapshot)
                snapshot = _WaaSMedicLockSnapshot()
    except Exception as exc:
        _rollback_waasmedic_lock(snapshot)
        if not errors:
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label("WaaSMedicSvc"),
                    detail=humanize_error_detail(str(exc)),
                )
            )

    if len(errors) > 1:
        return [errors[0]]
    return errors


def unlock_waasmedic_service() -> List[str]:
    script = (
        f"$key = '{_WAASMEDIC_PS_KEY}';"
        "if (-not (Test-Path $key)) { return };"
        "try {"
        " $acl = Get-Acl $key;"
        " $deny = $acl.Access | Where-Object {"
        "  $_.IdentityReference -eq 'NT AUTHORITY\\SYSTEM' -and "
        "  $_.AccessControlType -eq 'Deny'"
        " };"
        " foreach ($entry in $deny) { [void]$acl.RemoveAccessRule($entry) };"
        " Set-Acl $key $acl -ErrorAction Stop"
        "} catch {};"
        "Set-ItemProperty -Path $key -Name Start -Type DWord -Value 3 -Force "
        "-ErrorAction SilentlyContinue"
    )
    errors: List[str] = []
    try:
        run_powershell(script)
    except RuntimeError as exc:
        if not is_access_denied_message(str(exc)):
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label("WaaSMedicSvc"),
                    detail=humanize_error_detail(str(exc)),
                )
            )
    _restore_waasmedic_failure_actions()
    return errors
