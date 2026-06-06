"""Action dispatch, progress reporting, and result payloads."""

from __future__ import annotations

import os
import subprocess
import threading
from typing import Any, Callable, List

from backend.constants import ACTION_PROGRESS_KEYS
from backend.defender import toggle_defender
from backend.i18n_helpers import t
from backend.network import apply_network_path_fix
from backend.onedrive import toggle_onedrive
from backend.powershell import run_powershell
from backend.status_cache import get_mp_rtp_and_tamper, get_system_status, invalidate_status_cache
from backend.updates import consolidate_update_notes, toggle_updates, updates_goal_met

ProgressCallback = Callable[[str], None]
_action_lock = threading.Lock()
_progress_callback: ProgressCallback | None = None


def set_progress_callback(callback: ProgressCallback | None) -> None:
    global _progress_callback
    _progress_callback = callback


def report_progress(stage: str) -> None:
    if _progress_callback is not None:
        _progress_callback(stage)


def progress_message_for(action_id: str, phase: str = "done") -> str:
    keys = ACTION_PROGRESS_KEYS.get(action_id)
    if not keys:
        return t("app.welcome")
    start_key, done_key = keys
    return t(f"progress.{done_key if phase == 'done' else start_key}")


def progress_message_for_stage(stage: str) -> str:
    return t(f"progress.{stage}")


def result_payload(
    ok: bool,
    message: str,
    errors: List[str] | None = None,
    *,
    tamper: bool = False,
    rtp: bool = False,
    refresh_status: bool = True,
    action_id: str | None = None,
    steps: List[dict[str, Any]] | None = None,
    warnings: List[str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": ok,
        "message": message,
        "errors": errors or [],
        "tamper": tamper,
        "rtp": rtp,
        "status": get_system_status(force_refresh=refresh_status),
    }
    if action_id:
        payload["action_id"] = action_id
    if steps:
        payload["steps"] = steps
    if warnings:
        payload["warnings"] = warnings
    return payload


def open_defender_settings_action() -> dict[str, Any]:
    try:
        os.startfile("windowsdefender://VirusThreatSettings")
        return result_payload(True, t("progress.opened_defender"), refresh_status=False)
    except OSError as exc:
        return result_payload(
            False,
            t("progress.open_defender_failed"),
            [str(exc)],
            refresh_status=False,
        )


def _repair_windows_action() -> dict[str, Any]:
    try:
        subprocess.Popen(
            ["cmd", "/c", "sfc /scannow & pause"],
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
        return result_payload(True, t("progress.repair_started"), refresh_status=False)
    except OSError as exc:
        return result_payload(
            False,
            t("dialogs.repair_manual"),
            [str(exc)],
            refresh_status=False,
        )


def disable_password_expiry() -> List[str]:
    errors: List[str] = []
    try:
        run_powershell("net accounts /maxpwage:unlimited /minpwage:0")
    except RuntimeError as exc:
        errors.append(t("errors.password_failed", detail=exc))
    return errors


def _toggle_updates_with_progress(disable: bool) -> tuple[List[str], List[dict[str, Any]]]:
    return toggle_updates(disable, on_progress=report_progress)


_ACTION_HANDLERS: dict[str, Callable[[], List[str] | tuple[List[str], List[dict[str, Any]]]]] = {
    "disable_updates": lambda: _toggle_updates_with_progress(True),
    "enable_updates": lambda: _toggle_updates_with_progress(False),
    "disable_defender": lambda: toggle_defender(True),
    "enable_defender": lambda: toggle_defender(False),
    "disable_onedrive": lambda: toggle_onedrive(True),
    "enable_onedrive": lambda: toggle_onedrive(False),
    "fix_network": apply_network_path_fix,
    "disable_password_expiry": disable_password_expiry,
}


def execute_action(action_id: str, force: bool = False) -> dict[str, Any]:
    if not _action_lock.acquire(blocking=False):
        return result_payload(
            False,
            t("app.overlay_working"),
            refresh_status=False,
        )
    try:
        if action_id == "disable_defender" and not force:
            rtp_status, tamper_status = get_mp_rtp_and_tamper()
            if tamper_status is True:
                return result_payload(
                    False,
                    t("dialogs.tamper_message"),
                    tamper=True,
                    refresh_status=False,
                )
            if rtp_status is True:
                return result_payload(
                    False,
                    t("dialogs.rtp_message"),
                    rtp=True,
                    refresh_status=False,
                )
        if action_id == "defender_settings":
            return open_defender_settings_action()
        if action_id == "repair_windows":
            return _repair_windows_action()

        handler = _ACTION_HANDLERS.get(action_id)
        if handler is None:
            return result_payload(
                False,
                t("errors.unknown_action", action=action_id),
            )

        invalidate_status_cache()
        handler_result = handler()
        steps: List[dict[str, Any]] | None = None
        if isinstance(handler_result, tuple):
            errors, steps = handler_result
        else:
            errors = handler_result
    except Exception as exc:  # noqa: BLE001
        return result_payload(False, str(exc), [str(exc)])
    finally:
        _action_lock.release()

    success = progress_message_for(action_id, "done")
    if action_id in ("disable_updates", "enable_updates"):
        disable = action_id == "disable_updates"
        display_errors = consolidate_update_notes(errors)
        if updates_goal_met(disable):
            if display_errors:
                return result_payload(
                    True,
                    t("progress.updates_done_with_notes", message=success),
                    warnings=display_errors,
                    action_id=action_id,
                    steps=steps,
                )
            return result_payload(True, success, action_id=action_id, steps=steps)
        if display_errors:
            return result_payload(
                False,
                t("progress.updates_goal_not_met", message=success),
                display_errors,
                action_id=action_id,
                steps=steps,
            )
        return result_payload(
            False,
            t("progress.updates_goal_not_met", message=success),
            action_id=action_id,
            steps=steps,
        )
    if errors:
        return result_payload(
            False,
            t("progress.partial_fail", message=success),
            errors,
            action_id=action_id,
            steps=steps,
        )
    return result_payload(True, success, action_id=action_id, steps=steps)
