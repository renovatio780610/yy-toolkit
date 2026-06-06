"""Registry read/write helpers."""

from __future__ import annotations

import winreg
from typing import List, Sequence

from backend.constants import (
    RegistryToggleValue,
    SERVICE_REG_PATH,
    SERVICE_STARTUP_OVERRIDES,
)
from backend.i18n_helpers import t

KEY_WOW64_64KEY = getattr(winreg, "KEY_WOW64_64KEY", 0)
REGISTRY_ACCESS = winreg.KEY_SET_VALUE | winreg.KEY_CREATE_SUB_KEY | KEY_WOW64_64KEY
REGISTRY_READ = winreg.KEY_READ | KEY_WOW64_64KEY


def read_reg_dword(path: str, value_name: str) -> int | None:
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, REGISTRY_READ) as key:
            data, _ = winreg.QueryValueEx(key, value_name)
            return int(data)
    except OSError:
        return None


def set_service_start_value(service: str, value: int) -> None:
    key_path = SERVICE_REG_PATH.format(service)
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, REGISTRY_ACCESS) as key:
            winreg.SetValueEx(key, "Start", 0, winreg.REG_DWORD, value)
    except FileNotFoundError:
        raise RuntimeError(t("errors.service_reg_not_found", service=service))


def service_registry_start_value(service: str, disable: bool) -> int:
    if service in SERVICE_STARTUP_OVERRIDES:
        disabled_value, enabled_value = SERVICE_STARTUP_OVERRIDES[service]
        return disabled_value if disable else enabled_value
    return 4 if disable else 3


def apply_registry_toggles(
    definitions: Sequence[RegistryToggleValue],
    disable: bool,
) -> List[str]:
    errors: List[str] = []
    for item in definitions:
        try:
            if disable:
                key = winreg.CreateKeyEx(
                    winreg.HKEY_LOCAL_MACHINE,
                    item.path,
                    0,
                    REGISTRY_ACCESS,
                )
                with key:
                    winreg.SetValueEx(key, item.name, 0, winreg.REG_DWORD, item.disabled_value)
            else:
                if item.enabled_value is None:
                    try:
                        with winreg.OpenKey(
                            winreg.HKEY_LOCAL_MACHINE,
                            item.path,
                            0,
                            REGISTRY_ACCESS,
                        ) as key:
                            winreg.DeleteValue(key, item.name)
                    except FileNotFoundError:
                        continue
                else:
                    key = winreg.CreateKeyEx(
                        winreg.HKEY_LOCAL_MACHINE,
                        item.path,
                        0,
                        REGISTRY_ACCESS,
                    )
                    with key:
                        winreg.SetValueEx(
                            key,
                            item.name,
                            0,
                            winreg.REG_DWORD,
                            item.enabled_value,
                        )
        except OSError as exc:
            errors.append(f"{item.path}\\{item.name}: {exc}")
    return errors
