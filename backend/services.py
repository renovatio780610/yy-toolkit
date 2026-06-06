"""Windows service configuration helpers."""

from __future__ import annotations

import os
import subprocess
from typing import Any, List

from backend.constants import SERVICES, SERVICE_STARTUP_OVERRIDES
from backend.i18n_helpers import humanize_error_detail, service_label, t
from backend.powershell import powershell_window_kwargs, run_powershell
from backend.access import is_access_denied_message
from backend.registry import (
    service_registry_start_value,
    set_service_start_value,
)


def _is_sc_usage_message(detail: str) -> bool:
    text = (detail or "").lower()
    return (
        "invalid start=" in text
        or "usage:" in text
        or "sc <server> config" in text
        or "用法" in detail
        or "描述" in detail
        or "usage" in text and "config [service name]" in text
    )


def _sc_output_encoding() -> str:
    if os.name != "nt":
        return "utf-8"
    return "mbcs"


def run_sc_config(service: str, disable: bool) -> str | None:
    start_type = "disabled" if disable else "demand"
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": _sc_output_encoding(),
        "errors": "replace",
        "timeout": 30,
    }
    kwargs.update(powershell_window_kwargs())
    completed = subprocess.run(
        ["sc.exe", "config", service, f"start= {start_type}"],
        **kwargs,
    )
    if completed.returncode == 0:
        return None
    detail = (completed.stderr or completed.stdout or "").strip()
    if _is_sc_usage_message(detail) or is_access_denied_message(detail):
        try:
            set_service_start_value(service, service_registry_start_value(service, disable))
            return None
        except (RuntimeError, OSError) as exc:
            return str(exc)
    return detail or f"sc.exe exit {completed.returncode}"


def force_service_state(service: str, disable: bool) -> None:
    disable_value, enable_value = SERVICE_STARTUP_OVERRIDES[service]
    target_value = disable_value if disable else enable_value
    set_service_start_value(service, target_value)
    if disable:
        run_powershell(
            f"Stop-Service -Name '{service}' -Force -ErrorAction SilentlyContinue"
        )


def apply_all_update_service_registry(disable: bool) -> List[str]:
    errors: List[str] = []
    for name in SERVICES:
        try:
            set_service_start_value(name, service_registry_start_value(name, disable))
        except RuntimeError as exc:
            if disable and is_access_denied_message(str(exc)):
                continue
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label(name),
                    detail=humanize_error_detail(str(exc)),
                )
            )
        except OSError as exc:
            if disable and is_access_denied_message(str(exc)):
                continue
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label(name),
                    detail=humanize_error_detail(str(exc)),
                )
            )
    return errors


def apply_sc_config_all_services(disable: bool) -> List[str]:
    errors: List[str] = []
    for name in SERVICES:
        detail = run_sc_config(name, disable)
        if detail and not (disable and is_access_denied_message(detail)):
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label(name),
                    detail=humanize_error_detail(detail),
                )
            )
    return errors


def build_service_commands(disable: bool) -> list[tuple[str, str]]:
    commands: list[tuple[str, str]] = []
    for name, default_start in SERVICES.items():
        parts = []
        if disable:
            parts.append(f"Stop-Service -Name '{name}' -Force -ErrorAction SilentlyContinue")
            parts.append(
                f"Set-Service -Name '{name}' -StartupType Disabled -ErrorAction SilentlyContinue"
            )
        else:
            parts.append(f"Set-Service -Name '{name}' -StartupType '{default_start}'")
            parts.append(f"Start-Service -Name '{name}' -ErrorAction SilentlyContinue")
        commands.append((f"service|{name}", "; ".join(parts)))
    return commands


def start_all_update_services() -> List[str]:
    names = ",".join(SERVICES.keys())
    try:
        run_powershell(f"Start-Service -Name {names} -ErrorAction SilentlyContinue")
    except RuntimeError as exc:
        return [
            t(
                "errors.service_failed",
                service=service_label("updates"),
                detail=humanize_error_detail(str(exc)),
            )
        ]
    return []


def collect_service_batch_errors(
    batch_errors: list[tuple[str, str]],
    disable: bool,
) -> List[str]:
    from backend.constants import SERVICE_REG_PATH
    from backend.i18n_helpers import default_error_message
    from backend.powershell import sanitize_user_error
    from backend.registry import read_reg_dword

    errors: List[str] = []
    for label, message in batch_errors:
        raw_message = (
            message.strip() if message and message.strip() else default_error_message()
        )
        details = sanitize_user_error(raw_message)
        if label.startswith("service|"):
            service_name = label.split("|", 1)[1]
            if disable and is_access_denied_message(raw_message):
                continue
            if service_name in SERVICE_STARTUP_OVERRIDES:
                try:
                    force_service_state(service_name, disable)
                    continue
                except RuntimeError as fallback_exc:
                    if disable and is_access_denied_message(str(fallback_exc)):
                        continue
                    errors.append(
                        t(
                            "errors.service_failed",
                            service=service_label(service_name),
                            detail=sanitize_user_error(str(fallback_exc)),
                        )
                    )
                    continue
                except OSError as fallback_exc:
                    if disable and is_access_denied_message(str(fallback_exc)):
                        continue
                    errors.append(
                        t(
                            "errors.service_failed",
                            service=service_label(service_name),
                            detail=sanitize_user_error(str(fallback_exc)),
                        )
                    )
                    continue
            if (
                not disable
                and is_access_denied_message(raw_message)
                and read_reg_dword(SERVICE_REG_PATH.format(service_name), "Start") in (2, 3)
            ):
                continue
            errors.append(
                t(
                    "errors.service_failed",
                    service=service_label(service_name),
                    detail=details,
                )
            )
        elif label.startswith("proc|"):
            continue
        else:
            errors.append(
                t(
                    "errors.batch_failed",
                    label=sanitize_user_error(label),
                    detail=details,
                )
            )
    return errors
