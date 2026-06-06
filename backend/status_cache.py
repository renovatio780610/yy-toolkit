"""Thread-safe status cache and merged status collection."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Tuple

from backend.constants import (
    DEFENDER_POLICY_KEY,
    DEFENDER_POLICY_VALUES,
    DEFENDER_RTP_POLICY_VALUES,
    DEFENDER_RTP_SUBKEY,
    LANMAN_FIX_VALUES,
    LANMAN_PARAMETERS_KEY,
    ONEDRIVE_POLICY_KEY,
    POLICY_SUBKEY,
    SERVICE_REG_PATH,
    SERVICES,
    STATUS_CACHE_TTL_SEC,
    WINDOWS_UPDATE_POLICY_KEY,
)
from backend.i18n_helpers import state_label, t
from backend.powershell import parse_powershell_bool, run_powershell
from backend.registry import read_reg_dword

_lock = threading.Lock()
_status_cache: dict[str, dict[str, str]] | None = None
_status_cache_at: float = 0.0


@dataclass
class _PowerShellProbe:
    rtp: bool | None = None
    tamper: bool | None = None
    windefend_running: bool | None = None
    password_days_raw: str = ""


def invalidate_status_cache() -> None:
    global _status_cache, _status_cache_at
    with _lock:
        _status_cache = None
        _status_cache_at = 0.0


def _run_merged_powershell_probe() -> _PowerShellProbe:
    script = (
        "$s = Get-MpComputerStatus -ErrorAction SilentlyContinue;"
        "if ($null -eq $s) { Write-Output 'RTP:;TAMPER:' }"
        "else {"
        " Write-Output ('RTP:' + $s.RealTimeProtectionEnabled + ';TAMPER:' + $s.IsTamperProtected)"
        "};"
        "$wd = Get-Service -Name WinDefend -ErrorAction SilentlyContinue;"
        "if ($null -eq $wd) { Write-Output 'WDEFEND:' }"
        "else { Write-Output ('WDEFEND:' + ($wd.Status -eq 'Running')) };"
        "try {"
        " $d = [adsi]\"WinNT://$env:COMPUTERNAME\";"
        " $ts = $d.MaxPasswordAge.Value;"
        " if ($ts -eq $null -or $ts.TotalSeconds -le 0) { Write-Output 'PWD:0' }"
        " else { Write-Output ('PWD:' + [int]$ts.TotalDays) }"
        "} catch { Write-Output 'PWD:' }"
    )
    probe = _PowerShellProbe()
    try:
        raw = run_powershell(script, timeout=90)
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith("RTP:"):
                probe.rtp = parse_powershell_bool(line[4:])
            elif line.startswith("TAMPER:"):
                probe.tamper = parse_powershell_bool(line[7:])
            elif line.startswith("WDEFEND:"):
                probe.windefend_running = parse_powershell_bool(line[8:])
            elif line.startswith("PWD:"):
                probe.password_days_raw = line[4:].strip()
    except RuntimeError:
        pass
    return probe


def get_mp_rtp_and_tamper() -> tuple[bool | None, bool | None]:
    probe = _run_merged_powershell_probe()
    return probe.rtp, probe.tamper


def is_defender_policy_restricted() -> bool:
    for name in DEFENDER_POLICY_VALUES:
        if read_reg_dword(DEFENDER_POLICY_KEY, name) == 1:
            return True
    for name in DEFENDER_RTP_POLICY_VALUES:
        if read_reg_dword(DEFENDER_RTP_SUBKEY, name) == 1:
            return True
    return False


def get_updates_state_from_registry() -> str:
    policy_flag = read_reg_dword(POLICY_SUBKEY, "NoAutoUpdate") == 1
    au_options = read_reg_dword(POLICY_SUBKEY, "AUOptions")
    au_flag = au_options in (1, 2) if au_options is not None else False
    ux_flag = read_reg_dword(WINDOWS_UPDATE_POLICY_KEY, "SetDisableUXWUAccess") == 1
    service_flags = any(
        read_reg_dword(SERVICE_REG_PATH.format(name), "Start") == 4 for name in SERVICES
    )
    return "off" if (policy_flag or au_flag or ux_flag or service_flags) else "on"


def get_defender_state_from_probe(probe: _PowerShellProbe) -> str:
    windefend_start = read_reg_dword(SERVICE_REG_PATH.format("WinDefend"), "Start")
    if windefend_start == 4:
        return "off"
    if is_defender_policy_restricted():
        return "off"
    if probe.rtp is True:
        return "on"
    if windefend_start in (2, 3):
        if probe.windefend_running is True:
            return "on"
        return "unknown"
    if probe.rtp is False:
        return "off"
    return "unknown"


def get_onedrive_state_from_registry() -> str:
    from backend.onedrive import find_onedrive_executable

    disabled_val = read_reg_dword(ONEDRIVE_POLICY_KEY, "DisableFileSyncNGSC")
    if disabled_val == 1:
        return "off"
    if find_onedrive_executable() is None:
        return "unknown"
    return "on"


def get_lanman_fix_state() -> str:
    for name, expected in LANMAN_FIX_VALUES.items():
        if read_reg_dword(LANMAN_PARAMETERS_KEY, name) != expected:
            return "off"
    return "on"


def parse_password_expiry(raw: str) -> Tuple[str, str]:
    if not raw:
        return "unknown", state_label("unknown")
    try:
        days = int(raw)
        if days <= 0:
            return "on", t("status.password_unlimited")
        return "off", t("status.password_days", days=days)
    except ValueError:
        return "unknown", raw


def get_system_status(*, force_refresh: bool = False) -> dict[str, dict[str, str]]:
    global _status_cache, _status_cache_at
    now = time.monotonic()
    with _lock:
        if (
            not force_refresh
            and _status_cache is not None
            and now - _status_cache_at < STATUS_CACHE_TTL_SEC
        ):
            return dict(_status_cache)

    probe = _run_merged_powershell_probe()
    status: dict[str, dict[str, str]] = {}

    def item(key: str, state: str, detail: str = "") -> None:
        status[key] = {
            "state": state,
            "label": state_label(state),
            "detail": detail,
        }

    item("updates", get_updates_state_from_registry())
    item("defender", get_defender_state_from_probe(probe))
    item("onedrive", get_onedrive_state_from_registry())
    item("network", get_lanman_fix_state())
    pwd_state, pwd_detail = parse_password_expiry(probe.password_days_raw)
    item("password", pwd_state, pwd_detail)

    with _lock:
        _status_cache = status
        _status_cache_at = now
    return dict(status)
