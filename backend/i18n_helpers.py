"""Translation helpers (requires initialize_app() before use)."""

from __future__ import annotations

import re
from typing import Any

from backend.access import is_access_denied_message
from i18n import i18n


def t(key: str, **kwargs: Any) -> str:
    kwargs.setdefault("brand", i18n.brand_for_language())
    return i18n.t(key, **kwargs)


def tamper_hint() -> str:
    return t("errors.tamper_hint")


def default_error_message() -> str:
    return t("errors.default")


def state_label(state: str) -> str:
    if state in ("on", "off", "unknown"):
        return t(f"status.{state}")
    return t("status.unknown")


def service_label(service_name: str) -> str:
    key = f"services.{service_name}"
    label = t(key)
    return label if label != key else service_name


def humanize_error_detail(detail: str) -> str:
    if not detail or not detail.strip():
        return default_error_message()

    text = detail.strip()
    text = re.sub(r"^警告:\s*", "", text)
    text = re.sub(r"^Warning:\s*", "", text, flags=re.IGNORECASE).strip()
    lower = text.lower()

    if re.search(r"waiting for.*service|正在等候.*服務", text, re.IGNORECASE):
        return t("errors.details.service_stop_waiting")

    if is_access_denied_message(text):
        match = re.search(r"'([^']+)'\s*服務", text)
        if not match:
            match = re.search(r"service\s+'([^']+)'", text, re.IGNORECASE)
        if match:
            return t("errors.details.service_access_denied", service=match.group(1))
        return t("errors.details.access_denied")

    match = re.search(r"exit code\s*(\d+)", lower)
    if match:
        code = match.group(1)
        if code == "1":
            return t("errors.details.command_failed")
        return t("errors.details.exit_code", code=code)

    if re.search(
        r"cannot find.*process|process.*not found|找不到.*處理序|找不到名稱為",
        text,
        re.IGNORECASE,
    ):
        return t("errors.details.process_not_found")

    if "服務因為下列錯誤而無法設定" in text or "cannot be configured" in lower:
        tail = text.split(":", 1)[-1].strip()
        if tail and tail != text:
            return humanize_error_detail(tail)
        return t("errors.details.service_config_failed")

    if len(text) > 200:
        preview = text[:120].rstrip() + "…"
        return t("errors.details.truncated", preview=preview)

    return text
