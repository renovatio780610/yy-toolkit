"""PowerShell and subprocess helpers."""

from __future__ import annotations

import os
import subprocess
from typing import Any, List, Sequence, Tuple

from backend.i18n_helpers import t

_POWERSHELL_STARTUPINFO: subprocess.STARTUPINFO | None = None
_POWERSHELL_CREATION_FLAGS = 0
_BATCH_ERROR_SEP = "@@@"


def powershell_window_kwargs() -> dict[str, Any]:
    global _POWERSHELL_STARTUPINFO, _POWERSHELL_CREATION_FLAGS
    if os.name != "nt" or os.environ.get("PYW_HIDE_POWERSHELL") != "1":
        return {}
    if _POWERSHELL_STARTUPINFO is None:
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = 0
        _POWERSHELL_STARTUPINFO = info
        _POWERSHELL_CREATION_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return {
        "startupinfo": _POWERSHELL_STARTUPINFO,
        "creationflags": _POWERSHELL_CREATION_FLAGS,
    }


def run_powershell(command: str, *, timeout: float = 60) -> str:
    wrapped = (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
        "$ProgressPreference='SilentlyContinue';"
        "$ErrorActionPreference='Stop';"
        "try {"
        f"{command}"
        "} catch {"
        "Write-Output ('__PY_ERROR__:' + $_.Exception.Message);"
        "exit 1"
        "}"
    )

    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    kwargs.update(powershell_window_kwargs())

    try:
        completed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                wrapped,
            ],
            timeout=timeout,
            **kwargs,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(t("errors.powershell_timeout")) from exc
    if completed.returncode != 0:
        stderr = (completed.stderr or "").strip()
        stdout = (completed.stdout or "").strip()

        def extract(msg: str) -> str:
            marker = "__PY_ERROR__:"
            if marker in msg:
                return msg.split(marker, 1)[1].strip()
            return msg

        details = extract(stderr) or extract(stdout) or (
            f"exit code {completed.returncode}"
        )
        raise RuntimeError(details)
    return (completed.stdout or "").strip()


def ps_single_quoted(value: str) -> str:
    """PowerShell single-quoted literal; strip trailing \\ (safe for TaskPath)."""
    return "'" + value.replace("'", "''").rstrip("\\") + "'"


def parse_powershell_bool(output: str | None) -> bool | None:
    if not output:
        return None
    lowered = output.strip().lower()
    if lowered in {"true", "1"}:
        return True
    if lowered in {"false", "0"}:
        return False
    tokens = [token for token in lowered.replace(",", " ").split() if token]
    if not tokens:
        return None
    if "true" in tokens and "false" not in tokens:
        return True
    if "false" in tokens and "true" not in tokens:
        return False
    return None


def _parse_batch_error_line(line: str) -> tuple[str, str] | None:
    marker = "__PY_ERROR__"
    if marker not in line:
        return None
    payload = line.split(marker, 1)[1]
    if payload.startswith(":"):
        payload = payload[1:]
    payload = payload.lstrip()
    if _BATCH_ERROR_SEP in payload:
        label_part, message = payload.split(_BATCH_ERROR_SEP, 1)
    else:
        label_part, message = payload, ""
    return label_part.strip(), message.strip()


def sanitize_user_error(text: str) -> str:
    from backend.i18n_helpers import humanize_error_detail

    parsed = _parse_batch_error_line(text)
    if parsed is not None:
        _, message = parsed
        raw = message.strip() or text.strip()
    elif "__PY_ERROR__" in text:
        raw = text.split("__PY_ERROR__", 1)[-1].split(_BATCH_ERROR_SEP, 1)[-1].strip()
    else:
        raw = text.strip()
    return humanize_error_detail(raw)


def run_command_batch(commands: Sequence[Tuple[str, str]]) -> List[Tuple[str, str]]:
    if not commands:
        return []

    script_lines = [
        "$ProgressPreference='SilentlyContinue';",
        "$WarningPreference='SilentlyContinue';",
        "$ErrorActionPreference='Stop';",
    ]
    sep = _BATCH_ERROR_SEP
    for label, cmd in commands:
        safe_label = ps_single_quoted(label).strip("'")
        script_lines.append(
            "try {"
            f" {cmd} "
            "} catch {"
            " $msg = $_.Exception.Message;"
            " if (-not $msg) { $msg = ($_ | Out-String) }"
            f"; Write-Output ('__PY_ERROR__' + '{safe_label}' + '{sep}' + $msg)"
            " }"
        )
    script_lines.append("exit 0")

    output = run_powershell("\n".join(script_lines))
    errors: List[Tuple[str, str]] = []
    for line in (output.splitlines() if output else []):
        parsed = _parse_batch_error_line(line)
        if parsed is not None:
            errors.append(parsed)
    return errors
