"""Windows Defender toggle and state."""

from __future__ import annotations

import os
import sys
import time
from typing import List

from backend.constants import (
    DEFENDER_POLICY_KEY,
    DEFENDER_POLICY_VALUES,
    DEFENDER_PREFERENCE_FLAGS,
    DEFENDER_RTP_POLICY_VALUES,
    DEFENDER_RTP_SUBKEY,
    DEFENDER_SERVICES,
    DEFENDER_TASKS,
    SERVICE_REG_PATH,
)
from backend.i18n_helpers import humanize_error_detail, t, tamper_hint
from backend.powershell import parse_powershell_bool, ps_single_quoted, run_command_batch, run_powershell, sanitize_user_error
from backend.registry import REGISTRY_ACCESS, read_reg_dword, set_service_start_value
from backend.status_cache import get_mp_rtp_and_tamper, invalidate_status_cache
import winreg


def build_defender_preference_commands(disable: bool) -> list[tuple[str, str]]:
    flag = "$true" if disable else "$false"
    switches = " ".join(f"-{name} {flag}" for name in DEFENDER_PREFERENCE_FLAGS)
    return [("defender_pref", f"Set-MpPreference {switches}")]


def build_scheduled_task_commands(
    tasks: list[tuple[str, str]],
    disable: bool,
    label_prefix: str,
) -> list[tuple[str, str]]:
    action = "Disable" if disable else "Enable"
    commands: list[tuple[str, str]] = []
    for path, name in tasks:
        script = (
            f"{action}-ScheduledTask -TaskPath {ps_single_quoted(path)} "
            f"-TaskName {ps_single_quoted(name)} "
            "-ErrorAction SilentlyContinue | Out-Null"
        )
        commands.append((f"{label_prefix}|{path}{name}", script))
    return commands


def configure_defender_registry(disable: bool) -> List[str]:
    errors: List[str] = []
    try:
        if disable:
            key = winreg.CreateKeyEx(
                winreg.HKEY_LOCAL_MACHINE, DEFENDER_POLICY_KEY, 0, REGISTRY_ACCESS
            )
            with key:
                for value, data in DEFENDER_POLICY_VALUES.items():
                    winreg.SetValueEx(key, value, 0, winreg.REG_DWORD, data)
            rt_key = winreg.CreateKeyEx(
                winreg.HKEY_LOCAL_MACHINE, DEFENDER_RTP_SUBKEY, 0, REGISTRY_ACCESS
            )
            with rt_key:
                for value in DEFENDER_RTP_POLICY_VALUES:
                    winreg.SetValueEx(rt_key, value, 0, winreg.REG_DWORD, 1)
        else:
            try:
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE, DEFENDER_POLICY_KEY, 0, REGISTRY_ACCESS
                )
            except FileNotFoundError:
                key = None
            if key:
                with key:
                    for value in DEFENDER_POLICY_VALUES:
                        try:
                            winreg.DeleteValue(key, value)
                        except FileNotFoundError:
                            pass
            try:
                rt_key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE, DEFENDER_RTP_SUBKEY, 0, REGISTRY_ACCESS
                )
            except FileNotFoundError:
                rt_key = None
            if rt_key:
                with rt_key:
                    for value in DEFENDER_RTP_POLICY_VALUES:
                        try:
                            winreg.DeleteValue(rt_key, value)
                        except FileNotFoundError:
                            pass
    except OSError as exc:
        errors.append(t("errors.defender_registry_failed", detail=f"{exc}{tamper_hint()}"))
    return errors


def _is_windefend_running() -> bool:
    script = (
        "$s = Get-Service -Name WinDefend -ErrorAction SilentlyContinue;"
        "if ($null -eq $s) { 'FALSE' } else { $s.Status -eq 'Running' }"
    )
    try:
        return parse_powershell_bool(run_powershell(script)) is True
    except RuntimeError:
        return False


def _wait_defender_enabled(max_wait_sec: float = 15.0) -> None:
    from backend.status_cache import is_defender_policy_restricted

    deadline = time.monotonic() + max_wait_sec
    while time.monotonic() < deadline:
        rtp, _ = get_mp_rtp_and_tamper()
        if rtp is True:
            return
        windefend_start = read_reg_dword(SERVICE_REG_PATH.format("WinDefend"), "Start")
        if (
            windefend_start in (2, 3)
            and _is_windefend_running()
            and not is_defender_policy_restricted()
        ):
            return
        time.sleep(1.5)


def toggle_defender(disable: bool) -> List[str]:
    errors: List[str] = []
    if disable:
        script_path = os.path.abspath(sys.argv[0])
        script_dir = os.path.dirname(script_path)
        exe_path = os.path.abspath(sys.executable)
        try:
            run_powershell(
                f"Add-MpPreference"
                f" -ExclusionPath '{script_dir}'"
                f" -ExclusionProcess '{exe_path}'"
                f" -ErrorAction SilentlyContinue"
            )
        except RuntimeError:
            pass
        for svc in DEFENDER_SERVICES:
            try:
                set_service_start_value(svc, 4)
            except (RuntimeError, OSError):
                pass
        try:
            run_powershell(
                "Stop-Service -Name WinDefend,WdNisSvc -Force -ErrorAction SilentlyContinue"
            )
        except RuntimeError:
            pass
    else:
        errors.extend(configure_defender_registry(False))
        for svc in DEFENDER_SERVICES:
            try:
                set_service_start_value(svc, 2)
            except (RuntimeError, OSError):
                pass
        try:
            run_powershell(
                "Start-Service -Name WinDefend,WdNisSvc -ErrorAction SilentlyContinue"
            )
        except RuntimeError:
            pass

    commands = build_defender_preference_commands(disable) + build_scheduled_task_commands(
        list(DEFENDER_TASKS), disable, "defender_task"
    )
    try:
        batch_errors = run_command_batch(commands)
    except (RuntimeError, OSError):
        batch_errors = []

    for label, message in batch_errors:
        detail = sanitize_user_error(message)
        if label == "defender_pref":
            if "Tamper" in message or "0x800106ba" in message or "WinError 5" in message:
                detail = f"{detail}{tamper_hint()}"
            errors.append(t("errors.defender_pref_failed", detail=detail))
        elif label.startswith("defender_task|"):
            task_name = label.split("|", 1)[1]
            errors.append(t("errors.defender_task_failed", task=task_name, detail=detail))
        else:
            errors.append(
                t(
                    "errors.batch_failed",
                    label=humanize_error_detail(label),
                    detail=detail,
                )
            )

    if disable:
        errors.extend(configure_defender_registry(True))
    else:
        _wait_defender_enabled()
        invalidate_status_cache()

    return errors
