"""Administrator elevation and DPI helpers."""

from __future__ import annotations

import ctypes
import logging
import os
import subprocess
import sys

from backend.i18n_helpers import t

logger = logging.getLogger(__name__)


def is_debug_mode() -> bool:
    return os.environ.get("SYSTEM_TOOL_DEBUG", "").strip().lower() in ("1", "true", "yes")


def set_dpi_awareness() -> None:
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
    except (AttributeError, OSError):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError):
                pass


def ensure_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def relaunch_as_admin() -> None:
    if getattr(sys, "frozen", False):
        executable = sys.executable
        parameters = subprocess.list2cmdline(sys.argv[1:])
    else:
        executable = sys.executable
        parameters = subprocess.list2cmdline([os.path.abspath(sys.argv[0]), *sys.argv[1:]])
    result = ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        executable,
        parameters,
        None,
        1,
    )
    if result <= 32:
        raise RuntimeError(t("errors.shell_execute_failed", code=result))


def ensure_admin_or_exit() -> None:
    if is_debug_mode():
        if not ensure_admin():
            logger.warning(
                "Debug mode: not running as administrator; some actions may fail."
            )
        return
    if ensure_admin():
        return
    try:
        relaunch_as_admin()
    except RuntimeError as exc:
        ctypes.windll.user32.MessageBoxW(
            None,
            t("dialogs.admin_message", detail=str(exc)),
            t("dialogs.admin_required"),
            0x10,
        )
    sys.exit(0)
