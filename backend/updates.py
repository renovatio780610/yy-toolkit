"""Windows Update toggle and state."""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, List

from backend.constants import (
    AUTO_UPDATE_POLICY_VALUES,
    DRIVER_POLICY_VALUES,
    SCHEDULED_TASKS,
    UPDATE_TASK_PATHS,
)
from backend.i18n_helpers import service_label, t
from backend.powershell import ps_single_quoted, run_command_batch, run_powershell
from backend.registry import apply_registry_toggles
from backend.services import (
    apply_all_update_service_registry,
    apply_sc_config_all_services,
    build_service_commands,
    collect_service_batch_errors,
    start_all_update_services,
)
from backend.status_cache import get_updates_state_from_registry, invalidate_status_cache
from backend.waasmedic import lock_waasmedic_service, unlock_waasmedic_service

ProgressCallback = Callable[[str], None]
StepResult = dict[str, Any]
logger = logging.getLogger(__name__)


def run_update_scheduled_tasks(disable: bool) -> List[str]:
    action = "Disable" if disable else "Enable"
    paths_literal = ", ".join(ps_single_quoted(path) for path in UPDATE_TASK_PATHS)
    lines = [
        "$ErrorActionPreference = 'SilentlyContinue'",
        f"$paths = @({paths_literal})",
        "Get-ScheduledTask | Where-Object { $paths -contains $_.TaskPath } | ForEach-Object {",
        f"  {action}-ScheduledTask -TaskName $_.TaskName -TaskPath $_.TaskPath "
        "-ErrorAction SilentlyContinue | Out-Null",
        "}",
    ]
    for path, name in SCHEDULED_TASKS:
        lines.append(
            f"{action}-ScheduledTask -TaskPath {ps_single_quoted(path)} "
            f"-TaskName {ps_single_quoted(name)} "
            "-ErrorAction SilentlyContinue | Out-Null"
        )
    try:
        run_powershell("\n".join(lines))
    except RuntimeError as exc:
        return [t("errors.task_failed", task="Windows Update", detail=exc)]
    return []


def _report_progress(on_progress: ProgressCallback | None, stage: str) -> None:
    if on_progress is not None:
        on_progress(stage)


def _record_step(
    steps: list[StepResult],
    errors: list[str],
    step_id: str,
    step_errors: list[str],
) -> None:
    cleaned = consolidate_update_notes(step_errors) if step_errors else []
    steps.append({"id": step_id, "ok": not cleaned, "errors": cleaned})
    errors.extend(cleaned)


def updates_goal_met(disable: bool) -> bool:
    expected = "off" if disable else "on"
    return get_updates_state_from_registry() == expected


def consolidate_update_notes(errors: list[str]) -> list[str]:
    """Collapse repeated WaaSMedic / duplicate lines into readable notes."""
    if not errors:
        return []

    waas_label = service_label("WaaSMedicSvc")
    other: list[str] = []
    seen_other: set[str] = set()
    saw_waas = False

    for err in errors:
        text = err.strip()
        if not text:
            continue
        if waas_label in text or "WaaSMedicSvc" in text:
            saw_waas = True
            continue
        if text not in seen_other:
            seen_other.add(text)
            other.append(text)

    notes: list[str] = []
    if saw_waas:
        notes.append(t("progress.updates_note_waasmedic_protected"))
    notes.extend(other)
    if notes:
        return notes
    return list(dict.fromkeys(err.strip() for err in errors if err.strip()))


def _apply_core_update_policy(disable: bool) -> list[str]:
    errors: list[str] = []
    errors.extend(apply_registry_toggles(AUTO_UPDATE_POLICY_VALUES, disable))
    errors.extend(apply_registry_toggles(DRIVER_POLICY_VALUES, disable))
    errors.extend(apply_all_update_service_registry(disable))
    return errors


def _retry_service_batch(disable: bool) -> list[str]:
    """Retry stop/config once after a short pause (services often lag)."""
    time.sleep(2.0)
    commands = build_service_commands(disable)
    batch_errors = run_command_batch(commands)
    return collect_service_batch_errors(batch_errors, disable)


def _repair_updates_state(disable: bool) -> list[str]:
    errors: list[str] = []
    errors.extend(_apply_core_update_policy(disable))
    errors.extend(apply_sc_config_all_services(disable))
    if disable:
        errors.extend(lock_waasmedic_service())
    else:
        errors.extend(unlock_waasmedic_service())
        errors.extend(start_all_update_services())
    return errors


def toggle_updates(
    disable: bool,
    *,
    on_progress: ProgressCallback | None = None,
) -> tuple[list[str], list[StepResult]]:
    errors: list[str] = []
    steps: list[StepResult] = []

    _report_progress(on_progress, "updates_stage_policy")
    policy_errors: list[str] = []
    if disable:
        policy_errors.extend(_apply_core_update_policy(True))
    else:
        policy_errors.extend(unlock_waasmedic_service())
        policy_errors.extend(_apply_core_update_policy(False))
    _record_step(steps, errors, "updates_stage_policy", policy_errors)

    _report_progress(on_progress, "updates_stage_services")
    service_errors: list[str] = []
    commands = build_service_commands(disable)
    if disable:
        commands.extend(
            [
                (
                    "proc|MusNotification",
                    "Stop-Process -Name MusNotification -Force -ErrorAction SilentlyContinue",
                ),
                (
                    "proc|MusNotificationUx",
                    "Stop-Process -Name MusNotificationUx -Force -ErrorAction SilentlyContinue",
                ),
            ]
        )
    batch_errors = run_command_batch(commands)
    service_errors = collect_service_batch_errors(batch_errors, disable)
    if service_errors:
        logger.debug("Retrying update services after pause")
        retry_errors = _retry_service_batch(disable)
        service_errors = retry_errors
    _record_step(steps, errors, "updates_stage_services", service_errors)

    _report_progress(on_progress, "updates_stage_tasks")
    task_errors = run_update_scheduled_tasks(disable)
    _record_step(steps, errors, "updates_stage_tasks", task_errors)

    _report_progress(on_progress, "updates_stage_finalize")
    finalize_errors: list[str] = []
    finalize_errors.extend(apply_sc_config_all_services(disable))
    if disable:
        finalize_errors.extend(lock_waasmedic_service())
    else:
        finalize_errors.extend(start_all_update_services())
    _record_step(steps, errors, "updates_stage_finalize", finalize_errors)

    if not updates_goal_met(disable):
        _report_progress(on_progress, "updates_stage_verify")
        verify_errors = _repair_updates_state(disable)
        _record_step(steps, errors, "updates_stage_verify", verify_errors)

    invalidate_status_cache()
    return errors, steps
