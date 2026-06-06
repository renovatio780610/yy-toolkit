"""Network path fix."""

from __future__ import annotations

import winreg
from typing import List

from backend.constants import LANMAN_FIX_VALUES, LANMAN_PARAMETERS_KEY
from backend.registry import REGISTRY_ACCESS


def apply_network_path_fix() -> List[str]:
    errors: List[str] = []
    try:
        key = winreg.CreateKeyEx(
            winreg.HKEY_LOCAL_MACHINE,
            LANMAN_PARAMETERS_KEY,
            0,
            REGISTRY_ACCESS,
        )
    except OSError as exc:
        errors.append(str(exc))
        return errors

    with key:
        for name, value in LANMAN_FIX_VALUES.items():
            try:
                winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)
            except OSError as exc:
                errors.append(f"{name}: {exc}")
    return errors
