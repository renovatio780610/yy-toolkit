#!/usr/bin/env python3
"""pywebview shell for the system management tool."""

from __future__ import annotations

import ctypes
import json
import logging
import os
import threading
from collections.abc import Callable
from typing import Any

import webview

from backend.actions import (
    execute_action,
    progress_message_for,
    progress_message_for_stage,
    result_payload,
    set_progress_callback,
)
from backend.admin import ensure_admin_or_exit, set_dpi_awareness
from backend.brand import BrandConfig, load_brand_config
from backend.status_cache import get_system_status, invalidate_status_cache
from backend.users import add_local_user as add_local_user_backend
from backend.users import delete_local_user as delete_local_user_backend
from backend.users import list_local_users
from i18n import SUPPORTED_LANGUAGES, asset_path, configure_brand, i18n, web_path

logger = logging.getLogger(__name__)


def _checking_status() -> dict[str, dict[str, str]]:
    checking = i18n.t("status.checking")
    keys = ("updates", "defender", "onedrive", "network", "password")
    return {key: {"state": "unknown", "label": checking, "detail": ""} for key in keys}


def _window_hwnd(window: webview.Window) -> int | None:
    native = getattr(window, "native", None)
    if native is None:
        return None
    try:
        return int(native.Handle.ToInt32())
    except Exception:
        logger.debug("Could not read native window handle", exc_info=True)
        return None


_CHROME_BG_RGB = (15, 23, 42)  # #0f172a


class _MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]


def _fix_frameless_client_area(window: webview.Window) -> None:
    """Remove black top gap on frameless WinForms + WebView2 windows (once at startup)."""
    if not window.frameless:
        return
    if getattr(window, "_frameless_chrome_fixed", False):
        return

    native = getattr(window, "native", None)
    if native is not None:
        try:
            from System.Drawing import Color
            from System.Windows.Forms import Padding

            r, g, b = _CHROME_BG_RGB
            native.BackColor = Color.FromArgb(r, g, b)
            native.Padding = Padding(0)
            webview_ctrl = getattr(native, "webview", None)
            if webview_ctrl is not None:
                webview_ctrl.DefaultBackgroundColor = Color.FromArgb(255, r, g, b)
        except Exception:
            logger.debug("Could not set native window chrome colors", exc_info=True)

    hwnd = _window_hwnd(window)
    if hwnd is None:
        return

    user32 = ctypes.windll.user32
    dwm = ctypes.windll.dwmapi

    GWL_STYLE = -16
    WS_CAPTION = 0x00C00000
    WS_THICKFRAME = 0x00040000
    WS_MAXIMIZEBOX = 0x00010000
    WS_MINIMIZEBOX = 0x00020000
    SWP_FRAMECHANGED = 0x0020
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_NOZORDER = 0x0004

    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    if window.resizable:
        style = (style | WS_THICKFRAME | WS_MAXIMIZEBOX | WS_MINIMIZEBOX) & ~WS_CAPTION
    else:
        style &= ~WS_CAPTION
    user32.SetWindowLongW(hwnd, GWL_STYLE, style)

    dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(_MARGINS(0, 0, 0, 0)))

    for attr, value in (
        (2, 2),
        (20, 1),
        (33, 2),
        (34, 0x0020120b),
        (35, 0x0020120b),
        (36, 0x00f9f5f1),
        (37, 0),
    ):
        try:
            v = ctypes.c_int(value)
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))
        except Exception:
            logger.debug("DwmSetWindowAttribute(%s) failed", attr, exc_info=True)

    user32.SetWindowPos(
        hwnd, 0, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
    )
    window._frameless_chrome_fixed = True


def _set_window_icon(window: webview.Window) -> None:
    icon_path = asset_path("app.ico")
    if not icon_path.is_file():
        return
    native = getattr(window, "native", None)
    if native is None:
        return
    try:
        from System.Drawing import Icon

        icon = Icon(str(icon_path.resolve()))
        native.Icon = icon
        window._app_icon = icon

        hwnd = _window_hwnd(window)
        if hwnd:
            WM_SETICON = 0x0080
            ICON_SMALL = 0
            ICON_BIG = 1
            handle = int(icon.Handle.ToInt32())
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, handle)
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, handle)
    except Exception:
        logger.debug("Could not set window icon", exc_info=True)


def _is_window_maximized(window: webview.Window) -> bool:
    native = getattr(window, "native", None)
    if native is None:
        return False
    try:
        from System.Windows.Forms import FormWindowState

        return native.WindowState == FormWindowState.Maximized
    except Exception:
        logger.debug("Could not read window maximize state", exc_info=True)
        return False


