"""Shared constants and registry toggle definitions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence, Tuple

SERVICES = {
    "wuauserv": "Manual",
    "bits": "Manual",
    "dosvc": "Manual",
    "WaaSMedicSvc": "Manual",
    "UsoSvc": "Manual",
}

SERVICE_STARTUP_OVERRIDES = {
    "dosvc": (4, 3),
    "WaaSMedicSvc": (4, 3),
}


def task_path(*segments: str) -> str:
    """Windows scheduled-task folder path (single leading backslash)."""
    return "\\" + "\\".join(segments) + "\\"


SCHEDULED_TASKS: Sequence[Tuple[str, str]] = (
    (task_path("Microsoft", "Windows", "WindowsUpdate"), "Scheduled Start"),
    (task_path("Microsoft", "Windows", "WindowsUpdate"), "sih"),
    (task_path("Microsoft", "Windows", "WindowsUpdate"), "sihboot"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "Schedule Scan"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "Schedule Retry Scan"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "ScanForUpdates"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "Policy Install"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "USO_UxBroker"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "MusNotification"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "MusNotificationUx"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "MusUx_UpdateInterval"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "UpdateModelTask"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "Maintenance Install"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "Reboot"),
    (task_path("Microsoft", "Windows", "UpdateOrchestrator"), "StartInstall"),
    (task_path("Microsoft", "Windows", "WaaSMedic"), "PerformRemediation"),
)

POLICY_SUBKEY = r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
WINDOWS_UPDATE_POLICY_KEY = r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"
DRIVER_POLICY_KEY = WINDOWS_UPDATE_POLICY_KEY
WAASMEDIC_SERVICE_KEY = r"SYSTEM\CurrentControlSet\Services\WaaSMedicSvc"
UPDATE_TASK_PATHS = (
    task_path("Microsoft", "Windows", "WindowsUpdate"),
    task_path("Microsoft", "Windows", "UpdateOrchestrator"),
    task_path("Microsoft", "Windows", "WaaSMedic"),
)

WAASMEDIC_FAILURE_ACTIONS_DISABLED = bytes(
    [
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0,
        14, 0, 0, 0, 0, 0, 0, 0, 96, 234, 0, 0, 0, 0, 0, 0,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    ]
)

DRIVER_SEARCH_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching"
SERVICE_REG_PATH = r"SYSTEM\CurrentControlSet\Services\{}"
LANMAN_PARAMETERS_KEY = r"SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters"
LANMAN_FIX_VALUES = {
    "RequireSecuritySignature": 0,
    "AllowInsecureGuestAuth": 1,
}

DEFENDER_SERVICES = ("WinDefend", "WdNisSvc", "Sense")
DEFENDER_POLICY_KEY = r"SOFTWARE\Policies\Microsoft\Windows Defender"
DEFENDER_RTP_SUBKEY = DEFENDER_POLICY_KEY + r"\Real-Time Protection"
ONEDRIVE_POLICY_KEY = r"SOFTWARE\Policies\Microsoft\Windows\OneDrive"
ONEDRIVE_LAUNCH_TASK = "SystemToolManager_OneDriveLaunch"

DEFENDER_POLICY_VALUES = {
    "DisableAntiSpyware": 1,
    "DisableAntiVirus": 1,
}
DEFENDER_RTP_POLICY_VALUES = (
    "DisableBehaviorMonitoring",
    "DisableRealtimeMonitoring",
    "DisableScanOnRealtimeEnable",
    "DisableScriptScanning",
    "DisableIOAVProtection",
    "DisableIntrusionPreventionSystem",
    "DisableBlockAtFirstSeen",
)
DEFENDER_PREFERENCE_FLAGS = (
    "DisableRealtimeMonitoring",
    "DisableBehaviorMonitoring",
    "DisableIOAVProtection",
    "DisableScriptScanning",
    "DisableIntrusionPreventionSystem",
    "DisableBlockAtFirstSeen",
)
DEFENDER_TASKS: Sequence[Tuple[str, str]] = (
    (task_path("Microsoft", "Windows", "Windows Defender"), "Windows Defender Cache Maintenance"),
    (task_path("Microsoft", "Windows", "Windows Defender"), "Windows Defender Cleanup"),
    (task_path("Microsoft", "Windows", "Windows Defender"), "Windows Defender Scheduled Scan"),
    (task_path("Microsoft", "Windows", "Windows Defender"), "Windows Defender Verification"),
)

STATUS_CACHE_TTL_SEC = 8.0

# Win11 24H2 — ACL lock on WaaSMedicSvc is often unnecessary and harder to revert.
WAASMEDIC_ACL_MAX_BUILD = 26099


@dataclass(frozen=True)
class RegistryToggleValue:
    path: str
    name: str
    disabled_value: int
    enabled_value: int | None


AUTO_UPDATE_POLICY_VALUES: Sequence[RegistryToggleValue] = (
    RegistryToggleValue(POLICY_SUBKEY, "NoAutoUpdate", 1, None),
    RegistryToggleValue(POLICY_SUBKEY, "AUOptions", 2, 4),
    RegistryToggleValue(WINDOWS_UPDATE_POLICY_KEY, "SetDisableUXWUAccess", 1, None),
)

DRIVER_POLICY_VALUES: Sequence[RegistryToggleValue] = (
    RegistryToggleValue(DRIVER_POLICY_KEY, "ExcludeWUDriversInQualityUpdate", 1, 0),
    RegistryToggleValue(DRIVER_SEARCH_KEY, "SearchOrderConfig", 0, 1),
)

ACTION_PROGRESS_KEYS = {
    "disable_updates": ("disabling_updates", "done_disable_updates"),
    "enable_updates": ("enabling_updates", "done_enable_updates"),
    "disable_defender": ("disabling_defender", "done_disable_defender"),
    "enable_defender": ("enabling_defender", "done_enable_defender"),
    "defender_settings": ("opening_defender", "opened_defender"),
    "disable_onedrive": ("disabling_onedrive", "done_disable_onedrive"),
    "enable_onedrive": ("enabling_onedrive", "done_enable_onedrive"),
    "fix_network": ("fixing_network", "done_fix_network"),
    "disable_password_expiry": ("disabling_password", "done_disable_password"),
    "repair_windows": ("repair_started", "repair_started"),
}
