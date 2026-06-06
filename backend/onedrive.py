"""OneDrive toggle and state."""

from __future__ import annotations

import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, List

import winreg

from backend.constants import ONEDRIVE_LAUNCH_TASK, ONEDRIVE_POLICY_KEY
from backend.i18n_helpers import humanize_error_detail, t
from backend.powershell import powershell_window_kwargs, run_powershell
from backend.registry import REGISTRY_ACCESS


def _interactive_user_profile_dir() -> Path | None:
    try:
        profile = run_powershell(
            "$u = (Get-CimInstance Win32_ComputerSystem).UserName; "
            "if (-not $u) { return }; "
            "$name = $u.Split([char]92)[-1]; "
            "$keys = Get-ChildItem "
            "'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\ProfileList' "
            "-ErrorAction SilentlyContinue; "
            "foreach ($k in $keys) { "
            "  $pi = (Get-ItemProperty $k.PSPath -ErrorAction SilentlyContinue).ProfileImagePath; "
            "  if (-not $pi) { continue }; "
            "  if ($pi -eq ('C:\\Users\\' + $name) -or $pi -like ('*\\' + $name)) { "
            "    if (Test-Path (Join-Path $pi 'AppData\\Local')) { Write-Output $pi; return } "
            "  } "
            "}"
        ).strip()
    except RuntimeError:
        return None
    if profile and os.path.isdir(profile):
        return Path(profile)
    return None


def find_onedrive_executable() -> Path | None:
    candidates: list[Path] = []
    profile = _interactive_user_profile_dir()
    if profile is not None:
        onedrive_root = profile / "AppData" / "Local" / "Microsoft" / "OneDrive"
        candidates.append(onedrive_root / "OneDrive.exe")
        if onedrive_root.is_dir():
            version_dirs = sorted(
                (p for p in onedrive_root.iterdir() if p.is_dir()),
                key=lambda p: p.name,
                reverse=True,
            )
            for folder in version_dirs:
                candidates.append(folder / "OneDrive.exe")
    for env_name in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(env_name)
        if base:
            candidates.append(Path(base) / "Microsoft OneDrive" / "OneDrive.exe")
    for path in candidates:
        if path.is_file():
            return path
    return None


def _run_schtasks(args: list[str]) -> None:
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": 30,
    }
    kwargs.update(powershell_window_kwargs())
    completed = subprocess.run(["schtasks", *args], **kwargs)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise RuntimeError(detail or f"schtasks exit {completed.returncode}")


def start_onedrive_as_standard_user(exe_path: str | Path) -> None:
    exe = str(Path(exe_path).resolve())
    if not os.path.isfile(exe):
        raise RuntimeError(t("errors.onedrive_not_found"))

    task_name = ONEDRIVE_LAUNCH_TASK
    subprocess.run(
        ["schtasks", "/Delete", "/TN", task_name, "/F"],
        capture_output=True,
        **powershell_window_kwargs(),
    )
    start_at = (datetime.now() + timedelta(minutes=1)).strftime("%H:%M")
    _run_schtasks(
        [
            "/Create",
            "/TN",
            task_name,
            "/TR",
            exe,
            "/SC",
            "ONCE",
            "/ST",
            start_at,
            "/RL",
            "LIMITED",
            "/IT",
            "/F",
        ]
    )
    try:
        _run_schtasks(["/Run", "/TN", task_name])
    finally:
        subprocess.run(
            ["schtasks", "/Delete", "/TN", task_name, "/F"],
            capture_output=True,
            **powershell_window_kwargs(),
        )


def toggle_onedrive(disable: bool) -> List[str]:
    errors: List[str] = []
    if disable:
        try:
            key = winreg.CreateKeyEx(
                winreg.HKEY_LOCAL_MACHINE, ONEDRIVE_POLICY_KEY, 0, REGISTRY_ACCESS
            )
            with key:
                winreg.SetValueEx(key, "DisableFileSyncNGSC", 0, winreg.REG_DWORD, 1)
        except OSError as exc:
            errors.append(t("errors.onedrive_policy_failed", detail=humanize_error_detail(str(exc))))
        try:
            run_powershell(
                "Stop-Process -Name OneDrive -Force -ErrorAction SilentlyContinue; exit 0"
            )
        except RuntimeError as exc:
            detail = str(exc).lower()
            if "cannot find" in detail or "找不到" in detail or "exit code 1" in detail:
                pass
            else:
                errors.append(
                    t("errors.onedrive_stop_failed", detail=humanize_error_detail(str(exc)))
                )
    else:
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, ONEDRIVE_POLICY_KEY, 0, REGISTRY_ACCESS
            ) as key:
                try:
                    winreg.DeleteValue(key, "DisableFileSyncNGSC")
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        except OSError as exc:
            errors.append(t("errors.onedrive_policy_failed", detail=humanize_error_detail(str(exc))))
        onedrive_exe = find_onedrive_executable()
        if onedrive_exe is None:
            errors.append(t("errors.onedrive_not_found"))
        else:
            try:
                start_onedrive_as_standard_user(onedrive_exe)
            except RuntimeError as exc:
                errors.append(
                    t("errors.onedrive_start_failed", detail=humanize_error_detail(str(exc)))
                )
    return errors