class WebApi:
    """Exposed to JavaScript as pywebview.api."""

    def __init__(self) -> None:
        self._window: webview.Window | None = None

    def set_window(self, window: webview.Window) -> None:
        self._window = window

    def get_init(self) -> dict[str, Any]:
        logo = asset_path("logo.png")
        logo_uri = logo.resolve().as_uri() if logo.is_file() else None
        brand = i18n.brand_for_language()
        brand_config = load_brand_config()
        return {
            "brand": brand,
            "version": brand_config.version,
            "language": i18n.language,
            "languages": [
                {"code": code, "label": i18n.t(f"lang.names.{code}")}
                for code in SUPPORTED_LANGUAGES
            ],
            "strings": i18n.export_strings(brand),
            "status": _checking_status(),
            "logo_uri": logo_uri,
        }

    def set_language(self, language: str) -> dict[str, Any]:
        i18n.save_language(language)
        brand = i18n.brand_for_language()
        return {"brand": brand, "strings": i18n.export_strings(brand)}

    def get_status(self) -> dict[str, Any]:
        return get_system_status(force_refresh=False)

    def refresh_status_async(self) -> dict[str, bool]:
        def worker() -> None:
            try:
                status = get_system_status(force_refresh=True)
                self._notify({"type": "status_ready", "status": status})
            except Exception as exc:  # noqa: BLE001
                self._notify({"type": "status_error", "message": str(exc)})

        threading.Thread(target=worker, daemon=True).start()
        return {"started": True}

    def is_maximized(self) -> dict[str, bool]:
        window = self._window
        if window is None:
            return {"maximized": False}
        return {"maximized": _is_window_maximized(window)}

    def window_action(self, action: str) -> dict[str, bool]:
        window = self._window
        if window is None:
            return {"ok": False}
        if action == "minimize":
            window.minimize()
        elif action == "toggle_maximize":
            if _is_window_maximized(window):
                window.restore()
            else:
                window.maximize()
        elif action == "close":
            window.destroy()
        else:
            return {"ok": False}
        return {"ok": True}

    def list_local_users(self) -> dict[str, Any]:
        try:
            return list_local_users()
        except Exception as exc:  # noqa: BLE001
            return {"current": "", "users": [], "error": str(exc)}

    def add_local_user(self, username: str, password: str) -> dict[str, bool]:
        return self._run_user_action_async(
            progress=i18n.t("user_mgmt.adding"),
            action_id="add_local_user",
            worker=lambda: self._complete_user_mutation(
                add_local_user_backend(username, password),
                username,
                success_key="user_mgmt.done_add",
                action_id="add_local_user",
            ),
        )

    def delete_local_user(self, username: str) -> dict[str, bool]:
        return self._run_user_action_async(
            progress=i18n.t("user_mgmt.deleting"),
            action_id="delete_local_user",
            worker=lambda: self._complete_user_mutation(
                delete_local_user_backend(username),
                username,
                success_key="user_mgmt.done_delete",
                action_id="delete_local_user",
            ),
        )

    def run_action(self, action_id: str, force: bool = False) -> dict[str, Any]:
        progress = progress_message_for(action_id, phase="start")
        self._notify({"type": "progress", "message": progress})

        def worker() -> None:
            invalidate_status_cache()

            def on_stage(stage: str) -> None:
                self._notify(
                    {
                        "type": "progress",
                        "message": progress_message_for_stage(stage),
                    }
                )

            set_progress_callback(on_stage)
            try:
                action_result = execute_action(action_id, force=force)
            except Exception as exc:  # noqa: BLE001
                action_result = result_payload(False, str(exc), [str(exc)])
            finally:
                set_progress_callback(None)
            self._notify({"type": "action_complete", **action_result})

        threading.Thread(target=worker, daemon=True).start()
        return {"started": True, "message": progress}

    def _complete_user_mutation(
        self,
        errors: list[str],
        username: str,
        *,
        success_key: str,
        action_id: str,
    ) -> dict[str, Any]:
        users = list_local_users()
        if errors:
            result = result_payload(False, errors[0], errors, action_id=action_id)
        else:
            result = result_payload(
                True,
                i18n.t(success_key, name=username.strip()),
                action_id=action_id,
            )
        result["users"] = users
        return result

    def _run_user_action_async(
        self,
        *,
        progress: str,
        action_id: str,
        worker: Callable[[], dict[str, Any]],
    ) -> dict[str, bool]:
        def thread_worker() -> None:
            try:
                result = worker()
            except Exception as exc:  # noqa: BLE001
                result = result_payload(False, str(exc), [str(exc)], action_id=action_id)
            self._notify({"type": "action_complete", **result})

        self._notify({"type": "progress", "message": progress})
        threading.Thread(target=thread_worker, daemon=True).start()
        return {"started": True}

    def _notify(self, payload: dict[str, Any]) -> None:
        if self._window is None:
            return
        data = json.dumps(payload, ensure_ascii=False)
        try:
            self._window.evaluate_js(f"window.app && window.app.onBackendEvent({data})")
        except Exception:
            logger.debug("Failed to push event to webview", exc_info=True)


def launch_app(brand: BrandConfig | None = None) -> None:
    from backend import initialize_app

    os.environ.setdefault("PYW_HIDE_POWERSHELL", "1")
    initialize_app()
    configure_brand(brand)
    ensure_admin_or_exit()
    set_dpi_awareness()

    api = WebApi()
    index = web_path("index.html")
    if not index.is_file():
        raise FileNotFoundError(f"Missing UI: {index}")

    window = webview.create_window(
        i18n.t("app.window_title", brand=i18n.brand_for_language()),
        url=index.resolve().as_uri(),
        js_api=api,
        width=820,
        height=860,
        min_size=(760, 600),
        resizable=True,
        frameless=True,
        easy_drag=False,
        shadow=False,
        background_color="#0f172a",
        text_select=True,
    )
    api.set_window(window)

    def on_shown() -> None:
        _fix_frameless_client_area(window)
        _set_window_icon(window)
        api.refresh_status_async()

    window.events.shown += on_shown

    webview.start(gui="edgechromium")
